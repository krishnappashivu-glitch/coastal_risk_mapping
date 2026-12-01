pip install -r requirements.txt# AI-Based Coastal Risk Mapping

A full-stack Web GIS and Machine Learning application designed to assess coastal vulnerability to flooding, erosion, and sea-level rise across Indian coastal states.

## Features
- **Interactive GIS Dashboard:** Real-time KPIs, risk distribution charts, and state-wise erosion/flooding analytics.
- **Leaflet Coastal Map & Heatmap:** Interactive pan/zoom map covering Karnataka, Kerala, Tamil Nadu, Goa, Maharashtra, and Andhra Pradesh with color-coded risk markers and heatmap overlays.
- **Random Forest AI Predictor:** Evaluates 7 environmental features to predict Low, Medium, or High coastal risk with probability scores and mitigation advice.
- **Downloadable PDF Reports:** Generates formatted technical assessment reports via `jsPDF`.
- **Admin & Audit Panel:** Add/remove coastal monitoring stations and inspect historical SQLite prediction logs.

## Quick Start
1. Install dependencies: `pip install -r requirements.txt`
2. Train the ML model: `python ml/train_model.py`
3. Start the server: `python backend/app.py`
4. Open `http://127.0.0.1:5000` in your browser.

*Disclaimer: All predictions and maps use simulated datasets for academic demonstration and are not official disaster alerts.*
