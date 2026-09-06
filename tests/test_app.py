import unittest
import io
import json
import os
import sys

# Ensure project root is in path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from services.ocr_service import OCRService
from services.nlp_engine import NLPEngine
from services.validation_service import ValidationService
from services.pdf_service import PDFReportService
from services.history_service import HistoryService


class TestMediLensAI(unittest.TestCase):

    def setUp(self):
        app.config['TESTING'] = True
        self.client = app.test_client()
        self.nlp = NLPEngine()
        self.history = HistoryService()

    def test_ocr_clean_text(self):
        raw = "Hemoglobin:\t 10.2   g/dL \r\n\r\n\n Reference: 12.0-16.5"
        cleaned = OCRService.clean_text(raw)
        self.assertIn("Hemoglobin: 10.2 g/dL", cleaned)
        self.assertNotIn("\r", cleaned)

    def test_nlp_extraction_and_classification(self):
        report_text = """
        Patient Name: Sneha Patel, Age: 32 Years, Gender: Female
        Hemoglobin: 9.8 g/dL (Reference: 12.0 - 15.5)
        Fasting Blood Glucose: 135 mg/dL (Reference: 70 - 99)
        Total Leukocyte Count (WBC): 7200 cells/mcL (Reference: 4000 - 11000)
        """
        result = self.nlp.extract_structured_report(report_text)
        self.assertIn("patient_info", result)
        self.assertEqual(result["patient_info"]["name"], "Sneha Patel")
        self.assertEqual(result["metrics"]["total_tests"], 3)
        self.assertEqual(result["metrics"]["low"], 1)   # Hemoglobin
        self.assertEqual(result["metrics"]["high"], 1)  # Glucose
        self.assertEqual(result["metrics"]["normal"], 1)# WBC

        # Check multilingual translations exist
        hb_test = next(t for t in result["tests"] if "Hemoglobin" in t["test_name"])
        self.assertIn("hi", hb_test["translations"])
        self.assertIn("kn", hb_test["translations"])

    def test_validation_service(self):
        # Validation of empty file
        empty_file = io.BytesIO(b"")
        valid, msg = ValidationService.validate_file(empty_file, "empty.pdf")
        self.assertFalse(valid)

        # Validation of disallowed extension
        dummy_file = io.BytesIO(b"test data")
        valid, msg = ValidationService.validate_file(dummy_file, "malicious.exe")
        self.assertFalse(valid)

    def test_pdf_generation(self):
        sample_report = {
            "id": "test_123",
            "patient_info": {"name": "Test User", "age": "40 Years", "gender": "Male", "date": "01-Jan-2026"},
            "metrics": {"total_tests": 1, "normal": 0, "low": 1, "high": 0, "borderline": 0, "unknown": 0, "abnormal_total": 1},
            "tests": [{
                "test_name": "Hemoglobin (Hb)",
                "value": 10.2,
                "unit": "g/dL",
                "reference_range": "12.0 - 16.5 g/dL",
                "ref_min": 12.0,
                "ref_max": 16.5,
                "status": "LOW",
                "simple_explanation": "Below standard reference range."
            }],
            "summary": {
                "overall_summary": "Test summary.",
                "suggested_next_steps": "Consult healthcare provider."
            }
        }
        pdf_buffer = PDFReportService.generate_report_pdf(sample_report)
        self.assertIsNotNone(pdf_buffer)
        pdf_bytes = pdf_buffer.getvalue()
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))

    def test_flask_routes(self):
        # 1. Home Page
        res_home = self.client.get("/")
        self.assertEqual(res_home.status_code, 200)
        self.assertIn(b"MediLens", res_home.data)

        # 2. Upload Page
        res_upload = self.client.get("/upload")
        self.assertEqual(res_upload.status_code, 200)

        # 3. Analyze API with direct text
        res_analyze = self.client.post("/api/analyze", data={
            "report_text": "Patient Name: Test Person\nHemoglobin: 13.5 g/dL (Reference: 12.0 - 16.0)"
        })
        self.assertEqual(res_analyze.status_code, 200)
        data = json.loads(res_analyze.data)
        self.assertTrue(data["success"])
        report_id = data["report_id"]

        # 4. Dashboard View
        res_dash = self.client.get(f"/dashboard/{report_id}")
        self.assertEqual(res_dash.status_code, 200)
        self.assertIn(b"Test Person", res_dash.data)

        # 5. Chat API
        res_chat = self.client.post("/api/chat", json={
            "report_id": report_id,
            "question": "What is my hemoglobin level?"
        })
        self.assertEqual(res_chat.status_code, 200)
        chat_data = json.loads(res_chat.data)
        self.assertTrue(chat_data["success"])
        self.assertIn("Hemoglobin", chat_data["answer"])

        # 6. Download PDF
        res_pdf = self.client.get(f"/download-pdf/{report_id}")
        self.assertEqual(res_pdf.status_code, 200)
        self.assertEqual(res_pdf.content_type, "application/pdf")

        # 7. Compare Page
        res_comp = self.client.get("/compare")
        self.assertEqual(res_comp.status_code, 200)

        # 8. History Page
        res_hist = self.client.get("/history")
        self.assertEqual(res_hist.status_code, 200)


if __name__ == "__main__":
    unittest.main()
