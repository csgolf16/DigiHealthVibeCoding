"""
Diabetes Risk Scoring System
Architecture: 4-Tier (Model, Service, View, Controller)
"""

import statistics
import time
import sys
import io
import unittest
from unittest.mock import patch


# ==========================================
# 1. DATA ACCESS LAYER (The Model)
# ==========================================
class PatientModel:
    """Manages raw patient data, retrieval, and initial data cleanup."""
    
    def __init__(self):
        # 4 sample patients with baseline metrics
        # Patient 2 has a BMI of 0, which needs to be corrected automatically.
        self._patients = {
            "101": {"Glucose": 95.0,  "BMI": 22.5, "Age": 35.0, "BloodPressure": 115.0},
            "102": {"Glucose": 110.0, "BMI": 0.0,  "Age": 50.0, "BloodPressure": 130.0},
            "103": {"Glucose": 145.0, "BMI": 32.1, "Age": 65.0, "BloodPressure": 145.0},
            "104": {"Glucose": 105.0, "BMI": 27.5, "Age": 45.0, "BloodPressure": 125.0},
        }
        self._clean_data()

    def _clean_data(self):
        """Finds any patient with BMI == 0 and replaces it with the median BMI of others."""
        valid_bmis = [p["BMI"] for p in self._patients.values() if p["BMI"] > 0]
        
        # Calculate median (default to 25.0 if no valid BMIs exist)
        median_bmi = statistics.median(valid_bmis) if valid_bmis else 25.0
        
        for pid, data in self._patients.items():
            if data["BMI"] == 0:
                self._patients[pid]["BMI"] = median_bmi

    def get_all_patient_ids(self):
        """Returns a list of all valid patient IDs."""
        return list(self._patients.keys())

    def get_patient(self, patient_id):
        """Retrieves a specific patient's profile."""
        return self._patients.get(str(patient_id))

    def update_patient(self, patient_id, new_data):
        """Updates a patient's metrics."""
        if patient_id in self._patients:
            self._patients[patient_id].update(new_data)
            return True
        return False


# ==========================================
# 2. BUSINESS LOGIC LAYER (The Service)
# ==========================================
class RiskScoringService:
    """Handles pure clinical decision rules and scoring."""
    
    @staticmethod
    def _score_glucose(val):
        if val < 100: return 0
        if val <= 125: return 1
        return 2

    @staticmethod
    def _score_bmi(val):
        if val < 25.0: return 0
        if val <= 29.9: return 1
        return 2

    @staticmethod
    def _score_age(val):
        if val < 40: return 0
        if val <= 59: return 1
        return 2

    @staticmethod
    def _score_bp(val):
        if val < 120: return 0
        if val <= 139: return 1
        return 2

    def calculate_risk(self, metrics):
        """
        Calculates the total risk score and categorizes it.
        Low Risk (0-2), Moderate Risk (3-5), High Risk (6+)
        """
        score = (
            self._score_glucose(metrics.get("Glucose", 0)) +
            self._score_bmi(metrics.get("BMI", 0)) +
            self._score_age(metrics.get("Age", 0)) +
            self._score_bp(metrics.get("BloodPressure", 0))
        )
        
        if score <= 2:
            category = "Low Risk"
        elif score <= 5:
            category = "Moderate Risk"
        else:
            category = "High Risk"
            
        return score, category


# ==========================================
# 3. PRESENTATION LAYER (The View)
# ==========================================
class ConsoleView:
    """Handles user interface layouts, data presentation, and input capture."""
    
    def display_main_menu(self):
        print("\n=== Diabetes Risk Scoring System ===")
        print("1. Assess Patient Risk")
        print("2. Exit")
        return input("Select an option (1-2): ").strip()

    def display_patient_list(self, patient_ids):
        print("\n--- Valid Patient IDs ---")
        print(" | ".join(patient_ids))
        print("-------------------------")

    def prompt_patient_id(self):
        return input("Enter Patient ID to assess: ").strip()

    def display_error(self, message):
        print(f"\n[!] ERROR: {message}")

    def display_patient_profile(self, patient_id, data):
        print(f"\n--- Clinical Profile for Patient {patient_id} ---")
        for key, value in data.items():
            print(f"  {key}: {value}")
        print("---------------------------------------")

    def prompt_modifications(self, current_data):
        print("\nWould you like to modify any metrics before calculating?")
        print("(Enter a new number, or press ENTER to keep current value)")
        
        updated_data = {}
        for key, current_val in current_data.items():
            while True:
                user_input = input(f"  {key} [{current_val}]: ").strip()
                if not user_input:
                    updated_data[key] = current_val
                    break
                try:
                    updated_data[key] = float(user_input)
                    break
                except ValueError:
                    print("  [!] Invalid input. Please enter a numerical value.")
        return updated_data

 def display_diagnostic_report(self, score, category):
        print("\n******************************************")
        print("------------------------------------------")
        print("         OFFICIAL MEDICAL RECEIPT         ")
        print("          DIAGNOSTIC RISK REPORT          ")
        print("------------------------------------------")
        print(f" Total Score   : {score}")
        print(f" Risk Category : {category.upper()}")
        print("------------------------------------------")
        print("      *** CONFIDENTIAL WARNING ***        ")
        print("******************************************\n")


# ==========================================
# 4. ORCHESTRATION LAYER (The Controller)
# ==========================================
class ApplicationController:
    """Manages workflow and coordinates interactions between layers."""
    
    def __init__(self, model, service, view):
        self.model = model
        self.service = service
        self.view = view

    def run(self):
        while True:
            choice = self.view.display_main_menu()
            
            if choice == '1':
                self._handle_risk_assessment()
            elif choice == '2':
                print("\nExiting system. Goodbye!")
                break
            else:
                self.view.display_error("Invalid selection. Please choose 1 or 2.")

    def _handle_risk_assessment(self):
        # 1. Get and show valid IDs
        patient_ids = self.model.get_all_patient_ids()
        self.view.display_patient_list(patient_ids)
        
        # 2. Ask user for ID selection
        selected_id = self.view.prompt_patient_id()
        
        if not selected_id.isdigit():
            self.view.display_error("Patient ID must be a number.")
            return
            
        if selected_id not in patient_ids:
            self.view.display_error("Patient ID not found in the database.")
            return

        # 3. Fetch and display profile
        profile = self.model.get_patient(selected_id)
        self.view.display_patient_profile(selected_id, profile)
        
        # 4. Prompt for overrides
        updated_profile = self.view.prompt_modifications(profile)
        
        # Save updates to model
        self.model.update_patient(selected_id, updated_profile)
        
        # 5. Calculate Risk
        final_profile = self.model.get_patient(selected_id)
        score, category = self.service.calculate_risk(final_profile)
        
        # 6. Display Report
        self.view.display_diagnostic_report(score, category)


# ==========================================
# 5. AUTOMATED TESTING SUITE (3-Tier)
# ==========================================
class TestDiabetesRiskSystem(unittest.TestCase):
    
    def setUp(self):
        self.model = PatientModel()
        self.service = RiskScoringService()
        self.view = ConsoleView()
        self.controller = ApplicationController(self.model, self.service, self.view)

    # --- TIER 1: UNIT TESTS ---
    def test_model_data_cleanup(self):
        """Verify the model properly fixes a BMI of 0 with the median of valid BMIs."""
        # Patient 102 originally had BMI 0. Median of (22.5, 32.1, 27.5) is 27.5.
        p102 = self.model.get_patient("102")
        self.assertEqual(p102["BMI"], 27.5)

    def test_service_scoring_logic(self):
        """Verify the business logic correctly assigns scores and categories."""
        # Extreme Low Risk
        low_profile = {"Glucose": 90, "BMI": 22, "Age": 30, "BloodPressure": 110}
        score, cat = self.service.calculate_risk(low_profile)
        self.assertEqual(score, 0)
        self.assertEqual(cat, "Low Risk")

        # Extreme High Risk
        high_profile = {"Glucose": 150, "BMI": 35, "Age": 65, "BloodPressure": 145}
        score, cat = self.service.calculate_risk(high_profile)
        self.assertEqual(score, 8)
        self.assertEqual(cat, "High Risk")

    # --- TIER 2: END-TO-END (E2E) TESTS ---
    @patch('sys.stdout', new_callable=io.StringIO)
    @patch('builtins.input', side_effect=['1', '103', '', '', '', '', '2'])
    def test_e2e_workflow(self, mock_input, mock_stdout):
        """Simulate a complete user journey looping through layers."""
        self.controller.run()
        output = mock_stdout.getvalue()
        
        # Assertions to ensure standard lifecycle occurred
        self.assertIn("Valid Patient IDs", output)
        self.assertIn("Clinical Profile for Patient 103", output)
        self.assertIn("DIAGNOSTIC RISK REPORT", output)
        # Patient 103 (default values) should trigger high risk based on logic
        self.assertIn("HIGH RISK", output)
        self.assertIn("Exiting system. Goodbye!", output)

    # --- TIER 3: PERFORMANCE BENCHMARKING ---
    def test_performance_benchmark(self):
        """Test how fast the scoring engine runs on high volume data."""
        test_profile = {"Glucose": 110.0, "BMI": 28.5, "Age": 45.0, "BloodPressure": 130.0}
        iterations = 100_000
        
        start_time = time.perf_counter()
        for _ in range(iterations):
            self.service.calculate_risk(test_profile)
        end_time = time.perf_counter()
        
        duration = end_time - start_time
        print(f"\n[PERFORMANCE] {iterations} risk calculations executed in {duration:.4f} seconds.")
        # Ensure it processes 100k records in less than 0.5 seconds (standard for this complexity)
        self.assertLess(duration, 0.5)


# ==========================================
# ENTRY POINT & CONFIGURATION
# ==========================================
# TOGGLE THIS VARIABLE:
# False = Run Application normally
# True = Run Automated Testing Suite
RUN_TEST_SUITE = False

if __name__ == "__main__":
    if RUN_TEST_SUITE:
        print("Launching Automated 3-Tier Testing Suite...\n")
        # Add exit=False to prevent Jupyter/IPython from crashing
        unittest.main(argv=['first-arg-is-ignored'], exit=False)
    else:
        # Instantiate and run the 4-Tier Application
        app_model = PatientModel()
        app_service = RiskScoringService()
        app_view = ConsoleView()
        
        app_controller = ApplicationController(app_model, app_service, app_view)
        app_controller.run()