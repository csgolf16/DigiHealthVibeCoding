import streamlit as st
import sqlite3

# ==========================================
# 1. Core Scoring Engine
# ==========================================
class ADADiabetesRiskScorer:
    """A scoring system based on the ADA Type 2 Diabetes Risk Test."""
    
    def __init__(self):
        self.HIGH_RISK_THRESHOLD = 5

    def calculate_bmi(self, weight_kg, height_m):
        if height_m <= 0:
            return 0
        return weight_kg / (height_m ** 2)

    def calculate_risk(self, age, gender, family_history, hypertension, 
                       physically_active, weight_kg, height_m, history_gestational=False):
        score = 0
        
        if age >= 60: score += 3
        elif 50 <= age <= 59: score += 2
        elif 40 <= age <= 49: score += 1
            
        if gender.lower() == 'male': score += 1
        if gender.lower() == 'female' and history_gestational: score += 1
        if family_history: score += 1
        if hypertension: score += 1
        if not physically_active: score += 1
            
        bmi = self.calculate_bmi(weight_kg, height_m)
        if bmi >= 40: score += 3
        elif 30 <= bmi < 40: score += 2
        elif 25 <= bmi < 30: score += 1
            
        return {
            "total_score": score,
            "risk_level": "High Risk" if score >= self.HIGH_RISK_THRESHOLD else "Low Risk",
            "bmi": round(bmi, 1)
        }

# ==========================================
# 2. Database Manager
# ==========================================
class PatientDatabase:
    """Handles all SQLite3 database operations for patient records."""
    
    def __init__(self, db_name="patients.db"):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row 
        self.cursor = self.conn.cursor()
        self._create_table()

    def _create_table(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                age INTEGER,
                gender TEXT,
                family_history BOOLEAN,
                hypertension BOOLEAN,
                physically_active BOOLEAN,
                weight_kg REAL,
                height_m REAL,
                history_gestational BOOLEAN,
                last_score INTEGER,
                last_risk_level TEXT
            )
        """)
        self.conn.commit()

    def add_patient(self, name, age, gender, family_history, hypertension, 
                    physically_active, weight_kg, height_m, history_gestational):
        self.cursor.execute("""
            INSERT INTO patients 
            (name, age, gender, family_history, hypertension, physically_active, weight_kg, height_m, history_gestational)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (name, age, gender, family_history, hypertension, physically_active, weight_kg, height_m, history_gestational))
        self.conn.commit()
        return self.cursor.lastrowid

    def get_all_patients(self):
        """Used to populate the Streamlit dropdown menu."""
        self.cursor.execute("SELECT id, name FROM patients ORDER BY name")
        return self.cursor.fetchall()

    def get_patient(self, patient_id):
        self.cursor.execute("SELECT * FROM patients WHERE id = ?", (patient_id,))
        return self.cursor.fetchone()

    def update_patient(self, patient_id, age, weight_kg, hypertension, physically_active):
        """Updates measurements that commonly change over time."""
        self.cursor.execute("""
            UPDATE patients 
            SET age = ?, weight_kg = ?, hypertension = ?, physically_active = ?
            WHERE id = ?
        """, (age, weight_kg, hypertension, physically_active, patient_id))
        self.conn.commit()

    def save_assessment_results(self, patient_id, score, risk_level):
        self.cursor.execute("""
            UPDATE patients SET last_score = ?, last_risk_level = ? WHERE id = ?
        """, (score, risk_level, patient_id))
        self.conn.commit()

# ==========================================
# 3. Streamlit Application
# ==========================================

# Initialize components
@st.cache_resource
def get_db():
    return PatientDatabase()

db = get_db()
scorer = ADADiabetesRiskScorer()

st.set_page_config(page_title="Diabetes Risk Tracker", page_icon="🩺")
st.title("🩺 Diabetes Risk Tracker")

# Navigation Sidebar
menu = ["Register New Patient", "Update & Assess Patient"]
choice = st.sidebar.selectbox("Navigation", menu)

if choice == "Register New Patient":
    st.header("Register New Patient")
    
    with st.form("registration_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            name = st.text_input("Full Name")
            age = st.number_input("Age", min_value=0, max_value=120, value=30)
            gender = st.selectbox("Gender", ["Male", "Female"])
            height_m = st.number_input("Height (meters)", min_value=0.5, max_value=3.0, value=1.75, step=0.01)
            weight_kg = st.number_input("Weight (kg)", min_value=10.0, max_value=300.0, value=70.0, step=0.1)
            
        with col2:
            st.write("Health History")
            family_history = st.checkbox("Immediate family history of diabetes?")
            hypertension = st.checkbox("Diagnosed with high blood pressure?")
            physically_active = st.checkbox("Regularly physically active?", value=True)
            history_gestational = st.checkbox("History of gestational diabetes? (Females only)")
            
        submit_btn = st.form_submit_button("Register & Assess")
        
        if submit_btn:
            if not name:
                st.error("Please enter a name.")
            else:
                # Save to database
                new_id = db.add_patient(
                    name, age, gender.lower(), family_history, hypertension, 
                    physically_active, weight_kg, height_m, history_gestational
                )
                
                # Calculate initial score
                result = scorer.calculate_risk(
                    age, gender, family_history, hypertension, 
                    physically_active, weight_kg, height_m, history_gestational
                )
                
                # Save results back to DB
                db.save_assessment_results(new_id, result["total_score"], result["risk_level"])
                
                st.success(f"Patient {name} registered successfully!")
                
                # Display Results
                st.subheader("Initial Assessment Results")
                st.metric("Computed BMI", result["bmi"])
                st.metric("Total Score", result["total_score"])
                st.metric("Risk Level", result["risk_level"])


elif choice == "Update & Assess Patient":
    st.header("Update Patient Vitals")
    
    patients = db.get_all_patients()
    
    if not patients:
        st.info("No patients found in the database. Please register a patient first.")
    else:
        # Create a dictionary mapping names to IDs for the dropdown
        patient_dict = {f"{p['name']} (ID: {p['id']})": p['id'] for p in patients}
        selected_patient_str = st.selectbox("Select Patient", list(patient_dict.keys()))
        selected_id = patient_dict[selected_patient_str]
        
        # Load patient's current data
        patient_data = db.get_patient(selected_id)
        
        with st.form("update_form"):
            st.write(f"**Updating records for:** {patient_data['name']}")
            
            # Fields that commonly change
            new_age = st.number_input("Age", value=patient_data["age"])
            new_weight = st.number_input("Weight (kg)", value=float(patient_data["weight_kg"]))
            new_hypertension = st.checkbox("Diagnosed with high blood pressure?", value=bool(patient_data["hypertension"]))
            new_active = st.checkbox("Regularly physically active?", value=bool(patient_data["physically_active"]))
            
            update_btn = st.form_submit_button("Update & Recalculate Risk")
            
            if update_btn:
                # Update DB
                db.update_patient(selected_id, new_age, new_weight, new_hypertension, new_active)
                
                # Fetch fresh data to ensure we pass exactly what's in the DB to the scorer
                updated_data = db.get_patient(selected_id)
                
                # Calculate new score
                result = scorer.calculate_risk(
                    age=updated_data["age"],
                    gender=updated_data["gender"],
                    family_history=bool(updated_data["family_history"]),
                    hypertension=bool(updated_data["hypertension"]),
                    physically_active=bool(updated_data["physically_active"]),
                    weight_kg=updated_data["weight_kg"],
                    height_m=updated_data["height_m"],
                    history_gestational=bool(updated_data["history_gestational"])
                )
                
                # Save new score to DB
                db.save_assessment_results(selected_id, result["total_score"], result["risk_level"])
                
                st.success("Records updated successfully!")
                
                # Display New Results side-by-side with previous results if they exist
                st.subheader("Latest Assessment Results")
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("Computed BMI", result["bmi"])
                with col2:
                    st.metric("New Total Score", result["total_score"], 
                              delta=result["total_score"] - (patient_data["last_score"] or 0), 
                              delta_color="inverse")
                with col3:
                    st.metric("Risk Level", result["risk_level"])
