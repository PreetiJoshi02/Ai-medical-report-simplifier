import os
import re
import io
from typing import Tuple, Optional
from pypdf import PdfReader

try:
    from PIL import Image
    import pytesseract
    PYTESSERACT_AVAILABLE = True
except ImportError:
    PYTESSERACT_AVAILABLE = False


class OCRService:
    """Service to extract and clean text from PDFs, images, and raw text files."""

    ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "txt"}

    @staticmethod
    def allowed_file(filename: str) -> bool:
        """Check if file extension is supported."""
        if not filename or "." not in filename:
            return False
        ext = filename.rsplit(".", 1)[1].lower()
        return ext in OCRService.ALLOWED_EXTENSIONS

    @classmethod
    def extract_text(cls, file_stream_or_path, filename: str) -> Tuple[bool, str, Optional[str]]:
        """
        Extract text from file.
        Returns: (success: bool, extracted_text_or_error: str, detected_type: str)
        """
        if not filename:
            return False, "No filename provided.", None

        ext = filename.rsplit(".", 1)[1].lower() if "." in filename else ""
        if ext not in cls.ALLOWED_EXTENSIONS:
            return False, f"Unsupported file type (.{ext}). Please upload a PDF, PNG, JPG, or TXT file.", ext

        try:
            if ext == "pdf":
                text = cls._extract_from_pdf(file_stream_or_path)
                doc_type = "PDF Document"
            elif ext in {"png", "jpg", "jpeg"}:
                text = cls._extract_from_image(file_stream_or_path)
                doc_type = "Medical Image / Scan"
            elif ext == "txt":
                if hasattr(file_stream_or_path, "read"):
                    raw = file_stream_or_path.read()
                    text = raw.decode("utf-8", errors="ignore") if isinstance(raw, bytes) else str(raw)
                else:
                    with open(file_stream_or_path, "r", encoding="utf-8", errors="ignore") as f:
                        text = f.read()
                doc_type = "Plain Text Report"
            else:
                return False, f"Unsupported extension .{ext}", ext

            cleaned_text = cls.clean_text(text)
            if not cleaned_text.strip():
                return False, "Could not extract any readable text from the uploaded document. If it is a scanned image or protected PDF, ensure it is clear and legible.", doc_type

            return True, cleaned_text, doc_type

        except Exception as e:
            return False, f"Failed to extract document contents: {str(e)}", ext

    @classmethod
    def _extract_from_pdf(cls, file_source) -> str:
        """Extract text from PDF pages."""
        reader = PdfReader(file_source)
        extracted_pages = []
        for idx, page in enumerate(reader.pages):
            page_text = page.extract_text() or ""
            if page_text.strip():
                extracted_pages.append(page_text)

        full_text = "\n".join(extracted_pages)
        if not full_text.strip() and PYTESSERACT_AVAILABLE:
            # Scanned PDF without text layer: try image extraction if available
            try:
                # If images are embedded
                image_texts = []
                for page in reader.pages:
                    for img_obj in page.images:
                        image = Image.open(io.BytesIO(img_obj.data))
                        img_text = pytesseract.image_to_string(image)
                        if img_text.strip():
                            image_texts.append(img_text)
                if image_texts:
                    full_text = "\n".join(image_texts)
            except Exception:
                pass

        return full_text

    @classmethod
    def _extract_from_image(cls, file_source) -> str:
        """Extract text from image using Tesseract OCR if available."""
        if not PYTESSERACT_AVAILABLE:
            return ""

        if isinstance(file_source, (str, bytes, os.PathLike)):
            image = Image.open(file_source)
        else:
            image = Image.open(file_source)

        # Convert to RGB if needed
        if image.mode not in ("L", "RGB"):
            image = image.convert("RGB")

        try:
            return pytesseract.image_to_string(image)
        except Exception as ocr_err:
            # If tesseract binary is not installed in OS PATH, handle gracefully
            return f"[OCR Note: OCR engine unavailable: {str(ocr_err)}]"

    @staticmethod
    def clean_text(raw_text: str) -> str:
        """Clean OCR and extracted text artifacts."""
        if not raw_text:
            return ""
        # Remove null bytes and non-printable control characters (except newline/tab)
        cleaned = re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]", "", raw_text)
        # Normalize multiple carriage returns
        cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")
        # Normalize excessive spaces while keeping indentation
        cleaned = re.sub(r"[ \t]+", " ", cleaned)
        # Normalize excessive newlines (max 2 consecutive)
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
        return cleaned.strip()
