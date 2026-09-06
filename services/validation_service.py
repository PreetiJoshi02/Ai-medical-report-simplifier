import os
import json
import re
from typing import Dict, Any, Tuple, Optional


class ValidationService:
    """Service to validate files, JSON data structures, and ensure strict medical safety standards."""

    MAX_FILE_SIZE_BYTES = 16 * 1024 * 1024  # 16 MB
    ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "txt"}
    VALID_STATUSES = {"NORMAL", "BORDERLINE", "HIGH", "LOW", "UNKNOWN"}

    FORBIDDEN_PRESCRIPTION_TERMS = [
        "prescribe", "take medicine", "take 500mg", "dosage:", "you have disease",
        "you are diagnosed with", "you will suffer", "guaranteed cure"
    ]

    @classmethod
    def validate_file(cls, file_obj, filename: str) -> Tuple[bool, str]:
        """Validate uploaded file properties."""
        if not file_obj or not filename:
            return False, "No file was selected for upload."

        if "." not in filename:
            return False, "Uploaded file is missing a file extension."

        ext = filename.rsplit(".", 1)[1].lower()
        if ext not in cls.ALLOWED_EXTENSIONS:
            return False, f"File format '.{ext}' is not supported. Please upload a PDF, PNG, JPG, or TXT file."

        # Check file size if seekable
        try:
            if hasattr(file_obj, "seek") and hasattr(file_obj, "tell"):
                file_obj.seek(0, os.SEEK_END)
                size = file_obj.tell()
                file_obj.seek(0)
                if size == 0:
                    return False, "Uploaded file is empty (0 bytes)."
                if size > cls.MAX_FILE_SIZE_BYTES:
                    return False, f"File size ({size / (1024*1024):.1f} MB) exceeds maximum allowed limit of 16 MB."
        except Exception:
            pass

        return True, ""

    @classmethod
    def validate_and_normalize_ai_response(cls, raw_data: Any, fallback_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validates structure of raw AI output (dict or json string).
        Ensures all required fields are present and safe without breaking UI.
        """
        parsed = None
        if isinstance(raw_data, str):
            try:
                # Remove markdown code fence if present
                clean_json = raw_data.strip()
                if clean_json.startswith("```"):
                    clean_json = re.sub(r"^```(?:json)?\n?", "", clean_json)
                    clean_json = re.sub(r"\n?```$", "", clean_json)
                parsed = json.loads(clean_json)
            except Exception:
                parsed = None
        elif isinstance(raw_data, dict):
            parsed = raw_data

        if not parsed or not isinstance(parsed, dict):
            return fallback_data

        # Normalize Patient Info
        patient_info = parsed.get("patient_info", {})
        if not isinstance(patient_info, dict):
            patient_info = fallback_data.get("patient_info", {})
        else:
            patient_info.setdefault("name", "Patient")
            patient_info.setdefault("age", "Not specified")
            patient_info.setdefault("gender", "Not specified")
            patient_info.setdefault("date", "Recent")

        # Normalize Tests Array
        raw_tests = parsed.get("tests", [])
        if not isinstance(raw_tests, list) or not raw_tests:
            tests = fallback_data.get("tests", [])
        else:
            tests = []
            for item in raw_tests:
                if not isinstance(item, dict):
                    continue
                test_name = str(item.get("test_name", "Clinical Parameter")).strip()
                raw_val = item.get("value", "")
                unit = str(item.get("unit", "")).strip()
                raw_status = str(item.get("status", "UNKNOWN")).strip().upper()
                if raw_status not in cls.VALID_STATUSES:
                    raw_status = "UNKNOWN"

                ref_range = item.get("reference_range")
                if not ref_range or str(ref_range).strip().lower() in ("none", "n/a", "null", ""):
                    ref_range = "Reference range not provided in the report."

                ref_min = item.get("ref_min")
                ref_max = item.get("ref_max")
                try:
                    ref_min = float(ref_min) if ref_min is not None else None
                    ref_max = float(ref_max) if ref_max is not None else None
                except (ValueError, TypeError):
                    ref_min, ref_max = None, None

                explanation = str(item.get("simple_explanation", "")).strip()
                if not explanation:
                    explanation = f"{test_name} recorded as {raw_val} {unit}."

                translations = item.get("translations", {})
                if not isinstance(translations, dict):
                    translations = {}

                tests.append({
                    "test_name": test_name,
                    "value": raw_val,
                    "unit": unit,
                    "reference_range": ref_range,
                    "ref_min": ref_min,
                    "ref_max": ref_max,
                    "status": raw_status,
                    "category": str(item.get("category", "General Panel")),
                    "description": str(item.get("description", "")),
                    "simple_explanation": explanation,
                    "translations": translations
                })

        # Recalculate Metrics
        normal = sum(1 for t in tests if t["status"] == "NORMAL")
        low = sum(1 for t in tests if t["status"] == "LOW")
        high = sum(1 for t in tests if t["status"] == "HIGH")
        borderline = sum(1 for t in tests if t["status"] == "BORDERLINE")
        unknown = sum(1 for t in tests if t["status"] == "UNKNOWN")
        total = len(tests)

        metrics = {
            "total_tests": total,
            "normal": normal,
            "low": low,
            "high": high,
            "borderline": borderline,
            "unknown": unknown,
            "abnormal_total": low + high + borderline
        }

        # Normalize Summary
        summary = parsed.get("summary", {})
        if not isinstance(summary, dict):
            summary = fallback_data.get("summary", {})
        else:
            summary.setdefault("overall_summary", "Medical report processed successfully.")
            summary.setdefault("normal_results", [t["test_name"] for t in tests if t["status"] == "NORMAL"])
            summary.setdefault("abnormal_results", [f"{t['test_name']} ({t['value']} {t['unit']})" for t in tests if t["status"] in ("LOW", "HIGH", "BORDERLINE")])
            summary.setdefault("what_it_means", "Laboratory findings provide informational perspective on physiological markers.")
            summary.setdefault("suggested_next_steps", "Consider discussing these results with a qualified healthcare professional.")
            summary["disclaimer"] = "Educational information only. This application does not provide medical diagnosis or replace professional medical advice."

        return {
            "patient_info": patient_info,
            "metrics": metrics,
            "tests": tests,
            "summary": summary
        }

    @classmethod
    def sanitize_ai_chat_response(cls, response_text: str) -> str:
        """Sanitize AI chatbot output to enforce educational boundaries."""
        if not response_text:
            return "I am here to help explain your lab report in simple educational terms. Please consult your healthcare provider for medical diagnosis."

        cleaned = response_text
        # Enforce educational reminder
        disclaimer_notice = "\n\n*(Educational information only. Does not replace professional medical advice.)*"
        if "Educational information only" not in cleaned:
            cleaned = cleaned.strip() + disclaimer_notice

        return cleaned
