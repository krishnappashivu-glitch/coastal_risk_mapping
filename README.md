# AI-Based Coastal Risk Mapping

A Leaflet and Random Forest application for screening coastal-location risk from seven environmental inputs. The hosted app uses a Netlify Server and managed PostgreSQL. Flask and SQLite are available for local development.

## Features

- **Coastal map:** OpenStreetMap tiles as the default basemap—no CARTO account or API key required—with risk-class markers, state and text filters, location popups and a toggleable risk heat layer.
- **Dashboard:** Database-backed statistics, three summary charts, recent activity, location comparison and a trend chart when enough saved predictions exist.
- **AI analysis:** Existing Random Forest prediction classes, class probabilities, risk factors and screening recommendations, plus model-wide feature importance and hypothetical input scenarios.
- **PDF report:** Prediction inputs, classification, risk factors, recommendations, class probabilities, global model importance, optional scenario comparison, coordinate availability and data limitations.
- **Admin:** View location records and prediction history. Hosted location edits require sign-in with a Netlify Identity account that has the `admin` role.

## Data availability and interpretation

The bundled database and model are project demonstration data, not a live authoritative hazard service. Environmental overlays (shoreline, erosion, flood, elevation and population GIS layers) are not included, so those controls are unavailable. No historical shoreline measurements are included and no shoreline trend is inferred. The map loads OpenStreetMap tiles from `tile.openstreetmap.org`; an internet connection is required and the map displays OpenStreetMap attribution. The risk heat layer visualizes available project location records only.

Feature importance describes the Random Forest globally; it does not establish a causal or location-specific explanation. Scenario analysis applies user-selected percentage changes to three model inputs and reruns the same classifier; it is hypothetical, not a forecast. The risk trend uses saved prediction classifications only and appears after sufficient records exist. Recommendations are project screening guidance, not emergency or official hazard advice.

## Netlify deployment

Netlify publishes `frontend/` and serves `/api/*` through the Node 24 entry point in `netlify/server/`. The database migrations create the tables and import the locations and predictions from the bundled demonstration database. Subsequent hosted edits and predictions are stored in PostgreSQL, not in the bundled file. Predictions appear in public history; enter public location names only.

For hosted administration, invite the intended administrator through the project's Identity page. Once they accept the invitation, add `admin` to their account's Roles field. They can then sign in on **Admin & History**. Public viewing and prediction do not require an account.

## Local Flask startup

1. Create and activate a Python environment.
2. Install dependencies: `pip install -r requirements.txt`
3. Optional: train the model with `python ml/train_model.py` (this replaces the bundled model).
4. For the admin interface, use Node 24 and run `npm ci` followed by `npm run bundle:admin`.
5. Start Flask: `python backend/app.py`
6. Open the local URL printed by Flask (default: `http://127.0.0.1:5000`). This local-only server does not use hosted Identity or PostgreSQL.

The hosted API evaluates the same trained forest with its exported tree data. If the bundled model is retrained, run `python ml/export_model.py` using the Python dependencies above and include the updated `netlify/server/forest.json.gz` in the deployment.

## Deployment

The app serves both the frontend and `/api` from one Flask service. It needs no
third-party application API key; OpenStreetMap tiles and browser libraries load
from public tile/CDN URLs. A network connection is needed for those assets.

### Render (Docker)

1. Push this repository to a Git provider and create a Render Blueprint from it.
2. Render reads `render.yaml`, builds the Docker image and mounts a persistent
   disk at `/data` for SQLite. The configured `starter` service and persistent
   disk are paid Render resources; review current pricing before creating it.
3. Wait for the `/` health check to pass and open the service URL.

The database is initialized with sample locations on first startup. Keep
`DATABASE_PATH` on the persistent disk. The bundled SQLite database in the
repository is not copied into the container; this avoids shipping local/demo
history as deployed state. The model is bundled at `ml/saved_model.pkl`.

### Docker

Build and run with a persistent volume so saved predictions survive container
replacement:

```sh
docker build -t coastal-risk-mapping .
docker run --rm -p 5000:5000 -v coastal-risk-data:/data coastal-risk-mapping
```

Open `http://localhost:5000`. The container uses Gunicorn and listens on the
platform-provided `PORT` (5000 locally). For local development, copy
`.env.example` to `.env`, then run `python backend/app.py`; debug mode stays off
unless `FLASK_DEBUG=true` is explicitly set. `CORS_ORIGINS` is optional and
accepts a comma-separated allowlist; leave it empty for the same-origin setup.

### Deployment scope

This is an academic demonstration, not an operational warning service. The
admin API currently allows unauthenticated location changes, and prediction
requests are not rate-limited. Deploy only to a controlled/demo audience until
authentication, abuse controls and an operational data policy are added. The
bundled data and model are illustrative and should not be used for safety
decisions.

## API

- `GET /api/stats` — dashboard statistics.
- `GET /api/locations` — coastal location records.
- `POST /api/locations` and `DELETE /api/locations/<id>` — location administration.
- `GET /api/predictions` — saved prediction history.
- `POST /api/predict` — run and save a Random Forest prediction.
- `POST /api/scenario` — compare current and hypothetical model results without saving a prediction.
- `GET /api/shoreline` — reports whether shoreline transect data is available (currently unavailable).

This project is not an operational warning system.
