# AI-Assisted Medical Prescription Recommendation System

Clinical decision support prototype for malaria and typhoid management using synthetic data, machine learning, treatment rules, and safety checks.

## Medical Disclaimer

This software is a research prototype for education/demonstration only.  
It is **not** a replacement for clinical judgment and is **not approved** for real-world clinical deployment.

## Features

- Predicts diagnosis: `Malaria`, `Typhoid`, `Co-infection`, `Other_Febrile_Illness`
- Returns confidence score
- Recommends treatment based on diagnosis + patient context
- Performs basic contraindication checks (pregnancy, renal impairment, pediatric)
- Generates explanation and clinical summary note
- Includes Streamlit UI and CLI test cases

## Project Files

- `simulate_data.py` - generates synthetic dataset
- `train_model.py` - trains RandomForest model and saves artifacts
- `main.py` - core prediction and recommendation engine
- `safety_checker.py` - contraindication checks
- `explainer.py` - explanation and clinical note generation
- `app.py` - Streamlit interface
- `test_cases.py` - quick scenario tests

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Train Model

```bash
python simulate_data.py
python train_model.py
```

Outputs:
- `malaria_typhoid_dataset.csv`
- `prescription_model.pkl`
- `label_encoder.pkl`
- `performance_report.json`

## Run Web App

```bash
streamlit run app.py
```

## Run CLI Scenarios

```bash
python test_cases.py
```

## Notes

- Initial model is trained on synthetic data only.
- Validate on real local clinical data before any operational use.
