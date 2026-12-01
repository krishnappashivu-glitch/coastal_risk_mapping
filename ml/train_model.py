import os
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
import joblib


def train_and_save():
    # Get paths
    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(base_dir, "dataset.csv")
    model_path = os.path.join(base_dir, "saved_model.pkl")

    # Load existing dataset
    print("Loading coastal risk dataset...")
    df = pd.read_csv(csv_path)

    print(f"Dataset loaded successfully: {len(df)} records")
    print(f"Columns: {list(df.columns)}")

    # Features used by the model
    feature_cols = [
        "elevation_m",
        "distance_from_shore_km",
        "annual_rainfall_mm",
        "sea_level_change_mm_per_year",
        "erosion_rate_m_per_year",
        "population_density_per_km2",
        "flood_frequency_per_year"
    ]

    # Check that required columns exist
    missing_columns = [col for col in feature_cols + ["risk_class"] if col not in df.columns]

    if missing_columns:
        print("\nERROR: Missing columns:")
        for col in missing_columns:
            print(f" - {col}")
        return

    # Input features
    X = df[feature_cols]

    # Target
    y = df["risk_class"]

    print("\nRisk class distribution:")
    print(y.value_counts())

    # Split dataset
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y
    )

    print(f"\nTraining records: {len(X_train)}")
    print(f"Testing records: {len(X_test)}")

    # Create Random Forest model
    print("\nTraining Random Forest Classifier...")

    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=12,
        random_state=42,
        class_weight="balanced"
    )

    model.fit(X_train, y_train)

    # Prediction
    predictions = model.predict(X_test)

    # Accuracy
    accuracy = accuracy_score(y_test, predictions)

    print("\n========================================")
    print("MODEL TRAINING COMPLETE")
    print("========================================")
    print(f"Validation Accuracy: {accuracy * 100:.2f}%")

    print("\nClassification Report:")
    print(classification_report(y_test, predictions))

    # Save model
    joblib.dump(model, model_path)

    print(f"\nModel saved successfully:")
    print(model_path)


if __name__ == "__main__":
    train_and_save()