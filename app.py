import os
import io
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, send_file
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import modular services
from services.ocr_service import OCRService
from services.nlp_engine import NLPEngine
from services.ai_service import AIService
from services.validation_service import ValidationService
from services.history_service import HistoryService
from services.pdf_service import PDFReportService

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "medilens-ai-secure-secret-key-2026")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB

# Initialize services
nlp_engine = NLPEngine()
ai_service = AIService(nlp_engine=nlp_engine)
history_service = HistoryService()


@app.context_processor
def inject_global_vars():
    return {
        "current_year": 2026,
        "app_name": "MediLens AI"
    }


# ==========================================
# PAGE ROUTES
# ==========================================

@app.route("/")
def home():
    """Landing Page with Hero, Features, and Demo Cases."""
    reports = history_service.list_reports()
    return render_template("index.html", recent_reports=reports[:3])


@app.route("/upload")
def upload_page():
    """File and Text Upload Page."""
    return render_template("upload.html")


@app.route("/dashboard/<report_id>")
def view_dashboard(report_id):
    """Interactive Report Analysis Dashboard."""
    report = history_service.get_report(report_id)
    if not report:
        flash("The requested medical report could not be found or has expired.", "warning")
        return redirect(url_for("upload_page"))
    return render_template("dashboard.html", report=report)


@app.route("/compare")
def compare_page():
    """Report Comparison View."""
    rep1_id = request.args.get("rep1", "")
    rep2_id = request.args.get("rep2", "")
    available_reports = history_service.list_reports()

    # Default to first two reports if not specified and available
    if not rep1_id and not rep2_id and len(available_reports) >= 2:
        rep1_id = available_reports[0]["id"]
        rep2_id = available_reports[1]["id"]

    comparison_data = None
    if rep1_id and rep2_id:
        comparison_data = history_service.compare_reports(rep1_id, rep2_id)

    return render_template(
        "compare.html",
        available_reports=available_reports,
        selected_rep1_id=rep1_id,
        selected_rep2_id=rep2_id,
        comparison_data=comparison_data
    )


@app.route("/history")
def history_page():
    """Report History & Management."""
    reports = history_service.list_reports()
    return render_template("history.html", reports=reports)


@app.route("/about")
def about_page():
    """About, Privacy Policy, and Medical Disclaimer."""
    return render_template("about.html")


@app.route("/sample/<sample_id>")
def sample_report(sample_id):
    """Load pre-seeded demo sample reports."""
    reports = history_service.list_reports()
    if sample_id == "sample_1" and len(reports) >= 1:
        # Sample 1 is the baseline
        return redirect(url_for("view_dashboard", report_id=reports[0]["id"]))
    elif sample_id == "sample_2" and len(reports) >= 2:
        # Sample 2 is the followup
        return redirect(url_for("view_dashboard", report_id=reports[1]["id"]))

    if reports:
        return redirect(url_for("view_dashboard", report_id=reports[0]["id"]))
    flash("Demo samples are being initialized.", "info")
    return redirect(url_for("home"))


# ==========================================
# REST API ROUTES
# ==========================================

@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    """
    Analyzes an uploaded medical document (PDF/Image) or direct text.
    Extracts text, runs AI analysis, saves to history, and returns JSON.
    """
    try:
        report_text = ""
        filename = "pasted_report.txt"
        source_type = "Direct Text Input"

        if "file" in request.files:
            file = request.files["file"]
            if file and file.filename:
                is_valid, val_err = ValidationService.validate_file(file.stream, file.filename)
                if not is_valid:
                    return jsonify({"success": False, "error": val_err}), 400

                filename = file.filename
                success, extracted_text, detected_type = OCRService.extract_text(file.stream, file.filename)
                if not success:
                    return jsonify({"success": False, "error": extracted_text}), 422

                report_text = extracted_text
                source_type = detected_type or "Uploaded File"

        elif "report_text" in request.form:
            raw_text = request.form.get("report_text", "").strip()
            if not raw_text:
                return jsonify({"success": False, "error": "Please provide medical report text to analyze."}), 400
            report_text = OCRService.clean_text(raw_text)

        elif request.is_json:
            json_body = request.get_json() or {}
            raw_text = json_body.get("report_text", "").strip()
            if not raw_text:
                return jsonify({"success": False, "error": "Please provide medical report text to analyze."}), 400
            report_text = OCRService.clean_text(raw_text)

        else:
            return jsonify({"success": False, "error": "No file or text payload provided."}), 400

        if not report_text or len(report_text) < 5:
            return jsonify({"success": False, "error": "The document does not contain readable clinical information. Please check the file and try again."}), 422

        # Run AI & NLP extraction
        analysis_result = ai_service.analyze_report(report_text)

        # Save to History
        report_id = history_service.save_report(
            report_data=analysis_result,
            source_type=source_type,
            filename=filename
        )

        return jsonify({
            "success": True,
            "report_id": report_id,
            "data": analysis_result
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": "Unable to analyze this report. Please check that the document is readable and try again."
        }), 500


@app.route("/api/chat", methods=["POST"])
def api_chat():
    """
    Contextual Q&A on a specific analyzed report.
    """
    try:
        data = request.get_json() or {}
        report_id = data.get("report_id")
        question = data.get("question", "").strip()
        history = data.get("history", [])

        if not report_id or not question:
            return jsonify({"success": False, "error": "Report ID and question are required."}), 400

        report = history_service.get_report(report_id)
        if not report:
            return jsonify({"success": False, "error": "Report not found."}), 404

        answer = ai_service.chat_about_report(
            report_context=report,
            user_question=question,
            chat_history=history
        )

        return jsonify({
            "success": True,
            "answer": answer
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": "Failed to process chat response. Please try again."
        }), 500


@app.route("/download-pdf/<report_id>")
def download_report_pdf(report_id):
    """Generate and return a clinical-grade summary PDF for download."""
    report = history_service.get_report(report_id)
    if not report:
        flash("Report not found for download.", "error")
        return redirect(url_for("history_page"))

    try:
        pdf_buffer = PDFReportService.generate_report_pdf(report)
        patient_slug = report.get("patient_info", {}).get("name", "patient").lower().replace(" ", "_")
        filename = f"medilens_summary_{patient_slug}_{report_id}.pdf"

        return send_file(
            pdf_buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        flash(f"Error generating PDF document: {str(e)}", "error")
        return redirect(url_for("view_dashboard", report_id=report_id))


@app.route("/history/delete/<report_id>", methods=["POST"])
def delete_report_route(report_id):
    """Delete report from history."""
    success = history_service.delete_report(report_id)
    if success:
        flash("Report successfully deleted from history.", "success")
    else:
        flash("Report could not be deleted.", "error")
    return redirect(url_for("history_page"))


# ==========================================
# ERROR HANDLERS (Safe, No Stack Traces)
# ==========================================

@app.errorhandler(404)
def not_found_error(error):
    return render_template("index.html"), 404


@app.errorhandler(413)
def file_too_large_error(error):
    return jsonify({"success": False, "error": "File size exceeds 16MB maximum limit."}), 413


@app.errorhandler(500)
def internal_server_error(error):
    return jsonify({"success": False, "error": "Internal server error occurred. Please try again."}), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)