# AI-Based Coastal Risk Mapping

A Flask, SQLite, Leaflet and Random Forest application for screening coastal-location risk from seven environmental inputs. The project includes a map, dashboard, prediction workflow, scenario comparison, admin tools and downloadable reports.

## Features

- **Coastal map:** OpenStreetMap tiles as the default basemap—no CARTO account or API key required—with risk-class markers, state and text filters, location popups and a toggleable risk heat layer.
- **Dashboard:** Database-backed statistics, three summary charts, recent activity, location comparison and a trend chart when enough saved predictions exist.
- **AI analysis:** Existing Random Forest prediction classes, class probabilities, risk factors and screening recommendations, plus model-wide feature importance and hypothetical input scenarios.
- **PDF report:** Prediction inputs, classification, risk factors, recommendations, class probabilities, global model importance, optional scenario comparison, coordinate availability and data limitations.
- **Admin:** Add/delete locations and view prediction history through the existing API and SQLite database.

## Data availability and interpretation

The bundled database and model are project demonstration data, not a live authoritative hazard service. Environmental overlays (shoreline, erosion, flood, elevation and population GIS layers) are not included, so those controls are unavailable. No historical shoreline measurements are included and no shoreline trend is inferred. The map loads OpenStreetMap tiles from `tile.openstreetmap.org`; an internet connection is required and the map displays OpenStreetMap attribution. The risk heat layer visualizes available project location records only.

Feature importance describes the Random Forest globally; it does not establish a causal or location-specific explanation. Scenario analysis applies user-selected percentage changes to three model inputs and reruns the same classifier; it is hypothetical, not a forecast. The risk trend uses saved prediction classifications only and appears after sufficient records exist. Recommendations are project screening guidance, not emergency or official hazard advice.

## Requirements and startup

1. Create and activate a Python environment.
2. Install dependencies: `pip install -r requirements.txt`
3. Optional: train the model with `python ml/train_model.py` (this replaces the bundled model).
4. Start Flask: `python backend/app.py`
5. Open the local URL printed by Flask (default: `http://127.0.0.1:5000`).

## API

- `GET /api/stats` — dashboard statistics.
- `GET /api/locations` — coastal location records.
- `POST /api/locations` and `DELETE /api/locations/<id>` — location administration.
- `GET /api/predictions` — saved prediction history.
- `POST /api/predict` — run and save a Random Forest prediction.
- `POST /api/scenario` — compare current and hypothetical model results without saving a prediction.
- `GET /api/shoreline` — reports whether shoreline transect data is available (currently unavailable).

The SQLite schema and existing prediction endpoint contract remain in place. This project is not an operational warning system.
