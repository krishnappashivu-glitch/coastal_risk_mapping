import { desc, eq, ilike } from 'drizzle-orm';
import { verifyRequestOrigin } from '@netlify/identity';
import { db } from '../../db/index.ts';
import { locations, predictions } from '../../db/schema.ts';
import { classify, inputFields, screeningGuidance } from './model.mjs';

export const config = { path: '/api/*', includedFiles: ['./forest.json.gz'] };

const json = (data, status = 200, headers) => Response.json(data, {
  status,
  headers: { 'Cache-Control': 'no-store', ...headers },
});

class RequestError extends Error {
  constructor(message, status = 400) {
    super(message);
    this.status = status;
  }
}

const isObject = value => value !== null && typeof value === 'object' && !Array.isArray(value);

async function readBody(request) {
  if (request.headers.get('content-type')?.split(';')[0].trim().toLowerCase() !== 'application/json') {
    throw new RequestError('Expected an application/json request.', 415);
  }
  const body = await request.text();
  if (body.length > 8192) throw new RequestError('Request is too large.', 413);
  let data;
  try {
    data = JSON.parse(body);
  } catch {
    throw new RequestError('Malformed JSON.');
  }
  if (!isObject(data)) throw new RequestError('Expected a JSON object.');
  return data;
}

function numberInRange(data, field, minimum = 0, maximum = Number.MAX_VALUE) {
  const raw = data[field];
  const number = typeof raw === 'number' || (typeof raw === 'string' && raw.trim()) ? Number(raw) : NaN;
  if (!Number.isFinite(number) || number < minimum || number > maximum) {
    throw new RequestError(`Invalid value for ${field}.`);
  }
  return number;
}

function fieldText(data, field, fallback) {
  const value = data[field] ?? fallback;
  if (typeof value !== 'string' || !value.trim() || value.length > 120 || /[\u0000-\u001f]/u.test(value)) {
    throw new RequestError(`${field} must be between 1 and 120 characters without control characters.`);
  }
  return value.trim();
}

const environmentalValues = data => Object.fromEntries(inputFields.map(field =>
  [field, numberInRange(data, field, 0, 3.4e38)]));

const recentPredictions = limit => db.select().from(predictions).orderBy(desc(predictions.id)).limit(limit);
const round = (value, precision = 1) => Number(value.toFixed(precision));

async function stats() {
  const [records, activity] = await Promise.all([db.select().from(locations), recentPredictions(6)]);
  const totals = { high: 0, medium: 0, low: 0 };
  const states = new Map();
  let population = 0;
  let confidence = 0;

  for (const location of records) {
    const risk = location.risk_level === 'High Risk' ? 'high' : location.risk_level === 'Medium Risk' ? 'medium' : 'low';
    const bucket = states.get(location.state) ?? { high: 0, medium: 0, low: 0, sumErosion: 0, sumFlood: 0 };
    totals[risk]++;
    bucket[risk]++;
    bucket.sumErosion += location.erosion_rate;
    bucket.sumFlood += location.flood_freq;
    states.set(location.state, bucket);
    population += location.pop_density;
    confidence += location.risk_probability;
  }

  const stateSummary = Object.fromEntries(Array.from(states, ([state, { high, medium, low, sumErosion, sumFlood }]) => {
    const count = high + medium + low;
    return [state, { high, medium, low, avg_erosion: round(sumErosion / count, 2), avg_flood: round(sumFlood / count) }];
  }));
  const count = records.length;
  const severity = count ? round((totals.high + totals.medium * 0.5) / count * 100) : 0;

  return {
    total_locations: count,
    high_risk: totals.high,
    medium_risk: totals.medium,
    low_risk: totals.low,
    coastal_risk_percentage: severity,
    average_risk_severity_index: severity,
    average_population_density: count ? round(population / count) : null,
    average_model_confidence: count ? round(confidence / count) : null,
    state_summary: stateSummary,
    recent_activity: activity,
  };
}

async function predict(data) {
  const locationName = fieldText(data, 'location_name', 'Custom Coastal Zone');
  const state = fieldText(data, 'state', 'Indian Coastline');
  const values = environmentalValues(data);
  const result = classify(values);
  const timestamp = new Date().toISOString().slice(0, 19).replace('T', ' ');
  await db.insert(predictions).values({
    location_name: locationName, state, ...values,
    predicted_risk: result.risk_level, probability: result.probability, timestamp,
  });

  return {
    location_name: locationName, state, ...result, ...screeningGuidance(values, result.risk_level), timestamp,
    disclaimer: 'Simulated AI Assessment for Academic Demonstration Only — Not an Official Government Disaster Warning.',
  };
}

function scenario({ inputs, adjustments = {} }) {
  if (!isObject(inputs) || !isObject(adjustments)) throw new RequestError('Scenario inputs and adjustments must be objects.');
  const values = environmentalValues(inputs);
  const changed = { ...values };
  const parameters = ['sea_level_rise', 'erosion_rate', 'flood_freq'].map(field => {
    const percent = Object.hasOwn(adjustments, field) ? numberInRange(adjustments, field, 0, 500) : 0;
    const current = values[field];
    changed[field] = current * (1 + percent / 100);
    if (!Number.isFinite(Math.fround(changed[field]))) throw new RequestError(`Scenario value is too large for ${field}.`);
    return { field, current, scenario: changed[field], change_percent: percent };
  });
  return {
    current: classify(values), scenario: classify(changed), parameters,
    disclaimer: 'Scenario values are hypothetical inputs to the existing model, not forecasts.',
  };
}

async function adminStatus(context) {
  const session = context.cookies.get('nf_jwt');
  if (!session) return { signedIn: false, admin: false };

  const identityUserUrl = new URL('/.netlify/identity/user', context.site?.url ?? process.env.URL);
  identityUserUrl.protocol = 'https:';
  const response = await fetch(identityUserUrl, {
    headers: { Authorization: `Bearer ${session}` },
    redirect: 'error',
    signal: AbortSignal.timeout(5000),
  });
  if (response.status === 401 || response.status === 403) return { signedIn: false, admin: false };
  if (!response.ok) throw new RequestError('Admin sign-in is temporarily unavailable.', 503);
  const user = await response.json();
  const roles = user.app_metadata?.roles;
  const signedIn = typeof user.id === 'string' && Boolean(user.id);
  return { signedIn, admin: signedIn && Array.isArray(roles) && roles.includes('admin') };
}

async function requireAdmin(request, context) {
  try {
    const allowedOrigins = [new URL(request.url).origin, context.url?.origin];
    if (context.site?.url) {
      const siteUrl = new URL(context.site.url);
      siteUrl.protocol = 'https:';
      allowedOrigins.push(siteUrl.origin);
    }
    if (request.headers.get('sec-fetch-site') !== 'same-origin') {
      verifyRequestOrigin(request, { allowedOrigins: allowedOrigins.filter(Boolean) });
    }
  } catch {
    throw new RequestError('Cross-origin location edits are not allowed.', 403);
  }
  const status = await adminStatus(context);
  if (!status.signedIn) throw new RequestError('Sign in to manage locations.', 401);
  if (!status.admin) throw new RequestError('Location edits require the admin role.', 403);
}

async function addLocation(data) {
  const values = environmentalValues(data);
  const name = fieldText(data, 'name');
  const state = fieldText(data, 'state');
  const lat = numberInRange(data, 'lat', -90, 90);
  const lng = numberInRange(data, 'lng', -180, 180);
  const result = classify(values);
  await db.insert(locations).values({
    name, state, lat, lng, ...values, risk_level: result.risk_level, risk_probability: result.probability,
  });
  return { message: 'Location added and classified successfully', risk_level: result.risk_level };
}

const routes = {
  '/api/stats': { GET: async () => json(await stats()) },
  '/api/locations': {
    GET: async (request, _context, url) => {
      const state = url.searchParams.get('state');
      let query = db.select().from(locations).$dynamic();
      if (state && state !== 'All' && state !== 'all') {
        query = query.where(ilike(locations.state, `%${state.replace(/[\\%_]/g, '\\$&')}%`));
      }
      return json(await query.orderBy(locations.id));
    },
    POST: async (request, context) => {
      await requireAdmin(request, context);
      return json(await addLocation(await readBody(request)), 201);
    },
  },
  '/api/predict': { POST: async request => json(await predict(await readBody(request))) },
  '/api/scenario': { POST: async request => json(scenario(await readBody(request))) },
  '/api/predictions': { GET: async () => json(await recentPredictions(50)) },
  '/api/admin/session': { GET: async (_request, context) => json(await adminStatus(context)) },
  '/api/shoreline': { GET: () => json({
    available: false, records: [], message: 'Historical shoreline transect data is not included in this project.',
  }) },
};

async function deleteLocation(request, context, id) {
  await requireAdmin(request, context);
  const [deleted] = await db.delete(locations).where(eq(locations.id, id)).returning({ id: locations.id });
  if (!deleted) throw new RequestError('Location not found.', 404);
  return json({ message: 'Location deleted' });
}

export default async function handler(request, context) {
  const url = new URL(request.url);
  const path = url.pathname.replace(/\/$/, '');
  const id = Number(/^\/api\/locations\/(\d{1,10})$/.exec(path)?.[1]);
  const methods = Object.hasOwn(routes, path) ? routes[path] : id > 0 && id <= 2147483647
    ? { DELETE: () => deleteLocation(request, context, id) } : null;

  if (!methods) return json({ error: 'Not found.' }, 404);
  if (!Object.hasOwn(methods, request.method)) {
    return json({ error: 'Method not allowed.' }, 405, { Allow: Object.keys(methods).join(', ') });
  }

  try {
    return await methods[request.method](request, context, url);
  } catch (error) {
    if (error instanceof RequestError) return json({ error: error.message }, error.status);
    const code = error.cause?.code ?? error.code;
    console.error('Coastal API request failed', {
      path, method: request.method, name: error.name, code: /^[A-Z0-9_]{2,25}$/.test(code) ? code : undefined,
    });
    return json({ error: 'The coastal risk service is temporarily unavailable.' }, 503);
  }
}
