import os
import json
import logging
from typing import Dict, Any, Optional
from services.nlp_engine import NLPEngine
from services.validation_service import ValidationService

logger = logging.getLogger(__name__)

# Try importing google-generativeai
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


class AIService:
    """
    AI Medical Report Simplifier Service.
    Uses Google Gemini API when configured, with seamless fallback to high-precision local NLPEngine.
    """

    def __init__(self, nlp_engine: Optional[NLPEngine] = None):
        self.nlp_engine = nlp_engine or NLPEngine()
        self.api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        self.client = None
        self.model = None

        if GEMINI_AVAILABLE and self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel("gemini-1.5-flash")
            except Exception as e:
                logger.warning(f"Failed to configure Gemini model: {e}")
                self.model = None

    def analyze_report(self, report_text: str) -> Dict[str, Any]:
        """
        Analyze medical report text.
        Extracts structured parameters, classifications, and educational summaries.
        """
        # Always compute baseline NLP analysis first for safety & offline reliability
        fallback_data = self.nlp_engine.extract_structured_report(report_text)

        if not self.model:
            return fallback_data

        prompt = f"""
You are MediLens AI, an educational clinical report simplification engine.
Your goal is to parse medical laboratory reports and extract structured test parameters and educational plain-language explanations.

STRICT MEDICAL SAFETY RULES:
- EDUCATIONAL ONLY. Do NOT provide medical diagnosis or prescribe treatments.
- If a reference range is present in the report, extract it faithfully.
- If a reference range is NOT in the report, output "Reference range not provided in the report."
- Status must be strictly one of: "NORMAL", "BORDERLINE", "HIGH", "LOW", "UNKNOWN".
- Suggested next steps must use neutral phrasing: "Consider discussing these results with a qualified healthcare professional."

Return a strictly valid JSON object matching this schema:
{{
  "patient_info": {{
    "name": "Patient Name or Patient",
    "age": "Age string or Not specified",
    "gender": "Male/Female/Not specified",
    "date": "Report date or Recent"
  }},
  "tests": [
    {{
      "test_name": "Standard Lab Test Name (e.g. Hemoglobin)",
      "value": 10.2,
      "unit": "g/dL",
      "reference_range": "12.0 - 16.5 g/dL",
      "ref_min": 12.0,
      "ref_max": 16.5,
      "status": "LOW",
      "category": "Complete Blood Count",
      "description": "Short 1-sentence physiological role of test",
      "simple_explanation": "Simple patient-friendly explanation in English",
      "translations": {{
        "hi": "Hindi translation keeping test name and numbers unchanged",
        "kn": "Kannada translation keeping test name and numbers unchanged"
      }}
    }}
  ],
  "summary": {{
    "overall_summary": "Plain language summary of findings",
    "normal_results": ["List of normal test names"],
    "abnormal_results": ["List of abnormal test names with values"],
    "what_it_means": "Educational explanation of what these tests indicate",
    "suggested_next_steps": "Consider discussing these results with a qualified healthcare professional.",
    "disclaimer": "Educational information only. This application does not provide medical diagnosis or replace professional medical advice."
  }}
}}

MEDICAL REPORT TEXT:
\"\"\"{report_text}\"\"\"
"""
        try:
            response = self.model.generate_content(prompt)
            if response and response.text:
                return ValidationService.validate_and_normalize_ai_response(response.text, fallback_data)
        except Exception as e:
            logger.warning(f"Gemini API request failed, using offline NLP engine: {e}")

        return fallback_data

    def chat_about_report(self, report_context: Dict[str, Any], user_question: str, chat_history: list = None) -> str:
        """
        Contextual AI Chatbot regarding the specific medical report.
        """
        tests_summary = []
        for t in report_context.get("tests", []):
            tests_summary.append(f"- {t['test_name']}: {t['value']} {t['unit']} (Ref: {t['reference_range']}, Status: {t['status']}) - {t['simple_explanation']}")

        context_str = "\n".join(tests_summary)
        summary_info = report_context.get("summary", {}).get("overall_summary", "")

        if self.model:
            prompt = f"""
You are the MediLens AI Medical Assistant. You are answering a patient's question specifically about their uploaded medical report.

CONTEXT OF REPORT:
{context_str}

OVERALL REPORT SUMMARY:
{summary_info}

PATIENT QUESTION:
"{user_question}"

INSTRUCTIONS & BOUNDARIES:
- Answer clearly in simple, reassuring, educational language based on the report data.
- Do NOT diagnose any disease or claim medical certainty.
- Do NOT prescribe medications, vitamins, or dosages.
- Always encourage consulting their treating physician or healthcare provider.
- Keep the response concise, compassionate, and structured (bullet points if helpful).
"""
            try:
                response = self.model.generate_content(prompt)
                if response and response.text:
                    return ValidationService.sanitize_ai_chat_response(response.text)
            except Exception as e:
                logger.warning(f"Gemini chat failed, using local rule-based response: {e}")

        # Local offline Q&A fallback
        q_lower = user_question.lower()
        matched_tests = []
        for t in report_context.get("tests", []):
            t_name_lower = t["test_name"].lower()
            if any(word in q_lower for word in t_name_lower.split() if len(word) > 3):
                matched_tests.append(t)

        if matched_tests:
            ans_parts = []
            for mt in matched_tests:
                ans_parts.append(
                    f"**{mt['test_name']}**: Your value is **{mt['value']} {mt['unit']}** (Status: **{mt['status']}**, Reference Range: {mt['reference_range']}).\n"
                    f"{mt['simple_explanation']}"
                )
            return "\n\n".join(ans_parts) + "\n\n*Educational information only. Please discuss these values with your doctor.*"

        if "normal" in q_lower:
            normals = [t["test_name"] for t in report_context.get("tests", []) if t["status"] == "NORMAL"]
            return f"The normal results in your report are: {', '.join(normals) if normals else 'None'}.\n\n*Educational information only.*"

        if "abnormal" in q_lower or "high" in q_lower or "low" in q_lower or "outside" in q_lower:
            abnormals = [f"{t['test_name']} ({t['value']} {t['unit']} - {t['status']})" for t in report_context.get("tests", []) if t["status"] in ("LOW", "HIGH", "BORDERLINE")]
            return f"The parameters outside standard reference ranges are:\n" + "\n".join([f"• {a}" for a in abnormals]) + "\n\n*Consider discussing these findings with your healthcare professional.*"

        return (
            f"Based on your report, there are {report_context.get('metrics', {}).get('total_tests', 0)} tests analyzed. "
            f"{summary_info} If you have specific questions about individual tests (such as Hemoglobin or Glucose), feel free to ask!"
            "\n\n*(Educational information only. This application does not provide medical diagnosis or replace professional medical advice.)*"
        )
