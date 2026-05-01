def normalize_drug_name(drug_name):
    return drug_name.split("(")[0].strip()


def parse_drug_list(text):
    if not text:
        return []
    separators = [",", ";", "\n"]
    normalized = text
    for sep in separators[1:]:
        normalized = normalized.replace(sep, separators[0])
    return [item.strip().lower() for item in normalized.split(separators[0]) if item.strip()]


def check_drug_interactions(recommended_drug, current_medications):
    interactions = []
    med_list = parse_drug_list(current_medications)
    drug = normalize_drug_name(recommended_drug).lower()

    interaction_map = {
        "ciprofloxacin": [
            ("ibuprofen", "NSAIDs may increase CNS stimulation/seizure risk with ciprofloxacin."),
            ("warfarin", "Ciprofloxacin can increase warfarin effect; monitor INR closely."),
            ("theophylline", "Ciprofloxacin may raise theophylline levels and toxicity risk."),
        ],
        "ceftriaxone": [
            ("calcium", "Do not mix ceftriaxone with IV calcium-containing solutions in the same line."),
        ],
        "artemether-lumefantrine": [
            ("rifampicin", "Rifampicin can reduce artemether-lumefantrine exposure and effectiveness."),
            ("carbamazepine", "Enzyme inducers can reduce artemether-lumefantrine concentrations."),
        ],
    }

    for interacting_med, note in interaction_map.get(drug, []):
        if any(interacting_med in med for med in med_list):
            interactions.append(note)
    return interactions


def check_contraindications(drug_name, patient_data):
    drug = normalize_drug_name(drug_name)
    warnings = []

    if patient_data.get("pregnancy", 0) == 1 and drug == "Ciprofloxacin":
        warnings.append("Ciprofloxacin is contraindicated in pregnancy.")

    if patient_data.get("renal_impairment", 0) == 1 and drug in {"Ciprofloxacin", "Artesunate"}:
        warnings.append(f"{drug} requires dose adjustment in renal impairment.")

    if patient_data.get("age", 100) < 12 and drug == "Ciprofloxacin":
        warnings.append("Avoid Ciprofloxacin in children under 12; use pediatric alternative.")

    return warnings


def get_dosage_guidance(recommended_drug, patient_data, diagnosis):
    drug = normalize_drug_name(recommended_drug)
    age = int(patient_data.get("age", 30))
    pregnancy = int(patient_data.get("pregnancy", 0))
    renal_impairment = int(patient_data.get("renal_impairment", 0))

    guidance = []
    if drug == "Artemether-Lumefantrine":
        guidance.append("Typical regimen for uncomplicated malaria: 6-dose ACT schedule over 3 days under clinician supervision.")
        guidance.append("Take with food/milk to improve lumefantrine absorption.")
    elif drug == "Artesunate":
        guidance.append("Dose selection should be individualized to renal status and local protocol.")
    elif drug == "Ceftriaxone":
        guidance.append("Parenteral dosing should follow facility protocol and clinician review.")
    elif drug == "Azithromycin":
        guidance.append("Use weight-based pediatric dosing where applicable.")
    elif drug == "Ciprofloxacin":
        guidance.append("Use only when age/risk profile is suitable and local resistance guidance supports it.")

    if age < 12:
        guidance.append("Pediatric pathway active: use age/weight-based dosing only.")
    if pregnancy == 1:
        guidance.append("Pregnancy pathway active: only pregnancy-safe regimen with obstetric/clinical supervision.")
    if renal_impairment == 1:
        guidance.append("Renal impairment reported: verify dose interval and renal-adjusted plan before dispensing.")
    if diagnosis == "Co-infection":
        guidance.append("Co-infection pathway: integrated dual-therapy timing and compatibility review required.")

    return guidance


def get_safe_recommendations(recommended_drug, patient_data, diagnosis=None):
    contraindications = check_contraindications(recommended_drug, patient_data)
    interaction_warnings = check_drug_interactions(
        recommended_drug, patient_data.get("current_medications", "")
    )
    dosage_guidance = get_dosage_guidance(recommended_drug, patient_data, diagnosis)
    return {
        "drug": recommended_drug,
        "contraindications": contraindications,
        "drug_interactions": interaction_warnings,
        "dosage_guidance": dosage_guidance,
        "is_safe": len(contraindications) == 0 and len(interaction_warnings) == 0,
    }


if __name__ == "__main__":
    # Quick example run when executing this file directly.
    sample_patient = {"pregnancy": 1, "renal_impairment": 0, "age": 26}
    sample_drug = "Ciprofloxacin (standard dose)"
    result = get_safe_recommendations(sample_drug, sample_patient)
    print("Safety check result:")
    print(result)