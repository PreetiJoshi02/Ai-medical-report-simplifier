import os
import io
from datetime import datetime
from typing import Dict, Any

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, KeepTogether
)


class PDFReportService:
    """Service to generate professional, clinical-grade medical summary PDF reports."""

    @classmethod
    def generate_report_pdf(cls, report_data: Dict[str, Any]) -> io.BytesIO:
        """
        Generate a downloadable PDF in memory.
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )

        styles = getSampleStyleSheet()

        # Custom Palette
        primary_color = colors.HexColor("#0f766e")     # Teal 700
        secondary_color = colors.HexColor("#0369a1")   # Sky 700
        dark_text = colors.HexColor("#1e293b")         # Slate 800
        light_bg = colors.HexColor("#f8fafc")          # Slate 50
        border_color = colors.HexColor("#cbd5e1")      # Slate 300
        accent_red = colors.HexColor("#dc2626")        # Red 600
        accent_green = colors.HexColor("#16a34a")      # Green 600
        accent_amber = colors.HexColor("#d97706")      # Amber 600
        accent_blue = colors.HexColor("#2563eb")       # Blue 600

        # Custom Paragraph Styles
        title_style = ParagraphStyle(
            'DocTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=20,
            leading=24,
            textColor=primary_color,
            spaceAfter=2
        )
        tagline_style = ParagraphStyle(
            'DocTagline',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            textColor=colors.HexColor("#64748b"),
            spaceAfter=10
        )
        section_heading = ParagraphStyle(
            'SectionHead',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=13,
            leading=16,
            textColor=secondary_color,
            spaceBefore=12,
            spaceAfter=6
        )
        body_style = ParagraphStyle(
            'DocBody',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9,
            leading=13,
            textColor=dark_text
        )
        body_bold = ParagraphStyle(
            'DocBodyBold',
            parent=body_style,
            fontName='Helvetica-Bold'
        )
        disclaimer_style = ParagraphStyle(
            'DisclaimerText',
            parent=styles['Normal'],
            fontName='Helvetica-Oblique',
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#991b1b")
        )

        elements = []

        # 1. Header Banner
        header_data = [
            [
                Paragraph("<b>MEDILENS AI</b><br/><font size=9 color='#64748b'>AI-Powered Medical Report Understanding Platform</font>", title_style),
                Paragraph(f"<b>Report Date:</b> {datetime.now().strftime('%d-%b-%Y %H:%M')}<br/><b>Document Type:</b> Simplified Analysis", body_style)
            ]
        ]
        header_table = Table(header_data, colWidths=[330, 210])
        header_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ]))
        elements.append(header_table)
        elements.append(Spacer(1, 8))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=primary_color, spaceAfter=10))

        # 2. Prominent Disclaimer Callout Box
        disclaimer_text = (
            "<b>IMPORTANT MEDICAL DISCLAIMER:</b> Educational information only. "
            "MediLens AI does not provide medical diagnosis, treatment recommendations, or replace professional medical advice. "
            "Always consult a qualified healthcare provider for clinical evaluation."
        )
        disclaimer_table = Table([[Paragraph(disclaimer_text, disclaimer_style)]], colWidths=[540])
        disclaimer_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#fef2f2")),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#fca5a5")),
            ('PADDING', (0, 0), (-1, -1), 6),
        ]))
        elements.append(disclaimer_table)
        elements.append(Spacer(1, 10))

        # 3. Patient Info & Metrics Bar
        p_info = report_data.get("patient_info", {})
        metrics = report_data.get("metrics", {})

        info_data = [
            [
                Paragraph(f"<b>Patient:</b> {p_info.get('name', 'Patient')}", body_style),
                Paragraph(f"<b>Age:</b> {p_info.get('age', 'N/A')}", body_style),
                Paragraph(f"<b>Gender:</b> {p_info.get('gender', 'N/A')}", body_style),
                Paragraph(f"<b>Total Tests:</b> {metrics.get('total_tests', 0)}", body_style)
            ],
            [
                Paragraph(f"<b>Normal:</b> <font color='#16a34a'>{metrics.get('normal', 0)}</font>", body_style),
                Paragraph(f"<b>Borderline:</b> <font color='#d97706'>{metrics.get('borderline', 0)}</font>", body_style),
                Paragraph(f"<b>Low:</b> <font color='#2563eb'>{metrics.get('low', 0)}</font>", body_style),
                Paragraph(f"<b>High:</b> <font color='#dc2626'>{metrics.get('high', 0)}</font>", body_style)
            ]
        ]
        info_table = Table(info_data, colWidths=[135, 135, 135, 135])
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), light_bg),
            ('BOX', (0, 0), (-1, -1), 0.5, border_color),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, border_color),
            ('PADDING', (0, 0), (-1, -1), 5),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        elements.append(info_table)
        elements.append(Spacer(1, 12))

        # 4. Overall Summary Section
        summary = report_data.get("summary", {})
        elements.append(Paragraph("AI Executive Summary", section_heading))
        elements.append(Paragraph(summary.get("overall_summary", "Report analyzed successfully."), body_style))
        elements.append(Spacer(1, 8))

        # 5. Extracted Test Parameters Table
        elements.append(Paragraph("Extracted Test Results & Status", section_heading))

        table_rows = [
            [
                Paragraph("<b>Test Name</b>", body_bold),
                Paragraph("<b>Result</b>", body_bold),
                Paragraph("<b>Reference Range</b>", body_bold),
                Paragraph("<b>Status</b>", body_bold),
                Paragraph("<b>Educational Meaning</b>", body_bold)
            ]
        ]

        tests = report_data.get("tests", [])
        for t in tests:
            status = t.get("status", "UNKNOWN")
            status_color = "#64748b"
            if status == "NORMAL":
                status_color = "#16a34a"
            elif status == "BORDERLINE":
                status_color = "#d97706"
            elif status == "HIGH":
                status_color = "#dc2626"
            elif status == "LOW":
                status_color = "#2563eb"

            status_p = Paragraph(f"<b><font color='{status_color}'>{status}</font></b>", body_style)
            test_p = Paragraph(f"<b>{t.get('test_name', '')}</b>", body_style)
            val_p = Paragraph(f"{t.get('value', '')} {t.get('unit', '')}", body_style)
            ref_p = Paragraph(f"{t.get('reference_range', 'N/A')}", body_style)
            exp_p = Paragraph(f"{t.get('simple_explanation', '')}", body_style)

            table_rows.append([test_p, val_p, ref_p, status_p, exp_p])

        tests_table = Table(table_rows, colWidths=[120, 65, 100, 75, 180])
        tests_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0f766e")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('GRID', (0, 0), (-1, -1), 0.5, border_color),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, light_bg]),
            ('PADDING', (0, 0), (-1, -1), 4.5),
        ]))
        # Style table headers specifically
        for col_idx in range(5):
            tests_table.setStyle(TableStyle([
                ('TEXTCOLOR', (col_idx, 0), (col_idx, 0), colors.white)
            ]))
        elements.append(tests_table)
        elements.append(Spacer(1, 14))

        # 6. Next Steps & Safe Recommendations
        next_steps = summary.get("suggested_next_steps", "Consider discussing these results with a qualified healthcare professional.")
        elements.append(KeepTogether([
            Paragraph("Suggested Next Steps", section_heading),
            Paragraph(f"• {next_steps}", body_style),
            Paragraph("• Bring a physical or digital copy of this report and the original laboratory results to your appointment.", body_style),
            Paragraph("• Write down any questions or symptoms you are experiencing to discuss with your doctor.", body_style),
            Spacer(1, 12),
            HRFlowable(width="100%", thickness=0.5, color=border_color, spaceAfter=8),
            Paragraph(
                "<font size=7 color='#94a3b8'>Generated by MediLens AI • Built for educational literacy • Keep this report secure</font>",
                ParagraphStyle('Foot', parent=styles['Normal'], alignment=1)
            )
        ]))

        doc.build(elements)
        buffer.seek(0)
        return buffer
