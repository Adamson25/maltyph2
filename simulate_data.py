"""simulate_data.py
Run this file first to create your dataset.
"""

from pathlib import Path
import sys

try:
    import numpy as np
    import pandas as pd
except ModuleNotFoundError as exc:
    missing = getattr(exc, "name", "a required package")
    print(f"Missing dependency: {missing}")
    print("Install dependencies with: pip install pandas numpy")
    sys.exit(1)


# Create diagnosis (target variable)
# Malaria: low platelets, fever, high bilirubin
# Typhoid: high WBC, abdominal pain, prolonged fever
# Co-infection: both patterns
# Other: none of the above

def assign_diagnosis(row):
    malaria_score = 0
    typhoid_score = 0

    # Malaria indicators
    if row['platelet_count'] < 150:
        malaria_score += 2
    if row['fever'] == 1:
        malaria_score += 1
    if row['bilirubin'] > 1.2:
        malaria_score += 1

    # Typhoid indicators
    if row['abdominal_pain'] == 1:
        typhoid_score += 2
    if row['nausea'] == 1:
        typhoid_score += 1
    if row['white_blood_cell'] > 10000:
        typhoid_score += 1

    if malaria_score >= 3 and typhoid_score >= 2:
        return 'Co-infection'
    elif malaria_score >= 3:
        return 'Malaria'
    elif typhoid_score >= 2:
        return 'Typhoid'
    else:
        return 'Other_Febrile_Illness'


def generate_dataset(n_patients=2000, seed=42):
    np.random.seed(seed)

    # Generate patient data
    data = {
        'patient_id': range(1, n_patients + 1),
        'age': np.random.randint(1, 80, n_patients),
        'gender': np.random.choice(['Male', 'Female'], n_patients),
        'fever': np.random.choice([0, 1], n_patients, p=[0.1, 0.9]),
        'headache': np.random.choice([0, 1], n_patients, p=[0.3, 0.7]),
        'fatigue': np.random.choice([0, 1], n_patients, p=[0.2, 0.8]),
        'nausea': np.random.choice([0, 1], n_patients, p=[0.5, 0.5]),
        'abdominal_pain': np.random.choice([0, 1], n_patients, p=[0.6, 0.4]),
        'platelet_count': np.random.randint(50, 400, n_patients),  # Low in malaria
        'white_blood_cell': np.random.randint(2000, 15000, n_patients),
        'bilirubin': np.random.uniform(0.3, 8.0, n_patients).round(1),
        'ast_level': np.random.randint(15, 200, n_patients),  # Liver enzyme
        'pregnancy': np.random.choice([0, 1], n_patients, p=[0.95, 0.05]),
        'renal_impairment': np.random.choice([0, 1], n_patients, p=[0.92, 0.08]),
    }

    df = pd.DataFrame(data)

    df['diagnosis'] = df.apply(assign_diagnosis, axis=1)

    # Add recommended treatment based on diagnosis and patient factors
    def assign_treatment(row):
        if row['diagnosis'] == 'Malaria':
            if row['pregnancy'] == 1:
                return 'Artemether-Lumefantrine (safe in pregnancy)'
            if row['renal_impairment'] == 1:
                return 'Artesunate (adjust dose for renal function)'
            return 'Artemether-Lumefantrine (standard dose)'
        if row['diagnosis'] == 'Typhoid':
            if row['pregnancy'] == 1:
                return 'Ceftriaxone (safe in pregnancy)'
            if row['age'] < 12:
                return 'Azithromycin (pediatric dose)'
            return 'Ciprofloxacin (standard dose)'
        if row['diagnosis'] == 'Co-infection':
            return 'ACT + Ceftriaxone combination therapy'
        return 'Further testing required - symptomatic management'

    df['recommended_treatment'] = df.apply(assign_treatment, axis=1)

    return df


def main():
    n_patients = 2000
    df = generate_dataset(n_patients=n_patients, seed=42)

    output_path = Path("malaria_typhoid_dataset.csv").resolve()
    df.to_csv(output_path, index=False)
    print(f"Dataset created with {n_patients} records")
    print(f"Saved to: {output_path}")
    print("\nSample of the data:")
    print(df.head())
    print("\nDiagnosis distribution:")
    print(df['diagnosis'].value_counts())


if __name__ == "__main__":
    main()