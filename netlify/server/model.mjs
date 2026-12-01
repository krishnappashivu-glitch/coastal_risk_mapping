import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';

const forest = JSON.parse(gunzipSync(readFileSync(new URL('./forest.json.gz', import.meta.url))));

const featureFields = {
  elevation_m: ['elevation', 'Elevation'],
  distance_from_shore_km: ['distance_km', 'Distance from shore'],
  annual_rainfall_mm: ['rainfall_mm', 'Annual rainfall'],
  sea_level_change_mm_per_year: ['sea_level_rise', 'Sea-level change'],
  erosion_rate_m_per_year: ['erosion_rate', 'Erosion rate'],
  population_density_per_km2: ['pop_density', 'Population density'],
  flood_frequency_per_year: ['flood_freq', 'Flood frequency'],
};

export const inputFields = Object.values(featureFields).map(([field]) => field);

const globalImportance = forest.features.map((feature, index) => ({
  feature,
  label: featureFields[feature][1],
  importance: forest.importance[index],
})).sort((left, right) => right.importance - left.importance);

const classNames = forest.classes.map(value => {
  const name = value.toLowerCase().trim().replace(/ risk$/, '');
  return name[0].toUpperCase() + name.slice(1);
});

export function classify(values) {
  const features = forest.features.map(feature => Math.fround(values[featureFields[feature][0]]));
  const scores = forest.classes.map(() => 0);

  for (const tree of forest.trees) {
    let node = tree[0];
    while (node.length === 4) {
      const [feature, threshold, left, right] = node;
      node = tree[features[feature] <= threshold ? left : right];
    }
    node.forEach((weight, index) => { scores[index] += weight; });
  }

  const winner = scores.indexOf(Math.max(...scores));
  const classProbabilities = { Low: 0, Medium: 0, High: 0 };
  classNames.forEach((name, index) => {
    classProbabilities[name] = Number(((scores[index] / forest.trees.length) * 100).toFixed(1));
  });

  return {
    risk_level: `${classNames[winner]} Risk`,
    probability: classProbabilities[classNames[winner]],
    class_probabilities: classProbabilities,
    global_feature_importance: globalImportance,
  };
}

const recommendationsByRisk = {
  'High Risk': [
    'Establish strict Coastal Regulation Zone (CRZ) no-construction buffers within 500m of high-tide line.',
    'Deploy bio-shields (mangrove restoration) and engineered seawalls/groynes in high-erosion sectors.',
    'Upgrade stormwater drainage capacity and install automated tidal surge early-warning sensors.',
    'Develop localized evacuation corridors and flood-resilient zoning codes.',
  ],
  'Medium Risk': [
    'Conduct bi-annual shoreline bathymetry and erosion monitoring using satellite/drone surveys.',
    'Restore coastal sand dunes and native vegetation to act as natural wave-energy dissipators.',
    'Enforce plinth-level elevation standards for new residential and commercial developments.',
  ],
  'Low Risk': [
    'Maintain existing natural coastal buffers and prevent unregulated sand mining.',
    'Continue periodic monsoon rainfall and sea-level gauge monitoring.',
    'Promote sustainable coastal tourism and eco-friendly land management.',
  ],
};

export function screeningGuidance(values, riskLevel) {
  const { elevation, distance_km: distance, sea_level_rise: seaLevel, erosion_rate: erosion,
    pop_density: population, flood_freq: floods } = values;
  const factors = [];
  const recommendations = [...recommendationsByRisk[riskLevel]];

  if (elevation < 5) factors.push(`Critically low coastal elevation (${elevation}m above MSL) increases storm surge inundation.`);
  if (distance < 1.5) factors.push(`Immediate proximity to shoreline (${distance} km) exposes infrastructure to wave impact.`);
  if (erosion > 3) factors.push(`Severe shoreline erosion rate (${erosion} m/yr) threatens coastal land stability.`);
  if (seaLevel > 3.5) factors.push(`Accelerated local sea-level rise (${seaLevel} mm/yr) compounds high-tide flooding.`);
  if (floods >= 6) factors.push(`High historical flood frequency (${floods} events/year) indicates recurring drainage stress.`);
  if (population > 5000) factors.push(`High population density (${population}/km²) elevates socio-economic exposure.`);
  if (!factors.length) factors.push('Favorable elevation buffer and moderate shoreline erosion keep structural exposure manageable.');

  if (erosion > 3) recommendations.push('Prioritize shoreline monitoring and erosion assessment for this location.');
  if (floods >= 6) recommendations.push('Prioritize local flood-risk assessment and drainage monitoring.');
  if (elevation < 5) recommendations.push('Prioritize low-elevation coastal zones for further site assessment.');
  if (seaLevel > 3.5) recommendations.push('Review available local sea-level observations and their measurement period.');

  return { factors, recommendations };
}
