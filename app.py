import streamlit as st

from main import run_clinical_decision_support


def initialize_session_state():
    if "auth_status" not in st.session_state:
        st.session_state.auth_status = None
    if "notifications_enabled" not in st.session_state:
        st.session_state.notifications_enabled = False
    if "user_identity" not in st.session_state:
        st.session_state.user_identity = ""
    if "show_guest_notice" not in st.session_state:
        st.session_state.show_guest_notice = False


def render_login_page():
    st.title("Welcome to MalTyph-Rs by Adams")
    st.caption("Sign in to save progress and personalize your AI support experience.")

    with st.form("login_entry_form"):
        st.subheader("Account Access")
        email = st.text_input("Email or Username", placeholder="Enter your email or username")
        password = st.text_input("Password", type="password", placeholder="Enter your password")
        notifications_opt_in = st.checkbox("Turn on notifications")
        col_login, col_guest = st.columns(2)
        with col_login:
            login_clicked = st.form_submit_button("Login")
        with col_guest:
            continue_as_guest = st.form_submit_button("Continue without login")

    if login_clicked:
        if not email.strip() or not password.strip():
            st.error("Please enter both username/email and password to continue.")
        else:
            st.session_state.auth_status = "logged_in"
            st.session_state.user_identity = email.strip()
            st.session_state.notifications_enabled = notifications_opt_in
            st.session_state.show_guest_notice = False
            st.rerun()

    if continue_as_guest:
        st.session_state.auth_status = "guest"
        st.session_state.user_identity = "Guest User"
        st.session_state.notifications_enabled = notifications_opt_in
        st.session_state.show_guest_notice = True
        st.rerun()


def danger_sign_score(danger_signs):
    return len(danger_signs)


def get_species_risk_from_travel(travel_text):
    text = travel_text.lower()
    if any(term in text for term in ["southeast asia", "borneo", "malaysia", "thailand", "indonesia"]):
        return "Mixed species risk (including P. knowlesi) based on travel history."
    if any(term in text for term in ["west africa", "east africa", "sub-saharan", "nigeria", "ghana", "kenya"]):
        return "Higher P. falciparum risk profile is likely."
    if any(term in text for term in ["south asia", "india", "pakistan", "afghanistan", "ethiopia"]):
        return "Possible mixed P. falciparum/P. vivax risk profile."
    if any(term in text for term in ["south america", "brazil", "peru", "colombia"]):
        return "Possible P. vivax and P. falciparum mixed regional risk."
    return "Species exposure uncertain. Confirm species using microscopy/PCR where available."


def compute_diagnostic_certainty(patient_data, model_confidence):
    score = 0
    if patient_data["malaria_test"] == "Positive" or patient_data["widal_test"] == "Positive":
        score += 3
    if patient_data["malaria_test"] == "Not done" and patient_data["widal_test"] == "Not done":
        score -= 2
    if patient_data["fever"] == 1 and patient_data["abdominal_pain"] == 1:
        score += 1
    if patient_data["coinfection_score"] >= 6:
        score -= 1
    if model_confidence >= 0.75:
        score += 2
    elif model_confidence < 0.65:
        score -= 1
    if patient_data["danger_score"] > 0:
        score -= 2
    if score >= 4:
        return "High"
    if score >= 1:
        return "Moderate"
    return "Low"


def recommended_next_test(patient_data, certainty_level):
    if patient_data["danger_score"] > 0:
        return "Urgent hospital-level evaluation with microscopy and immediate clinician review."
    if patient_data["malaria_test"] == "Not done":
        return "Start with malaria RDT, then confirm with microscopy if symptoms persist."
    if patient_data["malaria_test"] == "Negative" and patient_data["fever"] == 1 and certainty_level != "High":
        return "Repeat microscopy and consider PCR/LAMP if available for low-parasite-density infection."
    if patient_data["coinfection_score"] >= 6:
        return "Request both malaria confirmatory test and typhoid testing to evaluate mixed infection."
    if patient_data["pregnancy"] == 1:
        return "Use confirmatory microscopy (and molecular test where available) before treatment changes."
    return "Current test profile is acceptable; monitor and repeat testing if no improvement in 24-48 hours."


def prevention_actions(patient_data):
    actions = [
        "Sleep under a long-lasting insecticidal net (LLIN) every night.",
        "Remove standing water around your home weekly to reduce mosquito breeding.",
        "Use window/door screens and close wall or eave openings where possible.",
        "Seek early malaria testing for any new fever episode.",
    ]
    if patient_data["known_outbreak"] == 1:
        actions.append("Your area has outbreak risk; prioritize indoor residual spraying where available.")
    if patient_data["age"] <= 5:
        actions.append("For children under 5, discuss local malaria vaccine program eligibility with a clinic.")
    return actions


def malaria_typhoid_likelihoods(patient_data):
    malaria_score = 0
    typhoid_score = 0

    if patient_data["fever"] == 1:
        malaria_score += 2
        typhoid_score += 2
    if patient_data["headache"] == 1:
        malaria_score += 1
        typhoid_score += 1
    if patient_data["fatigue"] == 1:
        malaria_score += 1
        typhoid_score += 1
    if patient_data["urine_color"] == "Deep yellow":
        malaria_score += 1
    if patient_data["daily_water"] < 3:
        malaria_score += 1
    if patient_data["abdominal_pain"] == 1:
        typhoid_score += 2
    if patient_data["fever_days"] >= 3:
        typhoid_score += 2
    if patient_data["nausea"] == 1:
        typhoid_score += 1

    if patient_data["malaria_test"] == "Positive":
        malaria_score += 4
    elif patient_data["malaria_test"] == "Negative":
        malaria_score -= 2

    if patient_data["widal_test"] == "Positive":
        typhoid_score += 2
    elif patient_data["widal_test"] == "Negative":
        typhoid_score -= 1

    typhoid_score += patient_data["sanitation_risk_score"]
    return max(malaria_score, 0), max(typhoid_score, 0)


def typhoid_test_reliability_note(patient_data):
    if patient_data["widal_test"] == "Positive" and patient_data["blood_culture_done"] == 0:
        return "Widal-only positivity has limited reliability. Confirm with blood culture where possible."
    if patient_data["widal_test"] == "Not done" and patient_data["blood_culture_done"] == 0:
        return "Typhoid confirmation is weak without blood culture. Use culture-guided diagnosis when feasible."
    if patient_data["recent_antibiotic_use"] == 1:
        return "Recent antibiotic use may reduce culture sensitivity and produce false-negative results."
    return "Current typhoid test profile is acceptable; correlate with clinical findings."


def resistance_risk_level(patient_data):
    score = (
        int(patient_data["recent_antibiotic_use"])
        + int(patient_data["prior_treatment_failure"])
        + (1 if int(patient_data["blood_culture_done"]) == 0 else 0)
    )
    if score >= 2:
        return "High"
    if score == 1:
        return "Moderate"
    return "Low"


def suggest_alternative_illness(patient_data):
    if patient_data["abdominal_pain"] == 1 and patient_data["nausea"] == 1 and patient_data["fever_days"] < 3:
        return "Acute gastroenteritis"
    if patient_data["fever"] == 1 and patient_data["headache"] == 1 and patient_data["fatigue"] == 1:
        return "Viral febrile illness"
    if patient_data["urine_color"] == "Deep yellow" and patient_data["daily_water"] < 3:
        return "Dehydration-related febrile illness"
    return "Non-specific systemic infection"


def typhoid_prevention_actions(patient_data):
    actions = [
        "Use safe treated drinking water and avoid unsafe ice/water sources.",
        "Wash hands before meals and after toilet use (fingers-faeces control).",
        "Maintain food hygiene and protect food from flies and fomites.",
        "Improve sanitation and reduce crowding exposure where possible.",
    ]
    if patient_data["tcv_status"] in {"Not sure", "Not vaccinated"} and patient_data["age"] <= 15:
        actions.append("Discuss Typhoid Conjugate Vaccine (TCV) eligibility with a local clinic.")
    return actions


def severity_score(urine_color, daily_water, fever_days, energy_level):
    score = 0
    if urine_color == "Deep yellow":
        score += 2
    elif urine_color == "Mild yellow":
        score += 1

    if daily_water < 3:
        score += 2
    elif daily_water <= 5:
        score += 1

    if fever_days >= 5:
        score += 2
    elif fever_days >= 3:
        score += 1

    if energy_level == "Very weak":
        score += 2
    elif energy_level == "Somewhat weak":
        score += 1

    return score


def get_age_band(age):
    if age <= 5:
        return "under_5"
    if age <= 12:
        return "6_12"
    if age <= 19:
        return "13_19"
    if age <= 25:
        return "20_25"
    return "above_25"


def co_infection_suspicion_score(patient_data):
    score = 0
    age_band = get_age_band(patient_data["age"])

    if patient_data["fever"] == 1:
        score += 2
    if patient_data["abdominal_pain"] == 1:
        score += 2
    if patient_data["fever_days"] >= 4:
        score += 1
    if patient_data["nausea"] == 1:
        score += 1

    if patient_data["malaria_test"] == "Positive":
        score += 2
    if patient_data["widal_test"] == "Positive":
        score += 2

    if patient_data["known_outbreak"] == 1:
        score += 1
    if age_band in {"under_5", "6_12"}:
        score += 1

    return score


def generate_patient_guidance(patient_data, diagnosis, confidence):
    has_drug_allergy = "Drug allergy" in patient_data["abnormalities"]
    severe = patient_data["wellness_score"] >= 6
    low_confidence = confidence < 0.65
    co_infection_high = patient_data["coinfection_score"] >= 6
    warning_text = (
        "This guidance may not fit your case because severe symptoms are present. "
        "Please seek same-day medical evaluation."
        if severe
        else "If symptoms worsen at any time, stop self-medication and visit a qualified hospital."
    )

    if low_confidence:
        medicine_line = (
            "The pattern is uncertain. Please do confirmatory testing before starting treatment "
            "(Malaria RDT/Blood smear and Typhoid test as advised by a clinician)."
        )
        support_line = "Use hydration, rest, and fever monitoring while awaiting medical confirmation."
        review_days = 1
    elif diagnosis == "Malaria":
        medicine_line = (
            "Discuss Artemether-Lumefantrine (ACT) with a licensed clinician/pharmacist."
        )
        support_line = "Hydrate frequently, rest, and eat light foods (pap, rice, soups, fruits)."
        review_days = 2
    elif diagnosis == "Typhoid":
        medicine_line = (
            "Discuss an appropriate antibiotic option (such as azithromycin or ceftriaxone) with a clinician."
        )
        support_line = "Use safe clean water, soft foods, oral rehydration, and strict hand hygiene."
        review_days = 2
    elif diagnosis == "Co-infection":
        medicine_line = (
            "This may require combined antimalarial and antibiotic treatment under direct doctor supervision."
        )
        support_line = "Prioritize hydration and urgent physical assessment."
        review_days = 1
    else:
        medicine_line = "No clear pattern detected; targeted testing is needed before medication."
        support_line = "Focus on fluids, rest, and symptom tracking."
        review_days = 2

    if has_drug_allergy:
        medicine_line += " You reported a drug allergy, so do not start any medicine without doctor approval."

    if patient_data["pregnancy"] == 1:
        medicine_line += " Because pregnancy is reported, use only pregnancy-safe treatment prescribed by a clinician."

    if co_infection_high and diagnosis != "Co-infection":
        medicine_line += (
            " Your symptom profile suggests possible co-infection risk; ask for both malaria and typhoid confirmatory tests."
        )

    genotype_group_note = (
        f"Recorded blood profile: Blood group {patient_data['blood_group']}, Genotype {patient_data['genotype']}."
    )

    follow_up = (
        f"If there is no clear improvement after {review_days} day(s), please visit a doctor for full treatment."
    )
    return medicine_line, support_line, warning_text, genotype_group_note, follow_up


st.set_page_config(page_title="MalTyph-Rs by Adams", page_icon="🩺", layout="wide")
st.markdown(
    """
    <style>
    html, body, [class*="css"] {
        font-size: 18px;
    }
    .stMarkdown p, .stCaption, .stAlert, .stTextInput label, .stSelectbox label,
    .stNumberInput label, .stMultiSelect label, .stCheckbox label, .stRadio label,
    .stSlider label {
        font-size: 1.02rem !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
initialize_session_state()

if st.session_state.auth_status is None:
    render_login_page()
    st.stop()

if st.session_state.show_guest_notice:
    st.toast("Guest mode is active. Your data will not be saved.", icon="⚠️")
    st.session_state.show_guest_notice = False

st.title("MalTyph-Rs by Adams")
st.caption("AI-Assisted Prescription Recommendation System for Malaria and Typhoid Management")
st.caption(f"Current access mode: {st.session_state.auth_status.replace('_', ' ').title()}")
st.caption(f"Signed in as: {st.session_state.user_identity}")

if st.button("Logout / Switch account", type="secondary"):
    st.session_state.auth_status = None
    st.session_state.notifications_enabled = False
    st.session_state.user_identity = ""
    st.session_state.show_guest_notice = False
    st.rerun()

if st.session_state.auth_status == "guest":
    st.warning("You are using guest mode. Your data and assessment history will not be saved.")
if st.session_state.notifications_enabled:
    st.info("Notifications are enabled for your session.")

st.info(
    "Hello. We are here to help you feel better quickly. "
    "Please answer honestly so the recommendations can be safer for you."
)

with st.form("patient_form"):
    st.subheader("Patients Requirements")
    st.caption(
        "These are required for a basic safe recommendation: Fever, Abdominal pain, Pregnancy status, and Age."
    )
    st.subheader("1) Basic Patient Information")
    col1, col2 = st.columns(2)

    with col1:
        patient_name = st.text_input("Patient Name", placeholder="Enter patient's name")
        age = st.number_input("Age", min_value=1, max_value=120, value=28, step=1)
        weight = st.number_input("Weight (kg)", min_value=2.0, max_value=250.0, value=65.0, step=0.5)
        gender = st.selectbox("Gender", options=["Male", "Female"])
        blood_group = st.selectbox("Blood Group", options=["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"])
        genotype = st.selectbox("Genotype", options=["AA", "AS", "SS", "AC", "SC", "Unknown"])

    with col2:
        pregnancy = st.selectbox("Pregnant?", options=[0, 1], format_func=lambda v: "Yes" if v == 1 else "No")
        renal_impairment = st.selectbox(
            "Known kidney issue?",
            options=[0, 1],
            format_func=lambda v: "Yes" if v == 1 else "No",
        )
        known_outbreak = st.selectbox(
            "Any known malaria/typhoid outbreak around your area?",
            options=[0, 1],
            format_func=lambda v: "Yes" if v == 1 else "No",
        )
        abnormalities = st.multiselect(
            "Do you have any of these conditions/allergies?",
            options=[
                "Drug allergy",
                "Food allergy",
                "Asthma",
                "Ulcer",
                "Diabetes",
                "High blood pressure",
                "No known abnormalities",
            ],
            default=["No known abnormalities"],
        )
        allergy_details = st.text_input("Allergy information (optional details)", placeholder="e.g., Penicillin, Sulfa drugs")

    st.subheader("2) How Are You Feeling?")
    c1, c2, c3 = st.columns(3)
    with c1:
        fever = st.selectbox("Do you have fever?", options=[0, 1], format_func=lambda v: "Yes" if v == 1 else "No")
        fever_days = st.slider("How many days has fever lasted?", 0, 10, 2)
        headache = st.selectbox("Headache?", options=[0, 1], format_func=lambda v: "Yes" if v == 1 else "No")
    with c2:
        fatigue = st.selectbox("Body weakness/tiredness?", options=[0, 1], format_func=lambda v: "Yes" if v == 1 else "No")
        nausea = st.selectbox("Nausea/vomiting feeling?", options=[0, 1], format_func=lambda v: "Yes" if v == 1 else "No")
        abdominal_pain = st.selectbox(
            "Stomach pain?",
            options=[0, 1],
            format_func=lambda v: "Yes" if v == 1 else "No",
        )
    with c3:
        urine_color = st.selectbox("Urine color recently", options=["Not yellow", "Mild yellow", "Deep yellow"])
        daily_water = st.slider("How many cups of water do you drink daily?", 1, 12, 5)
        energy_level = st.selectbox("Current energy level", options=["Normal", "Somewhat weak", "Very weak"])

    st.subheader("3) Danger Signs (Urgent Care Screening)")
    danger_signs = st.multiselect(
        "Select any that apply now:",
        options=[
            "Confusion or reduced consciousness",
            "Repeated vomiting / cannot keep fluids down",
            "Convulsion or seizure",
            "Breathing difficulty",
            "Jaundice with fever",
            "Dark urine",
            "Bleeding signs",
            "None of the above",
        ],
        default=["None of the above"],
    )

    st.subheader("4) Exposure and Prior Treatment Details")
    likely_region = st.selectbox(
        "Where are you currently located or recently exposed?",
        options=[
            "West Africa",
            "East Africa",
            "South Asia",
            "Southeast Asia",
            "South America",
            "Other / Unknown",
        ],
    )
    caregiver_mode = st.checkbox("I am filling this form as a caregiver for a child")
    recent_antimalarial_use = st.selectbox(
        "Used antimalarial medicine in the last 30 days?",
        options=[0, 1],
        format_func=lambda v: "Yes" if v == 1 else "No",
    )
    prior_treatment_failure = st.selectbox(
        "Did symptoms return or fail after recent malaria treatment?",
        options=[0, 1],
        format_func=lambda v: "Yes" if v == 1 else "No",
    )
    recent_antibiotic_use = st.selectbox(
        "Used antibiotics in the last 30 days?",
        options=[0, 1],
        format_func=lambda v: "Yes" if v == 1 else "No",
    )
    vaccine_context = st.selectbox(
        "Child malaria vaccine context (informational)",
        options=["Not sure", "Eligible/received", "Not eligible", "Prefer not to say"],
    )
    safe_drinking_water = st.selectbox(
        "Do you have consistent access to safe drinking water?",
        options=[1, 0],
        format_func=lambda v: "Yes" if v == 1 else "No",
    )
    crowded_living = st.selectbox(
        "Do you live in a crowded setting with poor sanitation?",
        options=[0, 1],
        format_func=lambda v: "Yes" if v == 1 else "No",
    )
    frequent_street_food = st.selectbox(
        "Frequent high-risk food/water exposure (street water/ice/raw foods)?",
        options=[0, 1],
        format_func=lambda v: "Yes" if v == 1 else "No",
    )
    blood_culture_done = st.selectbox(
        "Blood culture done for typhoid confirmation?",
        options=[0, 1],
        format_func=lambda v: "Yes" if v == 1 else "No",
    )
    tcv_status = st.selectbox(
        "Typhoid conjugate vaccine (TCV) status",
        options=["Not sure", "Vaccinated", "Not vaccinated"],
    )
    typhoid_complication_signs = st.multiselect(
        "Typhoid complication red flags",
        options=[
            "Persistent abdominal distension",
            "Possible gastrointestinal bleeding",
            "Persistent vomiting",
            "Severe weakness with fainting/shock",
            "None of the above",
        ],
        default=["None of the above"],
    )

    st.subheader("5) Laboratory & Advanced Details (Optional - Improves Accuracy)")
    has_lab_results = st.checkbox("I have lab/test results to add")
    if has_lab_results:
        l1, l2 = st.columns(2)
        with l1:
            bilirubin_input = st.number_input("Bilirubin level (mg/dL)", min_value=0.0, max_value=30.0, value=1.0, step=0.1)
            ast_input = st.number_input("AST level (U/L)", min_value=0, max_value=2000, value=40, step=1)
            alt_input = st.number_input("ALT level (U/L)", min_value=0, max_value=2000, value=35, step=1)
            creatinine_input = st.number_input("Creatinine (mg/dL)", min_value=0.0, max_value=20.0, value=1.0, step=0.1)
            egfr_input = st.number_input("eGFR (mL/min/1.73m2)", min_value=0, max_value=200, value=90, step=1)
        with l2:
            malaria_test = st.selectbox("Malaria RDT/Blood smear", options=["Not done", "Positive", "Negative"])
            widal_test = st.selectbox("Widal test result", options=["Not done", "Positive", "Negative"])
            current_meds = st.text_area("Current medications list", placeholder="List any drugs currently being taken")
            travel_history = st.text_area(
                "Travel / epidemiology history",
                placeholder="Any recent travel to high malaria/typhoid risk areas, outbreak zones, or unsafe water exposure",
            )
    else:
        bilirubin_input = None
        ast_input = None
        alt_input = None
        creatinine_input = None
        egfr_input = None
        malaria_test = "Not done"
        widal_test = "Not done"
        current_meds = ""
        travel_history = ""

    submitted = st.form_submit_button("Run My Assessment")

if submitted:
    display_name = patient_name.strip() if patient_name else "there"
    cleaned_abnormalities = [a for a in abnormalities if a != "No known abnormalities"]
    if not cleaned_abnormalities:
        cleaned_abnormalities = ["No known abnormalities"]
    cleaned_danger_signs = [d for d in danger_signs if d != "None of the above"]
    cleaned_typhoid_complication_signs = [s for s in typhoid_complication_signs if s != "None of the above"]

    wellness = severity_score(urine_color, daily_water, fever_days, energy_level)
    danger_score = danger_sign_score(cleaned_danger_signs)
    sanitation_risk_score = int(crowded_living) + int(frequent_street_food) + (0 if int(safe_drinking_water) == 1 else 1)

    # Model-required fields fallback to defaults if optional labs are not supplied.
    patient_data = {
        "age": int(age),
        "weight": float(weight),
        "gender": gender,
        "fever": int(fever),
        "headache": int(headache),
        "fatigue": int(fatigue),
        "nausea": int(nausea),
        "abdominal_pain": int(abdominal_pain),
        "platelet_count": 150,
        "white_blood_cell": 8000,
        "bilirubin": float(bilirubin_input) if bilirubin_input is not None else 1.0,
        "ast_level": int(ast_input) if ast_input is not None else 40,
        "pregnancy": int(pregnancy),
        "renal_impairment": int(renal_impairment),
        "known_outbreak": int(known_outbreak),
        "blood_group": blood_group,
        "genotype": genotype,
        "abnormalities": cleaned_abnormalities,
        "allergy_details": allergy_details.strip() if allergy_details else "",
        "urine_color": urine_color,
        "daily_water": daily_water,
        "fever_days": fever_days,
        "energy_level": energy_level,
        "wellness_score": wellness,
        "alt_level": int(alt_input) if alt_input is not None else None,
        "malaria_test": malaria_test,
        "widal_test": widal_test,
        "current_medications": current_meds.strip(),
        "creatinine": float(creatinine_input) if creatinine_input is not None else None,
        "egfr": int(egfr_input) if egfr_input is not None else None,
        "travel_history": travel_history.strip(),
        "danger_signs": cleaned_danger_signs,
        "danger_score": danger_score,
        "likely_region": likely_region,
        "caregiver_mode": int(caregiver_mode),
        "recent_antimalarial_use": int(recent_antimalarial_use),
        "prior_treatment_failure": int(prior_treatment_failure),
        "recent_antibiotic_use": int(recent_antibiotic_use),
        "vaccine_context": vaccine_context,
        "safe_drinking_water": int(safe_drinking_water),
        "crowded_living": int(crowded_living),
        "frequent_street_food": int(frequent_street_food),
        "blood_culture_done": int(blood_culture_done),
        "tcv_status": tcv_status,
        "typhoid_complication_signs": cleaned_typhoid_complication_signs,
        "sanitation_risk_score": sanitation_risk_score,
    }
    patient_data["age_band"] = get_age_band(patient_data["age"])
    patient_data["coinfection_score"] = co_infection_suspicion_score(patient_data)
    patient_data["species_risk_note"] = get_species_risk_from_travel(
        f"{patient_data['likely_region']} {patient_data['travel_history']}"
    )

    with st.spinner("Checking your responses and preparing recommendations..."):
        output = run_clinical_decision_support(patient_data)

    certainty_level = compute_diagnostic_certainty(patient_data, output["confidence"])
    next_test = recommended_next_test(patient_data, certainty_level)
    malaria_likelihood, typhoid_likelihood = malaria_typhoid_likelihoods(patient_data)
    resistance_risk = resistance_risk_level(patient_data)
    typhoid_reliability = typhoid_test_reliability_note(patient_data)
    low_confidence_alt_illness = suggest_alternative_illness(patient_data)
    severe_triage = (
        patient_data["danger_score"] > 0
        or len(patient_data["typhoid_complication_signs"]) > 0
        or wellness >= 6
        or (patient_data["pregnancy"] == 1 and fever_days >= 2 and fever == 1)
        or patient_data["age"] <= 5
    )
    treatment_safety_note = (
        "Use ACT-based treatment only for uncomplicated malaria under clinician guidance. "
        "Avoid artemisinin monotherapy."
    )

    st.success(f"Assessment completed for {display_name}.")
    st.info(f"Hi {display_name}, here is your personalized result and care guidance.")
    st.subheader("Assessment Cards")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Likely Pattern", output["diagnosis"])
    with c2:
        st.metric("How Sure Is This?", certainty_level)
    with c3:
        st.metric("What To Do Now", "Test First" if certainty_level == "Low" else "Guided Care")
    with c4:
        st.metric("Urgent Care Trigger", "Yes" if severe_triage else "No")
    st.metric("Co-infection suspicion score", f"{patient_data['coinfection_score']}/12")
    d1, d2 = st.columns(2)
    with d1:
        st.metric("Malaria likelihood score", malaria_likelihood)
    with d2:
        st.metric("Typhoid likelihood score", typhoid_likelihood)

    medicine_line, support_line, warning_text, profile_note, follow_up = generate_patient_guidance(
        patient_data,
        output["diagnosis"],
        output["confidence"],
    )

    st.subheader("Personalized Next Steps")
    st.write(f"- **Possible medicine direction:** {medicine_line}")
    st.write(f"- **Food/rest/hydration plan:** {support_line}")
    st.write(f"- **Medical profile note:** {profile_note}")
    st.write(f"- **Risk age band:** {patient_data['age_band'].replace('_', '-')} (used for risk stratification)")
    st.write(f"- **Follow-up timeline:** {follow_up}")
    st.write(f"- **Species risk context:** {patient_data['species_risk_note']}")
    st.write(f"- **Best next test for your situation:** {next_test}")
    st.write(f"- **Treatment safety policy:** {treatment_safety_note}")
    st.write(f"- **Typhoid test reliability check:** {typhoid_reliability}")
    st.write(f"- **Antibiotic resistance risk level:** {resistance_risk}")
    if has_lab_results:
        st.write("- **Advanced data status:** Optional lab and epidemiology details were included in this assessment.")
    else:
        st.write("- **Advanced data status:** No lab results supplied. Recommendation is based on symptoms and safety profile.")
    if certainty_level == "Low":
        st.error(
            "Diagnostic certainty is low. Do confirmatory testing before starting treatment whenever possible."
        )
    if patient_data["coinfection_score"] >= 6:
        st.warning("Mixed infection is suspected. Request both malaria and typhoid confirmatory tests.")

    st.subheader("Safety Check")
    if output["safety_report"]["is_safe"]:
        st.success("No direct contraindications detected from the selected recommendation.")
    else:
        st.warning("Potential safety risks detected. Review all safety messages below.")

    if output["safety_report"]["contraindications"]:
        st.write("**Contraindication alerts:**")
        for warning in output["safety_report"]["contraindications"]:
            st.write(f"- {warning}")
    if output["safety_report"]["drug_interactions"]:
        st.write("**Drug-drug interaction alerts:**")
        for warning in output["safety_report"]["drug_interactions"]:
            st.write(f"- {warning}")
    st.write("**Dosage and administration guidance:**")
    for guidance in output["safety_report"]["dosage_guidance"]:
        st.write(f"- {guidance}")

    if patient_data["danger_score"] > 0:
        st.error("Danger signs detected. Seek urgent hospital care immediately.")
        for sign in patient_data["danger_signs"]:
            st.write(f"- {sign}")
    if len(patient_data["typhoid_complication_signs"]) > 0:
        st.error("Typhoid complication red flags detected. Seek immediate medical treatment.")
        for sign in patient_data["typhoid_complication_signs"]:
            st.write(f"- {sign}")
    if severe_triage:
        st.error(
            "High-risk triage is active (danger sign, severe score, pregnancy fever risk, or child under 5). "
            "Please seek urgent in-person medical treatment immediately."
        )
    else:
        st.warning(warning_text)

    if output["confidence"] < 0.65:
        st.error(
            "Model confidence is low for this pattern. Please do not rely on this result alone. "
            "Get in-person assessment and confirmatory tests immediately."
        )
    if output["confidence"] < 0.60:
        st.error(
            f'Illness is not malaria nor typhoid but likely ({low_confidence_alt_illness}).'
        )
        if severe_triage:
            st.error("Condition appears severe. Recommend medical treatment immediately.")
    elif patient_data["coinfection_score"] >= 6 and output["diagnosis"] != "Co-infection":
        st.warning(
            "Your responses indicate meaningful co-infection risk. Request both malaria and typhoid testing before treatment."
        )
    if patient_data["recent_antimalarial_use"] == 1 or patient_data["prior_treatment_failure"] == 1:
        st.warning(
            "Recent antimalarial exposure or treatment failure was reported. "
            "Do not self-repeat a failed regimen; request clinician review and confirmatory testing."
        )
    if patient_data["pregnancy"] == 1:
        st.warning("Pregnancy pathway active: use clinician-supervised, pregnancy-safe treatment only.")
    if patient_data["age"] <= 5:
        st.warning("Under-5 pathway active: use faster follow-up and lower threshold for urgent evaluation.")
    if patient_data["caregiver_mode"] == 1 and patient_data["age"] <= 5:
        st.info("Caregiver mode active: monitor hydration, feeding, temperature, and activity every 4-6 hours.")
    if patient_data["vaccine_context"] in {"Not sure", "Eligible/received"} and patient_data["age"] <= 5:
        st.info(
            "Vaccine note: discuss malaria vaccine eligibility/schedule with your local clinic for child prevention."
        )

    st.subheader("Prevention Plan")
    for step in prevention_actions(patient_data):
        st.write(f"- {step}")
    st.subheader("Typhoid Prevention and TCV")
    for step in typhoid_prevention_actions(patient_data):
        st.write(f"- {step}")

    st.subheader("Uncertainty Explanation")
    st.write(
        f"- **Current certainty level:** {certainty_level}. "
        f"Model confidence is {output['confidence']:.1%} with "
        f"{'available lab support' if has_lab_results else 'limited lab support'}."
    )
    st.write(f"- **Uncertainty status:** {output['uncertainty_advisory']['level']}")
    st.write(f"- **Advisory message:** {output['uncertainty_advisory']['message']}")
    st.write("- **What data is missing/conflicting:** Incomplete testing and symptom overlap can blur pattern clarity.")
    st.write(f"- **Fastest way to reduce uncertainty:** {next_test}")

    if st.button("I got worse"):
        st.error("Symptoms worsening reported. Go to the nearest emergency-capable hospital now.")

    st.subheader("Model Explanation")
    st.write(output["explanation"]["summary"])
    if output["explanation"]["key_factors"]:
        st.write(
            f"Top contributing factors: {', '.join(output['explanation']['key_factors'])}"
        )
    if output["explanation"]["rationale"]:
        st.write("Diagnosis rationale:")
        for item in output["explanation"]["rationale"]:
            st.write(f"- {item}")
    st.write("Class probability breakdown:")
    for label, score in output["probabilities"].items():
        st.write(f"- {label}: {score:.1%}")

    st.subheader("Guideline Alignment")
    st.write("Recommendations are aligned to recognized malaria/typhoid clinical guidance principles.")
    for reference in output["guideline_reference"]:
        st.write(f"- {reference}")
    with st.expander("Clinical Note"):
        st.text(output["clinical_note"])

    download_payload = (
        f"Patient: {display_name}\n"
        f"Likely pattern: {output['diagnosis']}\n"
        f"Certainty level: {certainty_level}\n"
        f"Urgent triage: {'Yes' if severe_triage else 'No'}\n"
        f"Next test: {next_test}\n"
        f"Follow-up: {follow_up}\n"
    )
    st.download_button(
        "Download Summary for Clinic Visit",
        data=download_payload,
        file_name="maltyph_assessment_summary.txt",
        mime="text/plain",
    )

st.divider()
st.caption(
    "Disclaimer: This assistant gives supportive health guidance only. "
    "It cannot replace examination, testing, or treatment by a licensed doctor."
)
st.caption("project by @adamsolasubomi")