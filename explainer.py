import pandas as pd

def explain_recommendation(patient_data, prediction, feature_importance, model, probabilities=None):
    explanation = {
        "summary": "",
        "key_factors": [],
        "confidence": 0.0,
        "alternative_considerations": [],
        "rationale": [],
    }

    symptoms = []
    if patient_data.get("fever", 0) == 1:
        symptoms.append("fever")
    if patient_data.get("headache", 0) == 1:
        symptoms.append("headache")
    if patient_data.get("fatigue", 0) == 1:
        symptoms.append("fatigue")
    if patient_data.get("nausea", 0) == 1:
        symptoms.append("nausea")
    if patient_data.get("abdominal_pain", 0) == 1:
        symptoms.append("abdominal pain")

    lab_findings = []
    if patient_data.get("platelet_count", 300) < 150:
        lab_findings.append(f"low platelets ({patient_data['platelet_count']})")
    if patient_data.get("bilirubin", 0.5) > 1.2:
        lab_findings.append(f"elevated bilirubin ({patient_data['bilirubin']})")
    if patient_data.get("white_blood_cell", 8000) > 10000:
        lab_findings.append(f"elevated WBC ({patient_data['white_blood_cell']})")

    symptom_text = ", ".join(symptoms) if symptoms else "non-specific symptoms"
    explanation["summary"] = f"The patient presents with {symptom_text}. "

    if lab_findings:
        explanation["summary"] += f"Laboratory findings show {', '.join(lab_findings)}. "

    if feature_importance is not None:
        top_features = feature_importance.head(3)["feature"].tolist()
        explanation["key_factors"] = top_features
        explanation["summary"] += f"Top model factors: {', '.join(top_features)}. "

    if prediction == "Malaria":
        explanation["summary"] += (
            "Pattern is more compatible with malaria due to fever plus hematologic/liver marker profile."
        )
        explanation["rationale"] = [
            "Fever with low platelet tendency supports malaria-like patterning.",
            "Bilirubin and AST trends can reinforce malaria-related systemic involvement.",
        ]
        explanation["alternative_considerations"] = ["Dengue fever", "Leptospirosis", "Bacterial sepsis"]
    elif prediction == "Typhoid":
        explanation["summary"] += (
            "Pattern is more compatible with typhoid due to gastrointestinal symptoms and inflammatory profile."
        )
        explanation["rationale"] = [
            "Abdominal pain and nausea are stronger typhoid-oriented contributors.",
            "Higher white blood cell patterns can align with enteric bacterial infection.",
        ]
        explanation["alternative_considerations"] = ["Viral gastroenteritis", "Malaria", "Appendicitis"]
    elif prediction == "Co-infection":
        explanation["summary"] += "Both malaria-like and typhoid-like features are present, suggesting co-infection."
        explanation["rationale"] = [
            "Concurrent malaria-leaning and typhoid-leaning symptom/lab features are present.",
            "Combined pattern supports clinician-led integrated treatment planning.",
        ]
        explanation["alternative_considerations"] = ["Severe malaria", "Typhoid plus other febrile illness"]
    else:
        explanation["summary"] += "Current findings are not specific; further diagnostics are recommended."
        explanation["rationale"] = [
            "Input profile is non-specific and does not clearly separate common febrile causes.",
            "Targeted confirmatory tests are required before treatment decisions.",
        ]

    if probabilities:
        ranked = sorted(probabilities.items(), key=lambda item: item[1], reverse=True)
        top_two = ranked[:2]
        explanation["summary"] += (
            f" Predicted class distribution: "
            f"{', '.join([f'{label} {score:.1%}' for label, score in top_two])}."
        )

    return explanation

def get_feature_importance_explanation(model, feature_names):
    if hasattr(model, "feature_importances_"):
        importance_df = pd.DataFrame({
            "feature": feature_names,
            "importance": model.feature_importances_,
        }).sort_values("importance", ascending=False)
        return importance_df
    return None

def generate_clinical_note(patient_data, prediction, recommendation, confidence):
    note = f"""
    CLINICAL DECISION SUPPORT SUMMARY
    =================================
    
    Patient Summary:
    - Age: {patient_data.get('age', 'N/A')} years
    - Gender: {patient_data.get('gender', 'N/A')}
    - Pregnancy Status: {'Yes' if patient_data.get('pregnancy', 0) == 1 else 'No'}
    - Renal Impairment: {'Yes' if patient_data.get('renal_impairment', 0) == 1 else 'No'}
    
    Key Clinical Features:
    - Fever: {'Present' if patient_data.get('fever', 0) == 1 else 'Absent'}
    - Headache: {'Present' if patient_data.get('headache', 0) == 1 else 'Absent'}
    - Abdominal Pain: {'Present' if patient_data.get('abdominal_pain', 0) == 1 else 'Absent'}
    
    Laboratory Findings:
    - Platelet Count: {patient_data.get('platelet_count', 'N/A')}
    - Bilirubin: {patient_data.get('bilirubin', 'N/A')}
    - AST Level: {patient_data.get('ast_level', 'N/A')}
    
    AI Diagnosis: {prediction}
    Confidence: {confidence:.1%}
    
    Recommended Treatment: {recommendation}
    
    Safety Check: Completed (review warnings section in app output).
    
    Note: This is an AI-assisted recommendation. Final clinical decision rests with the attending physician.
    """
    return note