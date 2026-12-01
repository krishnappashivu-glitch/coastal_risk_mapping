import os
import sqlite3
from datetime import datetime

from dotenv import load_dotenv

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import joblib
import numpy as np
import pandas as pd


# =========================================================
# SETUP PATHS
# =========================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(BASE_DIR)

load_dotenv(os.path.join(ROOT_DIR, ".env"))

FRONTEND_DIR = os.path.join(ROOT_DIR, "frontend")
DB_DIR = os.path.join(BASE_DIR, "database")
DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(DB_DIR, "coastal_risk.db"))
MODEL_PATH = os.path.join(ROOT_DIR, "ml", "saved_model.pkl")
MODEL_FEATURES = [
    "elevation_m",
    "distance_from_shore_km",
    "annual_rainfall_mm",
    "sea_level_change_mm_per_year",
    "erosion_rate_m_per_year",
    "population_density_per_km2",
    "flood_frequency_per_year"
]

os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)


# =========================================================
# FLASK APP
# =========================================================

app = Flask(
    __name__,
    static_folder=FRONTEND_DIR,
    static_url_path=""
)

cors_origins = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "").split(",") if origin.strip()]
if cors_origins:
    CORS(app, resources={r"/api/*": {"origins": cors_origins}})


# =========================================================
# LOAD TRAINED ML MODEL
# =========================================================

if os.path.exists(MODEL_PATH):
    ml_model = joblib.load(MODEL_PATH)
    print("AI model loaded successfully.")
else:
    ml_model = None
    print(
        "WARNING: saved_model.pkl not found! "
        "Run 'python ml/train_model.py' first."
    )


# =========================================================
# RISK LABELS
# =========================================================

# New model predicts:
# Low / Medium / High
#
# We convert these into the labels used by the application.

RISK_LABELS = {
    "Low": "Low Risk",
    "Medium": "Medium Risk",
    "High": "High Risk",

    # Also support labels that may already contain "Risk"
    "Low Risk": "Low Risk",
    "Medium Risk": "Medium Risk",
    "High Risk": "High Risk"
}


def normalize_risk_label(label):
    normalized = str(label).strip().lower().removesuffix(" risk")
    risk_level = {
        "low": "Low Risk",
        "medium": "Medium Risk",
        "high": "High Risk"
    }.get(normalized)
    if risk_level is None:
        raise ValueError(f"Unsupported model risk class: {label}")
    return risk_level


FEATURE_LABELS = {
    "elevation_m": "Elevation",
    "distance_from_shore_km": "Distance from shore",
    "annual_rainfall_mm": "Annual rainfall",
    "sea_level_change_mm_per_year": "Sea-level change",
    "erosion_rate_m_per_year": "Erosion rate",
    "population_density_per_km2": "Population density",
    "flood_frequency_per_year": "Flood frequency"
}


def run_model_prediction(values):
    features = pd.DataFrame([[values[key] for key in MODEL_FEATURES]], columns=MODEL_FEATURES)
    predicted_label = str(ml_model.predict(features)[0])
    probabilities = ml_model.predict_proba(features)[0]
    classes = [str(value) for value in ml_model.classes_]
    normalized_probabilities = {
        name: 0.0 for name in ("Low", "Medium", "High")
    }

    for class_name, probability in zip(classes, probabilities):
        key = class_name.strip().lower().removesuffix(" risk").title()
        if key in normalized_probabilities:
            normalized_probabilities[key] = round(float(probability) * 100, 1)

    importance_values = getattr(ml_model, "feature_importances_", None)
    global_importance = []
    if importance_values is not None:
        global_importance = [
            {
                "feature": key,
                "label": FEATURE_LABELS.get(key, key),
                "importance": float(value)
            }
            for key, value in zip(MODEL_FEATURES, importance_values)
        ]
        global_importance.sort(key=lambda item: item["importance"], reverse=True)

    normalized_label = predicted_label.strip().lower().removesuffix(" risk").title()
    return {
        "risk_level": normalize_risk_label(predicted_label),
        "probability": normalized_probabilities.get(normalized_label, 0.0),
        "class_probabilities": normalized_probabilities,
        "global_feature_importance": global_importance
    }


# =========================================================
# DATABASE CONNECTION
# =========================================================

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# =========================================================
# INITIALIZE DATABASE
# =========================================================

def init_db():

    conn = get_db_connection()
    cursor = conn.cursor()

    # -----------------------------------------------------
    # Coastal locations table
    # -----------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS coastal_locations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            state TEXT NOT NULL,
            lat REAL NOT NULL,
            lng REAL NOT NULL,
            elevation REAL NOT NULL,
            distance_km REAL NOT NULL,
            rainfall_mm REAL NOT NULL,
            sea_level_rise REAL NOT NULL,
            erosion_rate REAL NOT NULL,
            pop_density INTEGER NOT NULL,
            flood_freq INTEGER NOT NULL,
            risk_level TEXT NOT NULL,
            risk_probability REAL NOT NULL
        )
    """)

    # -----------------------------------------------------
    # Predictions table
    # -----------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location_name TEXT NOT NULL,
            state TEXT,
            elevation REAL,
            distance_km REAL,
            rainfall_mm REAL,
            sea_level_rise REAL,
            erosion_rate REAL,
            pop_density INTEGER,
            flood_freq INTEGER,
            predicted_risk TEXT,
            probability REAL,
            timestamp TEXT
        )
    """)

    # -----------------------------------------------------
    # Seed initial locations
    # -----------------------------------------------------

    cursor.execute(
        "SELECT COUNT(*) FROM coastal_locations"
    )

    if cursor.fetchone()[0] == 0:

        seed_locations = [

            (
                "Mangaluru Coast",
                "Karnataka",
                12.9141,
                74.8560,
                4.2,
                0.8,
                3450.0,
                3.8,
                3.4,
                4200,
                7,
                "High Risk",
                88.5
            ),

            (
                "Karwar Bay",
                "Karnataka",
                14.8185,
                74.1416,
                11.5,
                2.5,
                3100.0,
                2.9,
                1.8,
                1800,
                3,
                "Medium Risk",
                64.2
            ),

            (
                "Udupi Malpe Beach",
                "Karnataka",
                13.3524,
                74.7037,
                3.8,
                0.5,
                3600.0,
                3.9,
                3.9,
                3100,
                8,
                "High Risk",
                91.2
            ),

            (
                "Kochi Fort Shoreline",
                "Kerala",
                9.9658,
                76.2421,
                2.1,
                0.4,
                3050.0,
                4.2,
                4.5,
                7800,
                9,
                "High Risk",
                94.6
            ),

            (
                "Alappuzha Coast",
                "Kerala",
                9.4981,
                76.3388,
                1.8,
                0.3,
                2980.0,
                4.4,
                4.8,
                5400,
                10,
                "High Risk",
                96.1
            ),

            (
                "Kozhikode Beach",
                "Kerala",
                11.2588,
                75.7804,
                8.4,
                1.9,
                3200.0,
                3.1,
                2.2,
                4900,
                4,
                "Medium Risk",
                68.0
            ),

            (
                "Marina Beach, Chennai",
                "Tamil Nadu",
                13.0500,
                80.2824,
                3.5,
                0.6,
                1400.0,
                4.1,
                3.7,
                9800,
                8,
                "High Risk",
                89.4
            ),

            (
                "Kanyakumari Cape",
                "Tamil Nadu",
                8.0883,
                77.5385,
                14.2,
                2.2,
                1150.0,
                2.8,
                2.1,
                2600,
                3,
                "Medium Risk",
                59.5
            ),

            (
                "Rameswaram Island",
                "Tamil Nadu",
                9.2876,
                79.3129,
                2.5,
                0.4,
                980.0,
                4.3,
                4.1,
                2200,
                7,
                "High Risk",
                85.7
            ),

            (
                "Panaji Miramar",
                "Goa",
                15.4820,
                73.8075,
                6.5,
                1.2,
                2900.0,
                3.2,
                2.4,
                3300,
                4,
                "Medium Risk",
                66.8
            ),

            (
                "Palolem South Cove",
                "Goa",
                15.0100,
                74.0232,
                18.0,
                4.5,
                2850.0,
                2.1,
                0.9,
                950,
                1,
                "Low Risk",
                82.4
            ),

            (
                "Colaba Mumbai Coast",
                "Maharashtra",
                18.9067,
                72.8147,
                2.8,
                0.3,
                2400.0,
                4.5,
                3.2,
                11500,
                9,
                "High Risk",
                95.3
            ),

            (
                "Ratnagiri Coastline",
                "Maharashtra",
                16.9902,
                73.3120,
                15.6,
                3.8,
                3150.0,
                2.4,
                1.4,
                1400,
                2,
                "Low Risk",
                79.0
            ),

            (
                "Alibaug Shore",
                "Maharashtra",
                18.6414,
                72.8722,
                5.2,
                1.1,
                2350.0,
                3.5,
                2.9,
                2800,
                5,
                "Medium Risk",
                71.4
            ),

            (
                "Visakhapatnam RK Beach",
                "Andhra Pradesh",
                17.7143,
                83.3236,
                4.8,
                0.7,
                1250.0,
                4.0,
                4.3,
                6200,
                8,
                "High Risk",
                90.8
            ),

            (
                "Kakinada Bay",
                "Andhra Pradesh",
                16.9891,
                82.2475,
                2.4,
                0.5,
                1180.0,
                4.2,
                3.8,
                4100,
                7,
                "High Risk",
                87.9
            ),

            (
                "Nellore Pulicat Coast",
                "Andhra Pradesh",
                14.4426,
                80.1500,
                16.5,
                5.2,
                1050.0,
                2.0,
                1.1,
                1100,
                1,
                "Low Risk",
                84.5
            )
        ]

        cursor.executemany("""
            INSERT INTO coastal_locations
            (
                name,
                state,
                lat,
                lng,
                elevation,
                distance_km,
                rainfall_mm,
                sea_level_rise,
                erosion_rate,
                pop_density,
                flood_freq,
                risk_level,
                risk_probability
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, seed_locations)

        # Add initial prediction

        cursor.execute("""
            INSERT INTO predictions
            (
                location_name,
                state,
                elevation,
                distance_km,
                rainfall_mm,
                sea_level_rise,
                erosion_rate,
                pop_density,
                flood_freq,
                predicted_risk,
                probability,
                timestamp
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "Kochi Fort Shoreline",
            "Kerala",
            2.1,
            0.4,
            3050.0,
            4.2,
            4.5,
            7800,
            9,
            "High Risk",
            94.6,
            datetime.now().strftime("%Y-%m-%d %H:%M")
        ))

    conn.commit()
    conn.close()


init_db()


# =========================================================
# FRONTEND ROUTES
# =========================================================

@app.route("/")
def serve_index():
    return send_from_directory(
        FRONTEND_DIR,
        "index.html"
    )


@app.route("/favicon.ico")
def serve_favicon():
    return "", 204


@app.route("/<path:filename>")
def serve_static(filename):
    return send_from_directory(
        FRONTEND_DIR,
        filename
    )


# =========================================================
# DASHBOARD STATISTICS
# =========================================================

@app.route("/api/stats", methods=["GET"])
def get_stats():

    conn = get_db_connection()

    locations = conn.execute(
        "SELECT * FROM coastal_locations"
    ).fetchall()

    recent_preds = conn.execute(
        "SELECT * FROM predictions ORDER BY id DESC LIMIT 6"
    ).fetchall()

    conn.close()

    total = len(locations)

    high = sum(
        1 for loc in locations
        if loc["risk_level"] == "High Risk"
    )

    medium = sum(
        1 for loc in locations
        if loc["risk_level"] == "Medium Risk"
    )

    low = sum(
        1 for loc in locations
        if loc["risk_level"] == "Low Risk"
    )

    risk_pct = (
        round(((high * 1.0 + medium * 0.5) / total) * 100, 1)
        if total > 0
        else 0
    )
    average_population_density = round(
        sum(loc["pop_density"] for loc in locations) / total, 1
    ) if total else None
    average_model_confidence = round(
        sum(loc["risk_probability"] for loc in locations) / total, 1
    ) if total else None

    states = {}

    for loc in locations:

        st = loc["state"]

        if st not in states:
            states[st] = {
                "high": 0,
                "medium": 0,
                "low": 0,
                "avg_erosion": [],
                "avg_flood": []
            }

        if loc["risk_level"] == "High Risk":
            states[st]["high"] += 1

        elif loc["risk_level"] == "Medium Risk":
            states[st]["medium"] += 1

        else:
            states[st]["low"] += 1

        states[st]["avg_erosion"].append(
            loc["erosion_rate"]
        )

        states[st]["avg_flood"].append(
            loc["flood_freq"]
        )

    state_summary = {}

    for st, data in states.items():

        state_summary[st] = {
            "high": data["high"],
            "medium": data["medium"],
            "low": data["low"],
            "avg_erosion": round(
                sum(data["avg_erosion"]) /
                len(data["avg_erosion"]),
                2
            ),
            "avg_flood": round(
                sum(data["avg_flood"]) /
                len(data["avg_flood"]),
                1
            )
        }

    return jsonify({
        "total_locations": total,
        "high_risk": high,
        "medium_risk": medium,
        "low_risk": low,
        "coastal_risk_percentage": risk_pct,
        "average_risk_severity_index": risk_pct,
        "average_population_density": average_population_density,
        "average_model_confidence": average_model_confidence,
        "state_summary": state_summary,
        "recent_activity": [
            dict(row) for row in recent_preds
        ]
    })


# =========================================================
# GET LOCATIONS
# =========================================================

@app.route("/api/locations", methods=["GET"])
def get_locations():

    state_filter = request.args.get(
        "state",
        ""
    ).strip()

    conn = get_db_connection()

    if state_filter and state_filter.lower() != "all":

        rows = conn.execute(
            """
            SELECT *
            FROM coastal_locations
            WHERE state LIKE ?
            """,
            (f"%{state_filter}%",)
        ).fetchall()

    else:

        rows = conn.execute(
            "SELECT * FROM coastal_locations"
        ).fetchall()

    conn.close()

    return jsonify([
        dict(row) for row in rows
    ])


# =========================================================
# ADD LOCATION
# =========================================================

@app.route("/api/locations", methods=["POST"])
def add_location():

    data = request.json

    try:

        # Seven model features
        feature_values = [[
            float(data["elevation"]),
            float(data["distance_km"]),
            float(data["rainfall_mm"]),
            float(data["sea_level_rise"]),
            float(data["erosion_rate"]),
            float(data["pop_density"]),
            float(data["flood_freq"])
        ]]

        coordinates = [float(data["lat"]), float(data["lng"])]
        if not np.isfinite(feature_values).all() or not np.isfinite(coordinates).all():
            raise ValueError("All coordinates and environmental values must be finite numbers.")
        if not -90 <= coordinates[0] <= 90 or not -180 <= coordinates[1] <= 180:
            raise ValueError("Latitude must be between -90 and 90 and longitude between -180 and 180.")
        if (np.array(feature_values) < 0).any():
            raise ValueError("Environmental values cannot be negative.")

        features = pd.DataFrame(feature_values, columns=MODEL_FEATURES)

        if ml_model:

            # NEW MODEL RETURNS:
            # Low / Medium / High

            predicted_label = str(
                ml_model.predict(features)[0]
            )

            probs = ml_model.predict_proba(features)[0]

            risk_level = normalize_risk_label(predicted_label)

            class_names = [
                str(c)
                for c in ml_model.classes_
            ]

            predicted_index = class_names.index(
                predicted_label
            )

            risk_prob = round(
                float(probs[predicted_index]) * 100,
                1
            )

        else:

            risk_level = "Medium Risk"
            risk_prob = 75.0

        conn = get_db_connection()

        conn.execute("""
            INSERT INTO coastal_locations
            (
                name,
                state,
                lat,
                lng,
                elevation,
                distance_km,
                rainfall_mm,
                sea_level_rise,
                erosion_rate,
                pop_density,
                flood_freq,
                risk_level,
                risk_probability
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data["name"],
            data["state"],
            coordinates[0],
            coordinates[1],
            float(data["elevation"]),
            float(data["distance_km"]),
            float(data["rainfall_mm"]),
            float(data["sea_level_rise"]),
            float(data["erosion_rate"]),
            float(data["pop_density"]),
            float(data["flood_freq"]),
            risk_level,
            risk_prob
        ))

        conn.commit()
        conn.close()

        return jsonify({
            "message": "Location added and classified successfully",
            "risk_level": risk_level
        }), 201

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 400


# =========================================================
# DELETE LOCATION
# =========================================================

@app.route("/api/locations/<int:loc_id>", methods=["DELETE"])
def delete_location(loc_id):

    conn = get_db_connection()

    conn.execute(
        "DELETE FROM coastal_locations WHERE id = ?",
        (loc_id,)
    )

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Location deleted"
    })


# =========================================================
# AI RISK PREDICTION
# =========================================================

@app.route("/api/predict", methods=["POST"])
def predict_risk():

    if not ml_model:

        return jsonify({
            "error": "AI Model not loaded. Run train_model.py first."
        }), 500

    data = request.json

    try:

        # -------------------------------------------------
        # Read input values
        # -------------------------------------------------

        location_name = data.get(
            "location_name",
            "Custom Coastal Zone"
        )

        state = data.get(
            "state",
            "Indian Coastline"
        )

        elevation = float(
            data["elevation"]
        )

        distance_km = float(
            data["distance_km"]
        )

        rainfall_mm = float(
            data["rainfall_mm"]
        )

        sea_level_rise = float(
            data["sea_level_rise"]
        )

        erosion_rate = float(
            data["erosion_rate"]
        )

        pop_density = float(
            data["pop_density"]
        )

        flood_freq = float(
            data["flood_freq"]
        )

        numeric_inputs = [
            elevation,
            distance_km,
            rainfall_mm,
            sea_level_rise,
            erosion_rate,
            pop_density,
            flood_freq
        ]
        if not np.isfinite(numeric_inputs).all() or any(value < 0 for value in numeric_inputs):
            raise ValueError("Environmental values must be finite, non-negative numbers.")


        model_result = run_model_prediction({
            "elevation_m": elevation,
            "distance_from_shore_km": distance_km,
            "annual_rainfall_mm": rainfall_mm,
            "sea_level_change_mm_per_year": sea_level_rise,
            "erosion_rate_m_per_year": erosion_rate,
            "population_density_per_km2": pop_density,
            "flood_frequency_per_year": flood_freq
        })
        risk_level = model_result["risk_level"]
        confidence = model_result["probability"]


        # =================================================
        # RISK FACTORS
        # =================================================

        factors = []

        if elevation < 5.0:

            factors.append(
                f"Critically low coastal elevation "
                f"({elevation}m above MSL) increases "
                f"storm surge inundation."
            )

        if distance_km < 1.5:

            factors.append(
                f"Immediate proximity to shoreline "
                f"({distance_km} km) exposes infrastructure "
                f"to wave impact."
            )

        if erosion_rate > 3.0:

            factors.append(
                f"Severe shoreline erosion rate "
                f"({erosion_rate} m/yr) threatens "
                f"coastal land stability."
            )

        if sea_level_rise > 3.5:

            factors.append(
                f"Accelerated local sea-level rise "
                f"({sea_level_rise} mm/yr) compounds "
                f"high-tide flooding."
            )

        if flood_freq >= 6:

            factors.append(
                f"High historical flood frequency "
                f"({flood_freq} events/year) indicates "
                f"recurring drainage stress."
            )

        if pop_density > 5000:

            factors.append(
                f"High population density "
                f"({pop_density}/km²) elevates "
                f"socio-economic exposure."
            )

        if not factors:

            factors.append(
                "Favorable elevation buffer and moderate "
                "shoreline erosion keep structural exposure manageable."
            )


        # =================================================
        # RECOMMENDATIONS
        # =================================================

        if risk_level == "High Risk":

            recommendations = [

                "Establish strict Coastal Regulation Zone "
                "(CRZ) no-construction buffers within 500m "
                "of high-tide line.",

                "Deploy bio-shields (mangrove restoration) "
                "and engineered seawalls/groynes in "
                "high-erosion sectors.",

                "Upgrade stormwater drainage capacity and "
                "install automated tidal surge early-warning sensors.",

                "Develop localized evacuation corridors "
                "and flood-resilient zoning codes."
            ]

        elif risk_level == "Medium Risk":

            recommendations = [

                "Conduct bi-annual shoreline bathymetry "
                "and erosion monitoring using satellite/drone surveys.",

                "Restore coastal sand dunes and native vegetation "
                "to act as natural wave-energy dissipators.",

                "Enforce plinth-level elevation standards "
                "for new residential and commercial developments."
            ]

        else:

            recommendations = [

                "Maintain existing natural coastal buffers "
                "and prevent unregulated sand mining.",

                "Continue periodic monsoon rainfall and "
                "sea-level gauge monitoring.",

                "Promote sustainable coastal tourism "
                "and eco-friendly land management."
            ]

        if erosion_rate > 3.0:
            recommendations.append(
                "Prioritize shoreline monitoring and erosion assessment for this location."
            )
        if flood_freq >= 6:
            recommendations.append(
                "Prioritize local flood-risk assessment and drainage monitoring."
            )
        if elevation < 5.0:
            recommendations.append(
                "Prioritize low-elevation coastal zones for further site assessment."
            )
        if sea_level_rise > 3.5:
            recommendations.append(
                "Review available local sea-level observations and their measurement period."
            )
        recommendations = list(dict.fromkeys(recommendations))


        # =================================================
        # SAVE PREDICTION
        # =================================================

        timestamp = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        conn = get_db_connection()

        conn.execute("""
            INSERT INTO predictions
            (
                location_name,
                state,
                elevation,
                distance_km,
                rainfall_mm,
                sea_level_rise,
                erosion_rate,
                pop_density,
                flood_freq,
                predicted_risk,
                probability,
                timestamp
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            location_name,
            state,
            elevation,
            distance_km,
            rainfall_mm,
            sea_level_rise,
            erosion_rate,
            pop_density,
            flood_freq,
            risk_level,
            confidence,
            timestamp
        ))

        conn.commit()
        conn.close()


        # =================================================
        # RESPONSE TO FRONTEND
        # =================================================

        # Get probabilities by class name instead of
        # assuming that [0], [1], [2] always correspond
        # to Low, Medium, High.

        return jsonify({

            "location_name": location_name,

            "state": state,

            "risk_level": risk_level,

            "probability": confidence,

            "class_probabilities": model_result["class_probabilities"],

            "global_feature_importance": model_result["global_feature_importance"],

            "factors": factors,

            "recommendations": recommendations,

            "timestamp": timestamp,

            "disclaimer":
                "Simulated AI Assessment for Academic "
                "Demonstration Only — Not an Official "
                "Government Disaster Warning."
        })


    except Exception as e:

        return jsonify({
            "error":
                f"Invalid input parameters: {str(e)}"
        }), 400


# =========================================================
# GET PREDICTIONS
# =========================================================

@app.route("/api/scenario", methods=["POST"])
def predict_scenario():
    if ml_model is None:
        return jsonify({"error": "The prediction model is unavailable."}), 503

    data = request.get_json(silent=True) or {}
    inputs = data.get("inputs")
    adjustments = data.get("adjustments", {})
    input_fields = {
        "elevation_m": "elevation",
        "distance_from_shore_km": "distance_km",
        "annual_rainfall_mm": "rainfall_mm",
        "sea_level_change_mm_per_year": "sea_level_rise",
        "erosion_rate_m_per_year": "erosion_rate",
        "population_density_per_km2": "pop_density",
        "flood_frequency_per_year": "flood_freq"
    }

    try:
        if not isinstance(inputs, dict) or not isinstance(adjustments, dict):
            raise ValueError("Scenario inputs and adjustments must be objects.")

        current_values = {
            feature: float(inputs[field])
            for feature, field in input_fields.items()
        }
        if not np.isfinite(list(current_values.values())).all() or any(
            value < 0 for value in current_values.values()
        ):
            raise ValueError("Scenario values must be finite and non-negative.")

        scenario_values = current_values.copy()
        scenario_fields = {
            "sea_level_rise": "sea_level_change_mm_per_year",
            "erosion_rate": "erosion_rate_m_per_year",
            "flood_freq": "flood_frequency_per_year"
        }
        comparison = []
        for field, feature in scenario_fields.items():
            percent = float(adjustments.get(field, 0))
            if not np.isfinite(percent) or percent < 0 or percent > 500:
                raise ValueError("Scenario adjustments must be between 0% and 500%.")
            current = current_values[feature]
            changed = current * (1 + percent / 100)
            scenario_values[feature] = changed
            comparison.append({
                "field": field,
                "current": current,
                "scenario": changed,
                "change_percent": percent
            })

        return jsonify({
            "current": run_model_prediction(current_values),
            "scenario": run_model_prediction(scenario_values),
            "parameters": comparison,
            "disclaimer": "Scenario values are hypothetical inputs to the existing model, not forecasts."
        })
    except (KeyError, TypeError, ValueError) as error:
        return jsonify({"error": f"Invalid scenario input: {error}"}), 400
    except Exception:
        app.logger.exception("Scenario prediction failed")
        return jsonify({"error": "Scenario prediction could not be completed."}), 500


@app.route("/api/shoreline", methods=["GET"])
def get_shoreline_data():
    return jsonify({
        "available": False,
        "records": [],
        "message": "Historical shoreline transect data is not included in this project."
    })


@app.route("/api/admin/session", methods=["GET"])
def get_local_admin_session():
    return jsonify({"signedIn": False, "admin": True, "local": True})


# =========================================================
# GET PREDICTIONS
# =========================================================

@app.route("/api/predictions", methods=["GET"])
def get_predictions():

    conn = get_db_connection()

    rows = conn.execute(
        """
        SELECT *
        FROM predictions
        ORDER BY id DESC
        LIMIT 50
        """
    ).fetchall()

    conn.close()

    return jsonify([
        dict(row)
        for row in rows
    ])


# =========================================================
# START SERVER
# =========================================================

if __name__ == "__main__":

    print(
        "Starting AI-Based Coastal Risk Mapping Server "
        "at http://127.0.0.1:5000"
    )

    app.run(
        host=os.getenv("HOST", "127.0.0.1"),
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true",
        port=int(os.getenv("PORT", "5000"))
    )
