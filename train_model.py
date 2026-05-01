import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.preprocessing import LabelEncoder

FEATURE_COLUMNS = [
    "age",
    "fever",
    "headache",
    "fatigue",
    "nausea",
    "abdominal_pain",
    "platelet_count",
    "white_blood_cell",
    "bilirubin",
    "ast_level",
    "pregnancy",
    "renal_impairment",
]


def train_and_save_model(dataset_path="malaria_typhoid_dataset.csv"):
    df = pd.read_csv(dataset_path)
    x = df[FEATURE_COLUMNS].copy()
    y = df["diagnosis"]

    encoder = LabelEncoder()
    y_encoded = encoder.fit_transform(y)

    x_train, x_test, y_train, y_test = train_test_split(
        x,
        y_encoded,
        test_size=0.2,
        random_state=42,
        stratify=y_encoded,
    )

    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=12,
        random_state=42,
        class_weight="balanced",
    )
    model.fit(x_train, y_train)

    y_pred = model.predict(x_test)
    accuracy = accuracy_score(y_test, y_pred)
    cv_scores = cross_val_score(model, x, y_encoded, cv=5)

    print(f"Accuracy: {accuracy:.2%}")
    print(f"CV Mean Accuracy: {cv_scores.mean():.2%}")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=encoder.classes_))

    joblib.dump(model, "prescription_model.pkl")
    joblib.dump(encoder, "label_encoder.pkl")

    feature_importance = (
        pd.DataFrame({"feature": FEATURE_COLUMNS, "importance": model.feature_importances_})
        .sort_values("importance", ascending=False)
        .to_dict(orient="records")
    )
    metrics = {
        "accuracy": round(float(accuracy), 4),
        "cv_scores": [round(float(v), 4) for v in cv_scores],
        "cv_mean_accuracy": round(float(cv_scores.mean()), 4),
        "classes": encoder.classes_.tolist(),
        "feature_importance": feature_importance,
    }
    Path("performance_report.json").write_text(json.dumps(metrics, indent=2))
    print("\nSaved model, encoder, and performance_report.json")
    return metrics


if __name__ == "__main__":
    train_and_save_model()