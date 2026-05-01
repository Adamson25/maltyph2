import os

import joblib
import pandas as pd

from explainer import explain_recommendation, generate_clinical_note, get_feature_importance_explanation
from safety_checker import get_safe_recommendations
from simulate_data import generate_dataset
from train_model import FEATURE_COLUMNS, train_and_save_model

MODEL_PATH = "prescription_model.pkl"
ENCODER_PATH = "label_encoder.pkl"


def ensure_model_files():
    if not (os.path.exists(MODEL_PATH) and os.path.exists(ENCODER_PATH)):
        if not os.path.exists("malaria_typhoid_dataset.csv"):
            generate_dataset().to_csv("malaria_typhoid_dataset.csv", index=False)
        train_and_save_model("malaria_typhoid_dataset.csv")


def load_artifacts():
    ensure_model_files()
    model = joblib.load(MODEL_PATH)
    encoder = joblib.load(ENCODER_PATH)
    return model, encoder


def predict_diagnosis(model, encoder, patient_data):
    features = {col: patient_data.get(col, 0) for col in FEATURE_COLUMNS}
    features_df = pd.DataFrame([features], columns=FEATURE_COLUMNS)
    prediction_encoded = model.predict(features_df)[0]
    diagnosis = encoder.inverse_transform([prediction_encoded])[0]
    probabilities = model.predict_proba(features_df)[0]
    confidence = float(probabilities.max())
    class_probabilities = {
        cls: float(probabilities[idx]) for idx, cls in enumerate(encoder.classes_)
    }
    sorted_probabilities = dict(
        sorted(class_probabilities.items(), key=lambda item: item[1], reverse=True)
    )
    return diagnosis, confidence, sorted_probabilities


def build_guideline_reference(diagnosis):
    references = {
        "Malaria": [
            "WHO Guidelines for malaria (latest update): Use quality-assured ACTs for uncomplicated malaria; avoid oral artemisinin monotherapy.",
            "Pregnancy: treatment should follow trimester-specific clinician-supervised regimens."
        ],
        "Typhoid": [
            "WHO typhoid guidance: prioritize culture-guided management where feasible and align antibiotic choice with local resistance patterns.",
            "Avoid empiric antibiotic reuse when prior treatment failure is reported."
        ],
        "Co-infection": [
            "When malaria and typhoid are both plausible, confirm both pathways and coordinate treatment to avoid incompatible or duplicative therapy.",
            "Escalate to clinician-led review for integrated regimen planning."
        ],
        "Other_Febrile_Illness": [
            "Non-specific febrile syndromes require differential diagnosis and targeted testing before definitive antimicrobial treatment."
        ],
    }
    return references.get(diagnosis, references["Other_Febrile_Illness"])


def build_uncertainty_advisory(confidence):
    if confidence < 0.60:
        return {
            "level": "High uncertainty",
            "message": "Prediction confidence is low. Do not use this output as a standalone diagnosis; prioritize urgent clinical evaluation and confirmatory tests.",
            "needs_clinician_review": True,
        }
    if confidence < 0.75:
        return {
            "level": "Moderate uncertainty",
            "message": "Prediction confidence is moderate. Use this as supportive information only and confirm with targeted diagnostics.",
            "needs_clinician_review": True,
        }
    return {
        "level": "Lower uncertainty",
        "message": "Prediction confidence is relatively high for this model, but final treatment decisions still require clinician judgment.",
        "needs_clinician_review": False,
    }


def get_treatment_recommendation(diagnosis, patient_data):
    if diagnosis == "Malaria":
        if patient_data.get("pregnancy", 0) == 1:
            return "Artemether-Lumefantrine (safe in pregnancy)"
        if patient_data.get("renal_impairment", 0) == 1:
            return "Artesunate (adjust dose for renal function)"
        return "Artemether-Lumefantrine (standard dose)"
    if diagnosis == "Typhoid":
        if patient_data.get("pregnancy", 0) == 1:
            return "Ceftriaxone (safe in pregnancy)"
        if patient_data.get("age", 30) < 12:
            return "Azithromycin (pediatric dose)"
        return "Ciprofloxacin (standard dose)"
    if diagnosis == "Co-infection":
        return "ACT + Ceftriaxone combination therapy"
    return "Further testing required - symptomatic management"


def run_clinical_decision_support(patient_data):
    model, encoder = load_artifacts()
    diagnosis, confidence, probabilities = predict_diagnosis(model, encoder, patient_data)
    recommendation = get_treatment_recommendation(diagnosis, patient_data)
    safety_report = get_safe_recommendations(recommendation, patient_data, diagnosis)
    feature_importance = get_feature_importance_explanation(model, FEATURE_COLUMNS)
    explanation = explain_recommendation(patient_data, diagnosis, feature_importance, model, probabilities)
    explanation["confidence"] = confidence
    clinical_note = generate_clinical_note(patient_data, diagnosis, recommendation, confidence)
    guideline_reference = build_guideline_reference(diagnosis)
    uncertainty_advisory = build_uncertainty_advisory(confidence)

    return {
        "diagnosis": diagnosis,
        "confidence": confidence,
        "probabilities": probabilities,
        "recommendation": recommendation,
        "safety_report": safety_report,
        "explanation": explanation,
        "clinical_note": clinical_note,
        "guideline_reference": guideline_reference,
        "uncertainty_advisory": uncertainty_advisory,
    }


if __name__ == "__main__":
    sample_patient = {
        "age": 28,
        "gender": "Male",
        "fever": 1,
        "headache": 1,
        "fatigue": 1,
        "nausea": 0,
        "abdominal_pain": 0,
        "platelet_count": 85,
        "white_blood_cell": 5200,
        "bilirubin": 2.3,
        "ast_level": 95,
        "pregnancy": 0,
        "renal_impairment": 0,
    }
    output = run_clinical_decision_support(sample_patient)
    print(output["diagnosis"], f"({output['confidence']:.1%})")
    print(output["recommendation"])
    if output["safety_report"]["contraindications"]:
        print("Warnings:", output["safety_report"]["contraindications"])