from main import run_clinical_decision_support


def run_tests():
    cases = [
        {
            "name": "Likely malaria adult",
            "payload": {
                "age": 28,
                "gender": "Male",
                "fever": 1,
                "headache": 1,
                "fatigue": 1,
                "nausea": 0,
                "abdominal_pain": 0,
                "platelet_count": 80,
                "white_blood_cell": 5400,
                "bilirubin": 2.4,
                "ast_level": 92,
                "pregnancy": 0,
                "renal_impairment": 0,
            },
        },
        {
            "name": "Typhoid in pregnancy",
            "payload": {
                "age": 31,
                "gender": "Female",
                "fever": 1,
                "headache": 0,
                "fatigue": 1,
                "nausea": 1,
                "abdominal_pain": 1,
                "platelet_count": 240,
                "white_blood_cell": 13000,
                "bilirubin": 0.7,
                "ast_level": 42,
                "pregnancy": 1,
                "renal_impairment": 0,
            },
        },
    ]

    for case in cases:
        result = run_clinical_decision_support(case["payload"])
        print(f"\nCase: {case['name']}")
        print(f"Diagnosis: {result['diagnosis']} ({result['confidence']:.1%})")
        print(f"Treatment: {result['recommendation']}")
        if result["safety_report"]["contraindications"]:
            print(f"Warnings: {result['safety_report']['contraindications']}")
        else:
            print("Warnings: none")


if __name__ == "__main__":
    run_tests()
