import re
import os
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import KNeighborsClassifier


# Comprehensive Knowledge Base of Standard Medical Lab Parameters
LAB_STANDARDS = {
    # Complete Blood Count (CBC)
    "hemoglobin": {
        "canonical": "Hemoglobin (Hb)",
        "unit": "g/dL",
        "min": 12.0,
        "max": 16.5,
        "borderline_low": 11.5,
        "borderline_high": 17.5,
        "category": "Complete Blood Count",
        "description": "Protein in red blood cells that carries oxygen from your lungs to the rest of your body."
    },
    "wbc": {
        "canonical": "Total Leukocyte Count (WBC)",
        "unit": "cells/mcL",
        "min": 4000.0,
        "max": 11000.0,
        "borderline_low": 3500.0,
        "borderline_high": 12000.0,
        "category": "Complete Blood Count",
        "description": "White blood cells help your immune system fight off infections and diseases."
    },
    "rbc": {
        "canonical": "Red Blood Cell Count (RBC)",
        "unit": "million/mcL",
        "min": 4.2,
        "max": 5.9,
        "borderline_low": 4.0,
        "borderline_high": 6.2,
        "category": "Complete Blood Count",
        "description": "Cells that deliver oxygen throughout body tissues."
    },
    "platelets": {
        "canonical": "Platelet Count",
        "unit": "cells/mcL",
        "min": 150000.0,
        "max": 450000.0,
        "borderline_low": 140000.0,
        "borderline_high": 480000.0,
        "category": "Complete Blood Count",
        "description": "Blood cell fragments essential for proper blood clotting and stopping bleeding."
    },
    "hematocrit": {
        "canonical": "Hematocrit (PCV)",
        "unit": "%",
        "min": 36.0,
        "max": 50.0,
        "borderline_low": 34.0,
        "borderline_high": 52.0,
        "category": "Complete Blood Count",
        "description": "The proportion of red blood cells in your total blood volume."
    },
    "mcv": {
        "canonical": "Mean Corpuscular Volume (MCV)",
        "unit": "fL",
        "min": 80.0,
        "max": 100.0,
        "borderline_low": 78.0,
        "borderline_high": 102.0,
        "category": "Complete Blood Count",
        "description": "Measures the average size of your red blood cells."
    },
    "mch": {
        "canonical": "Mean Corpuscular Hemoglobin (MCH)",
        "unit": "pg",
        "min": 27.0,
        "max": 33.0,
        "borderline_low": 26.0,
        "borderline_high": 34.0,
        "category": "Complete Blood Count",
        "description": "Average amount of hemoglobin inside a single red blood cell."
    },
    "neutrophils": {
        "canonical": "Neutrophils",
        "unit": "%",
        "min": 40.0,
        "max": 75.0,
        "borderline_low": 38.0,
        "borderline_high": 78.0,
        "category": "Complete Blood Count",
        "description": "Primary white blood cell type active against bacterial infections."
    },
    "lymphocytes": {
        "canonical": "Lymphocytes",
        "unit": "%",
        "min": 20.0,
        "max": 45.0,
        "borderline_low": 18.0,
        "borderline_high": 48.0,
        "category": "Complete Blood Count",
        "description": "White blood cells vital for targeted viral defense and immune memory."
    },
    "eosinophils": {
        "canonical": "Eosinophils",
        "unit": "%",
        "min": 1.0,
        "max": 6.0,
        "borderline_low": 0.5,
        "borderline_high": 7.0,
        "category": "Complete Blood Count",
        "description": "Involved in allergic responses and parasitic defense."
    },

    # Blood Sugar & Diabetes
    "glucose": {
        "canonical": "Fasting Blood Glucose",
        "unit": "mg/dL",
        "min": 70.0,
        "max": 99.0,
        "borderline_low": 65.0,
        "borderline_high": 125.0,
        "category": "Diabetes & Metabolism",
        "description": "Sugar concentration in the blood after an overnight fast."
    },
    "pp_glucose": {
        "canonical": "Postprandial Blood Glucose (PPBS)",
        "unit": "mg/dL",
        "min": 70.0,
        "max": 140.0,
        "borderline_low": 65.0,
        "borderline_high": 199.0,
        "category": "Diabetes & Metabolism",
        "description": "Blood sugar measured 2 hours after a meal."
    },
    "hba1c": {
        "canonical": "HbA1c (Glycated Hemoglobin)",
        "unit": "%",
        "min": 4.0,
        "max": 5.6,
        "borderline_low": 3.8,
        "borderline_high": 6.4,
        "category": "Diabetes & Metabolism",
        "description": "Average blood sugar level over the past 2 to 3 months."
    },

    # Lipid Panel (Cholesterol)
    "cholesterol": {
        "canonical": "Total Cholesterol",
        "unit": "mg/dL",
        "min": 125.0,
        "max": 200.0,
        "borderline_low": 100.0,
        "borderline_high": 239.0,
        "category": "Lipid Profile",
        "description": "Total amount of cholesterol fats in the blood."
    },
    "hdl": {
        "canonical": "HDL Cholesterol ('Good' Cholesterol)",
        "unit": "mg/dL",
        "min": 40.0,
        "max": 60.0,
        "borderline_low": 35.0,
        "borderline_high": 65.0,
        "category": "Lipid Profile",
        "description": "High-density lipoprotein helps remove excess cholesterol from arteries."
    },
    "ldl": {
        "canonical": "LDL Cholesterol ('Bad' Cholesterol)",
        "unit": "mg/dL",
        "min": 50.0,
        "max": 100.0,
        "borderline_low": 40.0,
        "borderline_high": 159.0,
        "category": "Lipid Profile",
        "description": "Low-density lipoprotein can build up in arterial walls."
    },
    "triglycerides": {
        "canonical": "Triglycerides",
        "unit": "mg/dL",
        "min": 50.0,
        "max": 150.0,
        "borderline_low": 40.0,
        "borderline_high": 199.0,
        "category": "Lipid Profile",
        "description": "Common type of fat stored from unused calories."
    },
    "vldl": {
        "canonical": "VLDL Cholesterol",
        "unit": "mg/dL",
        "min": 5.0,
        "max": 30.0,
        "borderline_low": 3.0,
        "borderline_high": 40.0,
        "category": "Lipid Profile",
        "description": "Very-low-density lipoprotein carrying triglycerides in blood."
    },

    # Kidney & Renal Function
    "creatinine": {
        "canonical": "Serum Creatinine",
        "unit": "mg/dL",
        "min": 0.6,
        "max": 1.2,
        "borderline_low": 0.5,
        "borderline_high": 1.4,
        "category": "Kidney Function",
        "description": "Waste product filtered out by healthy kidneys."
    },
    "bun": {
        "canonical": "Blood Urea Nitrogen (BUN)",
        "unit": "mg/dL",
        "min": 7.0,
        "max": 20.0,
        "borderline_low": 6.0,
        "borderline_high": 25.0,
        "category": "Kidney Function",
        "description": "Amount of nitrogen in your blood from urea waste."
    },
    "uric_acid": {
        "canonical": "Uric Acid",
        "unit": "mg/dL",
        "min": 3.5,
        "max": 7.2,
        "borderline_low": 3.0,
        "borderline_high": 8.0,
        "category": "Kidney & Joints",
        "description": "Byproduct of purine breakdown; high levels relate to joint crystals (gout)."
    },
    "egfr": {
        "canonical": "Estimated GFR (eGFR)",
        "unit": "mL/min/1.73m2",
        "min": 90.0,
        "max": 130.0,
        "borderline_low": 60.0,
        "borderline_high": 140.0,
        "category": "Kidney Function",
        "description": "Key measurement of how efficiently kidneys filter waste."
    },

    # Liver Function (LFT)
    "bilirubin": {
        "canonical": "Total Bilirubin",
        "unit": "mg/dL",
        "min": 0.2,
        "max": 1.2,
        "borderline_low": 0.1,
        "borderline_high": 1.5,
        "category": "Liver Function",
        "description": "Yellow pigment produced during normal breakdown of red blood cells."
    },
    "sgot": {
        "canonical": "SGOT / AST (Aspartate Aminotransferase)",
        "unit": "U/L",
        "min": 10.0,
        "max": 40.0,
        "borderline_low": 8.0,
        "borderline_high": 55.0,
        "category": "Liver Function",
        "description": "Enzyme found in liver and heart cells; rises upon tissue strain."
    },
    "sgpt": {
        "canonical": "SGPT / ALT (Alanine Aminotransferase)",
        "unit": "U/L",
        "min": 7.0,
        "max": 56.0,
        "borderline_low": 5.0,
        "borderline_high": 70.0,
        "category": "Liver Function",
        "description": "Enzyme primarily concentrated in liver cells."
    },
    "alkaline_phosphatase": {
        "canonical": "Alkaline Phosphatase (ALP)",
        "unit": "U/L",
        "min": 44.0,
        "max": 147.0,
        "borderline_low": 38.0,
        "borderline_high": 170.0,
        "category": "Liver & Bones",
        "description": "Enzyme linked to the bile ducts and bone formation."
    },
    "total_protein": {
        "canonical": "Total Protein",
        "unit": "g/dL",
        "min": 6.0,
        "max": 8.3,
        "borderline_low": 5.8,
        "borderline_high": 8.6,
        "category": "Liver & Nutrition",
        "description": "Combined measure of albumin and globulin proteins in blood."
    },
    "albumin": {
        "canonical": "Serum Albumin",
        "unit": "g/dL",
        "min": 3.5,
        "max": 5.0,
        "borderline_low": 3.2,
        "borderline_high": 5.3,
        "category": "Liver & Nutrition",
        "description": "Crucial protein maintaining fluid balance and transporting nutrients."
    },

    # Thyroid Function
    "tsh": {
        "canonical": "Thyroid Stimulating Hormone (TSH)",
        "unit": "uIU/mL",
        "min": 0.4,
        "max": 4.5,
        "borderline_low": 0.3,
        "borderline_high": 5.5,
        "category": "Thyroid Profile",
        "description": "Pituitary hormone regulating thyroid metabolic rate."
    },
    "free_t3": {
        "canonical": "Free Triiodothyronine (Free T3)",
        "unit": "pg/mL",
        "min": 2.0,
        "max": 4.4,
        "borderline_low": 1.8,
        "borderline_high": 4.8,
        "category": "Thyroid Profile",
        "description": "Active circulating thyroid hormone controlling cellular energy."
    },
    "free_t4": {
        "canonical": "Free Thyroxine (Free T4)",
        "unit": "ng/dL",
        "min": 0.8,
        "max": 1.8,
        "borderline_low": 0.7,
        "borderline_high": 2.0,
        "category": "Thyroid Profile",
        "description": "Main circulating thyroid hormone converted into active T3."
    },

    # Vitamins & Minerals
    "vitamin_d": {
        "canonical": "Vitamin D (25-Hydroxy)",
        "unit": "ng/mL",
        "min": 30.0,
        "max": 100.0,
        "borderline_low": 20.0,
        "borderline_high": 110.0,
        "category": "Vitamins & Minerals",
        "description": "Vital for calcium absorption, bone strength, and immune balance."
    },
    "vitamin_b12": {
        "canonical": "Vitamin B12 (Cobalamin)",
        "unit": "pg/mL",
        "min": 200.0,
        "max": 900.0,
        "borderline_low": 180.0,
        "borderline_high": 1000.0,
        "category": "Vitamins & Minerals",
        "description": "Essential for nerve tissue health, brain function, and red blood cells."
    },
    "calcium": {
        "canonical": "Serum Calcium",
        "unit": "mg/dL",
        "min": 8.5,
        "max": 10.5,
        "borderline_low": 8.2,
        "borderline_high": 10.8,
        "category": "Vitamins & Minerals",
        "description": "Essential mineral for bones, muscle contractions, and nerve signals."
    },
    "potassium": {
        "canonical": "Serum Potassium",
        "unit": "mEq/L",
        "min": 3.5,
        "max": 5.1,
        "borderline_low": 3.3,
        "borderline_high": 5.4,
        "category": "Electrolytes",
        "description": "Electrolyte vital for heart rhythm and nerve conduction."
    },
    "sodium": {
        "canonical": "Serum Sodium",
        "unit": "mEq/L",
        "min": 135.0,
        "max": 145.0,
        "borderline_low": 132.0,
        "borderline_high": 148.0,
        "category": "Electrolytes",
        "description": "Maintains cellular water balance and blood pressure."
    },
    "crp": {
        "canonical": "C-Reactive Protein (CRP)",
        "unit": "mg/L",
        "min": 0.0,
        "max": 5.0,
        "borderline_low": 0.0,
        "borderline_high": 10.0,
        "category": "Inflammatory Markers",
        "description": "Liver protein that increases in response to inflammation or infection."
    },
    "esr": {
        "canonical": "Erythrocyte Sedimentation Rate (ESR)",
        "unit": "mm/hr",
        "min": 0.0,
        "max": 20.0,
        "borderline_low": 0.0,
        "borderline_high": 30.0,
        "category": "Inflammatory Markers",
        "description": "Indirect measurement of systemic inflammation in the body."
    }
}


class NLPEngine:
    """
    Enhanced ML/NLP Engine that:
    1. Preserves and trains the original scikit-learn TF-IDF + KNN classifier baseline on medical_dataset.csv.
    2. Performs comprehensive regex and clinical rule extraction from lab reports.
    3. Accurately evaluates test statuses and produces multi-language explanations (English, Hindi, Kannada).
    """

    def __init__(self, dataset_path: Optional[str] = None):
        self.vectorizer = TfidfVectorizer()
        self.knn_model = KNeighborsClassifier(n_neighbors=1)
        self.dataset_loaded = False
        self.data_df = None

        if dataset_path is None:
            # Look for medical_dataset.csv relative to this file
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            dataset_path = os.path.join(base_dir, "medical_dataset.csv")

        if os.path.exists(dataset_path):
            self._train_knn_baseline(dataset_path)

    def _train_knn_baseline(self, dataset_path: str):
        """Train original TF-IDF + KNN baseline from medical_dataset.csv."""
        try:
            self.data_df = pd.read_csv(dataset_path)
            if "complex" in self.data_df.columns and "simple" in self.data_df.columns:
                X = self.data_df["complex"].astype(str)
                y = self.data_df["simple"].astype(str)
                X_vectors = self.vectorizer.fit_transform(X)
                self.knn_model.fit(X_vectors, y)
                self.dataset_loaded = True
        except Exception as e:
            print(f"[NLPEngine] Note: KNN baseline initialization warning: {e}")

    def predict_simple_diagnosis(self, complex_text: str) -> str:
        """Original KNN baseline prediction."""
        if not self.dataset_loaded or not complex_text:
            return "General medical finding provided in report."
        try:
            vec = self.vectorizer.transform([complex_text])
            prediction = self.knn_model.predict(vec)[0]
            return str(prediction)
        except Exception:
            return "Medical summary extracted from document."

    def extract_structured_report(self, report_text: str) -> Dict[str, Any]:
        """
        Parses unformatted report text into structured tests, statistics, and educational summary.
        """
        tests = []
        patient_info = self._extract_patient_metadata(report_text)

        # 1. Look for known lab parameters in the text
        lines = report_text.split("\n")
        seen_keys = set()

        # Regular expressions for lab test lines
        # e.g.: Hemoglobin: 10.2 g/dL (12.0 - 16.5) or Fasting Blood Sugar 110 mg/dl Normal (70-100)
        num_pattern = re.compile(r"[-+]?[0-9]*\.?[0-9]+")

        for line in lines:
            line_clean = line.strip()
            if not line_clean or len(line_clean) < 3:
                continue

            for key, meta in LAB_STANDARDS.items():
                if key in seen_keys:
                    continue

                # Check if this line references the parameter
                key_variants = [key, meta["canonical"].lower()]
                if key == "wbc":
                    key_variants.extend(["total leukocyte", "tlc", "white blood cell"])
                elif key == "rbc":
                    key_variants.extend(["red blood cell", "erythrocyte count"])
                elif key == "hba1c":
                    key_variants.extend(["glycosylated", "glycated hemoglobin"])
                elif key == "cholesterol":
                    key_variants.extend(["total cholesterol", "serum cholesterol"])
                elif key == "glucose":
                    key_variants.extend(["fasting glucose", "blood sugar (f)", "fbs", "fasting blood sugar"])
                elif key == "pp_glucose":
                    key_variants.extend(["postprandial", "ppbs", "blood sugar (pp)"])
                elif key == "creatinine":
                    key_variants.extend(["serum creatinine", "s. creatinine"])
                elif key == "bun":
                    key_variants.extend(["blood urea", "urea nitrogen", "s. urea"])
                elif key == "sgpt":
                    key_variants.extend(["alt", "alanine transaminase"])
                elif key == "sgot":
                    key_variants.extend(["ast", "aspartate transaminase"])
                elif key == "tsh":
                    key_variants.extend(["thyrotropin", "thyroid stimulating hormone"])
                elif key == "vitamin_d":
                    key_variants.extend(["25-oh vitamin d", "vit d3", "25 hydroxy"])
                elif key == "vitamin_b12":
                    key_variants.extend(["vit b12", "cobalamin", "cyanocobalamin"])

                matched = any(re.search(r"\b" + re.escape(v) + r"\b", line_clean, re.IGNORECASE) for v in key_variants)
                if matched:
                    # Extract numbers from line
                    numbers = num_pattern.findall(line_clean)
                    if numbers:
                        val_float = None
                        ref_min = meta["min"]
                        ref_max = meta["max"]
                        custom_ref_str = None

                        # Check if line contains a reference range in brackets or after 'ref:'
                        range_match = re.search(r"(?:ref|reference|range|normal)?[\s:\-\(]*([0-9\.]+)\s*(?:-|to|–)\s*([0-9\.]+)", line_clean, re.IGNORECASE)
                        if range_match:
                            try:
                                r_min = float(range_match.group(1))
                                r_max = float(range_match.group(2))
                                if r_min < r_max:
                                    ref_min, ref_max = r_min, r_max
                                    custom_ref_str = f"{ref_min} - {ref_max} {meta['unit']}"
                            except ValueError:
                                pass

                        # Pick the value
                        for num_str in numbers:
                            try:
                                n = float(num_str)
                                # Avoid picking range numbers as patient value
                                if custom_ref_str and (n == ref_min or n == ref_max) and len(numbers) > 1:
                                    continue
                                val_float = n
                                break
                            except ValueError:
                                continue

                        if val_float is not None:
                            seen_keys.add(key)
                            status, simple_exp = self.classify_and_explain(
                                meta["canonical"], val_float, ref_min, ref_max, meta.get("borderline_low"), meta.get("borderline_high"), meta["unit"]
                            )

                            ref_display = custom_ref_str if custom_ref_str else f"{ref_min} - {ref_max} {meta['unit']}"

                            tests.append({
                                "test_name": meta["canonical"],
                                "value": val_float,
                                "unit": meta["unit"],
                                "reference_range": ref_display,
                                "ref_min": ref_min,
                                "ref_max": ref_max,
                                "status": status,
                                "category": meta["category"],
                                "description": meta["description"],
                                "simple_explanation": simple_exp,
                                "translations": {
                                    "hi": self.translate_explanation(meta["canonical"], val_float, status, meta["unit"], "hi"),
                                    "kn": self.translate_explanation(meta["canonical"], val_float, status, meta["unit"], "kn")
                                }
                            })

        # 2. If no standard tests were detected, parse generic lines or fallback to KNN narrative
        if not tests:
            # Check if this resembles the original complex narrative format
            pred_simple = self.predict_simple_diagnosis(report_text)
            tests.append({
                "test_name": "Clinical Diagnostic Assessment",
                "value": "Evaluated",
                "unit": "",
                "reference_range": "Reference range not provided in the report.",
                "ref_min": None,
                "ref_max": None,
                "status": "UNKNOWN",
                "category": "Clinical Notes",
                "description": "Summary of observations and symptom descriptions from medical record.",
                "simple_explanation": pred_simple,
                "translations": {
                    "hi": f"रिपोर्ट सारांश: {pred_simple}",
                    "kn": f"ವರದಿ ಸಾರಾಂಶ: {pred_simple}"
                }
            })

        # 3. Calculate metrics
        total = len(tests)
        normal_count = sum(1 for t in tests if t["status"] == "NORMAL")
        low_count = sum(1 for t in tests if t["status"] == "LOW")
        high_count = sum(1 for t in tests if t["status"] == "HIGH")
        borderline_count = sum(1 for t in tests if t["status"] == "BORDERLINE")
        unknown_count = sum(1 for t in tests if t["status"] == "UNKNOWN")

        # 4. Generate structured summary sections
        summary = self._generate_structured_summary(tests, patient_info)

        return {
            "patient_info": patient_info,
            "metrics": {
                "total_tests": total,
                "normal": normal_count,
                "low": low_count,
                "high": high_count,
                "borderline": borderline_count,
                "unknown": unknown_count,
                "abnormal_total": low_count + high_count + borderline_count
            },
            "tests": tests,
            "summary": summary
        }

    @staticmethod
    def classify_and_explain(
        test_name: str,
        value: float,
        ref_min: float,
        ref_max: float,
        borderline_low: Optional[float],
        borderline_high: Optional[float],
        unit: str
    ) -> Tuple[str, str]:
        """Classify value against reference ranges into NORMAL, BORDERLINE, HIGH, LOW."""
        if ref_min is None or ref_max is None:
            return "UNKNOWN", f"{test_name} is recorded as {value} {unit}. Reference range not provided in the report."

        # Check normal
        if ref_min <= value <= ref_max:
            return "NORMAL", f"Your {test_name} of {value} {unit} is within the standard healthy reference range ({ref_min}–{ref_max} {unit})."

        # Check borderline low
        if borderline_low is not None and borderline_low <= value < ref_min:
            return "BORDERLINE", f"Your {test_name} of {value} {unit} is slightly below the lower limit ({ref_min} {unit}), indicating a borderline low reading."

        # Check borderline high
        if borderline_high is not None and ref_max < value <= borderline_high:
            return "BORDERLINE", f"Your {test_name} of {value} {unit} is slightly above the upper limit ({ref_max} {unit}), indicating a borderline elevated reading."

        # Check Low
        if value < ref_min:
            return "LOW", f"Your {test_name} of {value} {unit} is below the laboratory reference range ({ref_min}–{ref_max} {unit})."

        # High
        return "HIGH", f"Your {test_name} of {value} {unit} is above the laboratory reference range ({ref_min}–{ref_max} {unit})."

    @staticmethod
    def translate_explanation(test_name: str, value: Any, status: str, unit: str, lang: str) -> str:
        """Translate test explanation to Hindi or Kannada while keeping test name, numbers and units intact."""
        val_str = f"{value} {unit}".strip() if unit else str(value)

        if lang == "hi":
            if status == "NORMAL":
                return f"{test_name}: आपका मान {val_str} सामान्य संदर्भ सीमा (Normal Range) के भीतर है।"
            elif status == "BORDERLINE":
                return f"{test_name}: आपका मान {val_str} सामान्य सीमा के थोड़ा बाहर (Borderline) है।"
            elif status == "LOW":
                return f"{test_name}: आपका मान {val_str} प्रयोगशाला संदर्भ सीमा से कम (LOW) है।"
            elif status == "HIGH":
                return f"{test_name}: आपका मान {val_str} प्रयोगशाला संदर्भ सीमा से अधिक (HIGH) है।"
            else:
                return f"{test_name}: मान {val_str} दर्ज किया गया है।"
        elif lang == "kn":
            if status == "NORMAL":
                return f"{test_name}: ನಿಮ್ಮ ಮೌಲ್ಯ {val_str} ಸಾಮಾನ್ಯ ಪ್ರಮಾಣದೊಳಗೆ (Normal Range) ಇದೆ."
            elif status == "BORDERLINE":
                return f"{test_name}: ನಿಮ್ಮ ಮೌಲ್ಯ {val_str} ಸ್ವಲ್ಪ ಮಟ್ಟಿಗೆ ವ್ಯತ್ಯಾಸವಾಗಿದೆ (Borderline)."
            elif status == "LOW":
                return f"{test_name}: ನಿಮ್ಮ ಮೌಲ್ಯ {val_str} ಸಾಮಾನ್ಯ ಮಟ್ಟಕ್ಕಿಂತ ಕಡಿಮೆಯಾಗಿದೆ (LOW)."
            elif status == "HIGH":
                return f"{test_name}: ನಿಮ್ಮ ಮೌಲ್ಯ {val_str} ಸಾಮಾನ್ಯ ಮಟ್ಟಕ್ಕಿಂತ ಹೆಚ್ಚಾಗಿದೆ (HIGH)."
            else:
                return f"{test_name}: ಮೌಲ್ಯ {val_str} ದಾಖಲಾಗಿದೆ."

        return f"{test_name} is {val_str} with status {status}."

    def _extract_patient_metadata(self, text: str) -> Dict[str, Any]:
        """Extract patient name, age, gender, date from text if present."""
        name = "Patient"
        age = "Not specified"
        gender = "Not specified"
        date = "Recent"

        for line in text.split("\n"):
            line_str = line.strip()
            if not line_str:
                continue

            if name == "Patient":
                name_m = re.search(r"(?:Patient\s*Name|Pt\s*Name|Patient|Name)[\s:\-]+([A-Za-z\s\.]+)", line_str, re.IGNORECASE)
                if name_m:
                    cand = re.split(r",|\bAge\b|\bGender\b|\bSex\b|\bDate\b|\|", name_m.group(1), flags=re.IGNORECASE)[0].strip()
                    # Exclude obvious non-name header lines
                    is_invalid = any(re.search(r"\b" + re.escape(k) + r"\b", cand, re.IGNORECASE) for k in ["report", "hospital", "laboratory", "specimen", "summary"])
                    if 1 < len(cand) < 40 and not is_invalid:
                        name = cand

            if age == "Not specified":
                age_match = re.search(r"(?:Age|Yrs|Years)[\s:\-]+(\d{1,3})", line_str, re.IGNORECASE)
                if age_match:
                    age = f"{age_match.group(1)} Years"

            if gender == "Not specified":
                gender_match = re.search(r"(?:Gender|Sex)[\s:\-]+(Male|Female|Other|M|F)\b", line_str, re.IGNORECASE)
                if gender_match:
                    g = gender_match.group(1).upper()
                    gender = "Male" if g in ("M", "MALE") else ("Female" if g in ("F", "FEMALE") else g)

            if date == "Recent":
                date_match = re.search(r"(?:Date|Report\s*Date)[\s:\-]+(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})", line_str, re.IGNORECASE)
                if date_match:
                    date = date_match.group(1)

        return {
            "name": name,
            "age": age,
            "gender": gender,
            "date": date
        }

    def _generate_structured_summary(self, tests: List[Dict[str, Any]], patient_info: Dict[str, Any]) -> Dict[str, Any]:
        """Generate clinical summary with safe language."""
        normal_tests = [t["test_name"] for t in tests if t["status"] == "NORMAL"]
        abnormal_tests = [f"{t['test_name']} ({t['value']} {t['unit']} - {t['status']})" for t in tests if t["status"] in ("LOW", "HIGH", "BORDERLINE")]

        if abnormal_tests:
            overall = f"This report for {patient_info['name']} contains {len(tests)} evaluated parameters. While {len(normal_tests)} values fall within standard ranges, {len(abnormal_tests)} parameter(s) are outside the laboratory reference thresholds."
        else:
            overall = f"This report for {patient_info['name']} contains {len(tests)} evaluated parameters, all of which fall within the expected laboratory reference ranges."

        return {
            "overall_summary": overall,
            "normal_results": normal_tests if normal_tests else ["No normal parameters identified."],
            "abnormal_results": abnormal_tests if abnormal_tests else ["All measured parameters are within standard reference ranges."],
            "what_it_means": "Laboratory reference ranges represent expected values for the majority of a healthy population. Values outside standard limits provide informational context for your doctor.",
            "suggested_next_steps": "Consider discussing these results with a qualified healthcare professional. Do not alter any medications or diet without consulting your doctor.",
            "disclaimer": "Educational information only. This application does not provide medical diagnosis or replace professional medical advice."
        }
