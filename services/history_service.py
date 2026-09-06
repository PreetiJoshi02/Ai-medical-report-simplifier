import os
import sqlite3
import json
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional


class HistoryService:
    """Service to store and retrieve report history, support report comparisons, and manage samples."""

    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            if os.environ.get("VERCEL"):
                db_path = "/tmp/medilens.db"
            else:
                base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                data_dir = os.path.join(base_dir, "data")
                try:
                    os.makedirs(data_dir, exist_ok=True)
                    db_path = os.path.join(data_dir, "medilens.db")
                except Exception:
                    db_path = "/tmp/medilens.db"

        self.db_path = db_path
        self._init_db()
        self._seed_sample_reports()

    import contextlib

    @contextlib.contextmanager
    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def _init_db(self):
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS reports (
                    id TEXT PRIMARY KEY,
                    patient_name TEXT,
                    filename TEXT,
                    source_type TEXT,
                    total_tests INTEGER,
                    normal_count INTEGER,
                    abnormal_count INTEGER,
                    created_at TIMESTAMP,
                    data_json TEXT
                )
            """)
            conn.commit()

    def save_report(self, report_data: Dict[str, Any], source_type: str = "Uploaded Document", filename: str = "report.pdf") -> str:
        report_id = str(uuid.uuid4())[:8]
        patient_name = report_data.get("patient_info", {}).get("name", "Patient")
        metrics = report_data.get("metrics", {})
        total_tests = metrics.get("total_tests", len(report_data.get("tests", [])))
        normal_count = metrics.get("normal", 0)
        abnormal_count = metrics.get("abnormal_total", 0)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO reports (id, patient_name, filename, source_type, total_tests, normal_count, abnormal_count, created_at, data_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                report_id,
                patient_name,
                filename,
                source_type,
                total_tests,
                normal_count,
                abnormal_count,
                now,
                json.dumps(report_data)
            ))
            conn.commit()

        return report_id

    def get_report(self, report_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
            if not row:
                return None
            data = json.loads(row["data_json"])
            data["id"] = row["id"]
            data["created_at"] = row["created_at"]
            data["filename"] = row["filename"]
            data["source_type"] = row["source_type"]
            return data

    def list_reports(self) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute("SELECT id, patient_name, filename, source_type, total_tests, normal_count, abnormal_count, created_at FROM reports ORDER BY created_at DESC").fetchall()
            return [dict(r) for r in rows]

    def delete_report(self, report_id: str) -> bool:
        with self._get_connection() as conn:
            cursor = conn.execute("DELETE FROM reports WHERE id = ?", (report_id,))
            conn.commit()
            return cursor.rowcount > 0

    def compare_reports(self, report_id_1: str, report_id_2: str) -> Dict[str, Any]:
        """
        Compare two reports side-by-side and calculate neutral trends.
        """
        rep1 = self.get_report(report_id_1)
        rep2 = self.get_report(report_id_2)

        if not rep1 or not rep2:
            return {"error": "One or both reports could not be found."}

        tests1_map = {t["test_name"]: t for t in rep1.get("tests", [])}
        tests2_map = {t["test_name"]: t for t in rep2.get("tests", [])}

        all_test_names = sorted(list(set(tests1_map.keys()) | set(tests2_map.keys())))

        comparison_list = []
        for name in all_test_names:
            t1 = tests1_map.get(name)
            t2 = tests2_map.get(name)

            v1 = t1.get("value") if t1 else "N/A"
            v2 = t2.get("value") if t2 else "N/A"
            s1 = t1.get("status") if t1 else "N/A"
            s2 = t2.get("status") if t2 else "N/A"
            unit = (t1.get("unit") if t1 else "") or (t2.get("unit") if t2 else "")
            ref = (t1.get("reference_range") if t1 else "") or (t2.get("reference_range") if t2 else "")

            # Neutral Trend Evaluation
            trend = "No change"
            trend_badge = "secondary"

            if isinstance(v1, (int, float)) and isinstance(v2, (int, float)):
                diff = v2 - v1
                if abs(diff) < 0.001:
                    trend = "Stable"
                    trend_badge = "info"
                elif diff > 0:
                    trend = f"Increased (+{diff:.2g} {unit})".strip()
                    trend_badge = "warning" if s2 in ("HIGH", "BORDERLINE") else "primary"
                else:
                    trend = f"Decreased ({diff:.2g} {unit})".strip()
                    trend_badge = "warning" if s2 in ("LOW", "BORDERLINE") else "primary"

                if s1 in ("HIGH", "LOW", "BORDERLINE") and s2 == "NORMAL":
                    trend = "Returned to Standard Range"
                    trend_badge = "success"

            comparison_list.append({
                "test_name": name,
                "unit": unit,
                "ref_range": ref,
                "report_1": {"value": v1, "status": s1},
                "report_2": {"value": v2, "status": s2},
                "trend": trend,
                "trend_badge": trend_badge
            })

        return {
            "report_1": {
                "id": rep1["id"],
                "name": rep1.get("patient_info", {}).get("name", "Patient 1"),
                "date": rep1.get("patient_info", {}).get("date", rep1.get("created_at")),
                "filename": rep1.get("filename")
            },
            "report_2": {
                "id": rep2["id"],
                "name": rep2.get("patient_info", {}).get("name", "Patient 2"),
                "date": rep2.get("patient_info", {}).get("date", rep2.get("created_at")),
                "filename": rep2.get("filename")
            },
            "comparison": comparison_list
        }

    def _seed_sample_reports(self):
        """Seed demo sample reports if DB is empty."""
        with self._get_connection() as conn:
            count = conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0]
            if count > 0:
                return

        # Sample 1: Comprehensive CBC & Metabolic Report
        sample1_data = {
            "patient_info": {"name": "Priya Verma", "age": "34 Years", "gender": "Female", "date": "15-Jan-2026"},
            "metrics": {"total_tests": 6, "normal": 4, "low": 1, "high": 1, "borderline": 0, "unknown": 0, "abnormal_total": 2},
            "tests": [
                {
                    "test_name": "Hemoglobin (Hb)",
                    "value": 10.4,
                    "unit": "g/dL",
                    "reference_range": "12.0 - 15.5 g/dL",
                    "ref_min": 12.0,
                    "ref_max": 15.5,
                    "status": "LOW",
                    "category": "Complete Blood Count",
                    "description": "Protein in red blood cells that carries oxygen.",
                    "simple_explanation": "Your hemoglobin value is below the standard reference range provided by the lab.",
                    "translations": {
                        "hi": "Hemoglobin (Hb): आपका मान 10.4 g/dL प्रयोगशाला संदर्भ सीमा से कम (LOW) है।",
                        "kn": "Hemoglobin (Hb): ನಿಮ್ಮ ಮೌಲ್ಯ 10.4 g/dL ಸಾಮಾನ್ಯ ಮಟ್ಟಕ್ಕಿಂತ ಕಡಿಮೆಯಾಗಿದೆ (LOW)."
                    }
                },
                {
                    "test_name": "Total Leukocyte Count (WBC)",
                    "value": 6800.0,
                    "unit": "cells/mcL",
                    "reference_range": "4000.0 - 11000.0 cells/mcL",
                    "ref_min": 4000.0,
                    "ref_max": 11000.0,
                    "status": "NORMAL",
                    "category": "Complete Blood Count",
                    "description": "Immune cells that fight infections.",
                    "simple_explanation": "Your white blood cell count is within normal limits.",
                    "translations": {
                        "hi": "Total Leukocyte Count (WBC): आपका मान 6800.0 cells/mcL सामान्य सीमा के भीतर है।",
                        "kn": "Total Leukocyte Count (WBC): ನಿಮ್ಮ ಮೌಲ್ಯ 6800.0 cells/mcL ಸಾಮಾನ್ಯ ಪ್ರಮಾಣದೊಳಗೆ ಇದೆ."
                    }
                },
                {
                    "test_name": "Platelet Count",
                    "value": 240000.0,
                    "unit": "cells/mcL",
                    "reference_range": "150000.0 - 450000.0 cells/mcL",
                    "ref_min": 150000.0,
                    "ref_max": 450000.0,
                    "status": "NORMAL",
                    "category": "Complete Blood Count",
                    "description": "Clotting fragments to stop bleeding.",
                    "simple_explanation": "Your platelet count is in the standard range.",
                    "translations": {
                        "hi": "Platelet Count: आपका मान 240000.0 cells/mcL सामान्य सीमा में है।",
                        "kn": "Platelet Count: ನಿಮ್ಮ ಮೌಲ್ಯ 240000.0 cells/mcL ಸಾಮಾನ್ಯ ಪ್ರಮಾಣದಲ್ಲಿದೆ."
                    }
                },
                {
                    "test_name": "Fasting Blood Glucose",
                    "value": 118.0,
                    "unit": "mg/dL",
                    "reference_range": "70.0 - 99.0 mg/dL",
                    "ref_min": 70.0,
                    "ref_max": 99.0,
                    "status": "HIGH",
                    "category": "Diabetes & Metabolism",
                    "description": "Fasting blood sugar level.",
                    "simple_explanation": "Your fasting glucose is higher than the standard lab reference threshold.",
                    "translations": {
                        "hi": "Fasting Blood Glucose: आपका मान 118.0 mg/dL प्रयोगशाला संदर्भ सीमा से अधिक (HIGH) है।",
                        "kn": "Fasting Blood Glucose: ನಿಮ್ಮ ಮೌಲ್ಯ 118.0 mg/dL ಸಾಮಾನ್ಯ ಮಟ್ಟಕ್ಕಿಂತ ಹೆಚ್ಚಾಗಿದೆ (HIGH)."
                    }
                },
                {
                    "test_name": "Serum Creatinine",
                    "value": 0.9,
                    "unit": "mg/dL",
                    "reference_range": "0.6 - 1.2 mg/dL",
                    "ref_min": 0.6,
                    "ref_max": 1.2,
                    "status": "NORMAL",
                    "category": "Kidney Function",
                    "description": "Kidney filtration waste marker.",
                    "simple_explanation": "Your kidney function marker creatinine is within standard healthy bounds.",
                    "translations": {
                        "hi": "Serum Creatinine: आपका मान 0.9 mg/dL सामान्य सीमा में है।",
                        "kn": "Serum Creatinine: ನಿಮ್ಮ ಮೌಲ್ಯ 0.9 mg/dL ಸಾಮಾನ್ಯ ಪ್ರಮಾಣದಲ್ಲಿದೆ."
                    }
                },
                {
                    "test_name": "Vitamin D (25-Hydroxy)",
                    "value": 42.0,
                    "unit": "ng/mL",
                    "reference_range": "30.0 - 100.0 ng/mL",
                    "ref_min": 30.0,
                    "ref_max": 100.0,
                    "status": "NORMAL",
                    "category": "Vitamins & Minerals",
                    "description": "Bone and immune vitamin level.",
                    "simple_explanation": "Your Vitamin D level is sufficient and healthy.",
                    "translations": {
                        "hi": "Vitamin D: आपका मान 42.0 ng/mL पर्याप्त और सामान्य है।",
                        "kn": "Vitamin D: ನಿಮ್ಮ ಮೌಲ್ಯ 42.0 ng/mL ಸಾಮಾನ್ಯ ಮಟ್ಟದಲ್ಲಿದೆ."
                    }
                }
            ],
            "summary": {
                "overall_summary": "This report for Priya Verma demonstrates healthy kidney function, white blood cells, and vitamin D levels. Hemoglobin is below the reference range (10.4 g/dL) and fasting blood glucose is elevated (118.0 mg/dL).",
                "normal_results": ["Total Leukocyte Count (WBC)", "Platelet Count", "Serum Creatinine", "Vitamin D (25-Hydroxy)"],
                "abnormal_results": ["Hemoglobin (Hb) (10.4 g/dL - LOW)", "Fasting Blood Glucose (118.0 mg/dL - HIGH)"],
                "what_it_means": "Lower hemoglobin may be discussed with a doctor regarding iron or dietary intake. Elevated fasting glucose provides context for your physician to check metabolic trends.",
                "suggested_next_steps": "Consider discussing these results with a qualified healthcare professional.",
                "disclaimer": "Educational information only. This application does not provide medical diagnosis or replace professional medical advice."
            }
        }

        # Sample 2: Follow-up Report (June 2026) for Priya Verma (shows improvement)
        sample2_data = {
            "patient_info": {"name": "Priya Verma", "age": "34 Years", "gender": "Female", "date": "20-Jun-2026"},
            "metrics": {"total_tests": 6, "normal": 6, "low": 0, "high": 0, "borderline": 0, "unknown": 0, "abnormal_total": 0},
            "tests": [
                {
                    "test_name": "Hemoglobin (Hb)",
                    "value": 12.6,
                    "unit": "g/dL",
                    "reference_range": "12.0 - 15.5 g/dL",
                    "ref_min": 12.0,
                    "ref_max": 15.5,
                    "status": "NORMAL",
                    "category": "Complete Blood Count",
                    "description": "Protein in red blood cells that carries oxygen.",
                    "simple_explanation": "Your hemoglobin is now within the standard normal reference range.",
                    "translations": {
                        "hi": "Hemoglobin (Hb): आपका मान 12.6 g/dL अब सामान्य संदर्भ सीमा में है।",
                        "kn": "Hemoglobin (Hb): ನಿಮ್ಮ ಮೌಲ್ಯ 12.6 g/dL ಈಗ ಸಾಮಾನ್ಯ ಪ್ರಮಾಣದಲ್ಲಿದೆ."
                    }
                },
                {
                    "test_name": "Total Leukocyte Count (WBC)",
                    "value": 6500.0,
                    "unit": "cells/mcL",
                    "reference_range": "4000.0 - 11000.0 cells/mcL",
                    "ref_min": 4000.0,
                    "ref_max": 11000.0,
                    "status": "NORMAL",
                    "category": "Complete Blood Count",
                    "description": "Immune cells that fight infections.",
                    "simple_explanation": "Your white blood cell count remains normal.",
                    "translations": {
                        "hi": "Total Leukocyte Count (WBC): आपका मान 6500.0 cells/mcL सामान्य सीमा में है।",
                        "kn": "Total Leukocyte Count (WBC): ನಿಮ್ಮ ಮೌಲ್ಯ 6500.0 cells/mcL ಸಾಮಾನ್ಯ ಪ್ರಮಾಣದಲ್ಲಿದೆ."
                    }
                },
                {
                    "test_name": "Platelet Count",
                    "value": 255000.0,
                    "unit": "cells/mcL",
                    "reference_range": "150000.0 - 450000.0 cells/mcL",
                    "ref_min": 150000.0,
                    "ref_max": 450000.0,
                    "status": "NORMAL",
                    "category": "Complete Blood Count",
                    "description": "Clotting fragments to stop bleeding.",
                    "simple_explanation": "Your platelet count is normal.",
                    "translations": {
                        "hi": "Platelet Count: सामान्य सीमा में है।",
                        "kn": "Platelet Count: ಸಾಮಾನ್ಯ ಪ್ರಮಾಣದಲ್ಲಿದೆ."
                    }
                },
                {
                    "test_name": "Fasting Blood Glucose",
                    "value": 94.0,
                    "unit": "mg/dL",
                    "reference_range": "70.0 - 99.0 mg/dL",
                    "ref_min": 70.0,
                    "ref_max": 99.0,
                    "status": "NORMAL",
                    "category": "Diabetes & Metabolism",
                    "description": "Fasting blood sugar level.",
                    "simple_explanation": "Your fasting glucose is within the standard healthy reference bounds.",
                    "translations": {
                        "hi": "Fasting Blood Glucose: आपका मान 94.0 mg/dL सामान्य सीमा में है।",
                        "kn": "Fasting Blood Glucose: ನಿಮ್ಮ ಮೌಲ್ಯ 94.0 mg/dL ಸಾಮಾನ್ಯ ಪ್ರಮಾಣದಲ್ಲಿದೆ."
                    }
                },
                {
                    "test_name": "Serum Creatinine",
                    "value": 0.85,
                    "unit": "mg/dL",
                    "reference_range": "0.6 - 1.2 mg/dL",
                    "ref_min": 0.6,
                    "ref_max": 1.2,
                    "status": "NORMAL",
                    "category": "Kidney Function",
                    "description": "Kidney filtration waste marker.",
                    "simple_explanation": "Your kidney function marker creatinine is normal.",
                    "translations": {
                        "hi": "Serum Creatinine: सामान्य सीमा में है।",
                        "kn": "Serum Creatinine: ಸಾಮಾನ್ಯ ಪ್ರಮಾಣದಲ್ಲಿದೆ."
                    }
                },
                {
                    "test_name": "Vitamin D (25-Hydroxy)",
                    "value": 48.0,
                    "unit": "ng/mL",
                    "reference_range": "30.0 - 100.0 ng/mL",
                    "ref_min": 30.0,
                    "ref_max": 100.0,
                    "status": "NORMAL",
                    "category": "Vitamins & Minerals",
                    "description": "Bone and immune vitamin level.",
                    "simple_explanation": "Your Vitamin D level is healthy.",
                    "translations": {
                        "hi": "Vitamin D: सामान्य और स्वस्थ स्तर।",
                        "kn": "Vitamin D: ಸಾಮಾನ್ಯ ಮತ್ತು ಆರೋಗ್ಯಕರ ಮಟ್ಟ."
                    }
                }
            ],
            "summary": {
                "overall_summary": "Follow-up laboratory assessment for Priya Verma shows all measured parameters within normal expected reference ranges.",
                "normal_results": ["Hemoglobin (Hb)", "Total Leukocyte Count (WBC)", "Platelet Count", "Fasting Blood Glucose", "Serum Creatinine", "Vitamin D (25-Hydroxy)"],
                "abnormal_results": ["All measured parameters are within standard reference ranges."],
                "what_it_means": "Parameters reflect normal physiological ranges.",
                "suggested_next_steps": "Consider discussing routine follow-up intervals with your healthcare provider.",
                "disclaimer": "Educational information only. This application does not provide medical diagnosis or replace professional medical advice."
            }
        }

        self.save_report(sample1_data, "Demo Sample - Baseline (Jan)", "priya_verma_jan_report.pdf")
        self.save_report(sample2_data, "Demo Sample - Followup (Jun)", "priya_verma_jun_report.pdf")
