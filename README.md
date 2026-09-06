# 🩺 MediLens AI — AI-Powered Medical Report Understanding Platform

<p align="center">
  <img src="static/images/logo.svg" alt="MediLens AI Logo" width="90" height="90">
</p>

<p align="center">
  <strong>"Understand Your Medical Report, Simply."</strong><br>
  <em>Transforming complex clinical diagnostic lab reports into patient-friendly, visual, and actionable educational insights.</em>
</p>

<p align="center">
  <a href="#features">Features</a> •
  <a href="#architecture">Architecture</a> •
  <a href="#tech-stack">Tech Stack</a> •
  <a href="#installation--quickstart">Quickstart</a> •
  <a href="#api-reference">API Reference</a> •
  <a href="#safety--medical-disclaimer">Medical Disclaimer</a>
</p>

---

> [!IMPORTANT]
> **Educational & Informational Purpose Only:**  
> MediLens AI is engineered strictly to foster healthcare literacy and patient empowerment. It **does not** provide medical diagnosis, prescribe treatments, or replace the clinical judgment of a licensed healthcare provider.

---

## 🌟 Overview

Laboratory and diagnostic reports are packed with dense clinical jargon, confusing abbreviations (such as *eGFR*, *MCV*, *SGPT*), and intricate numerical reference thresholds. Patients frequently experience anxiety while attempting to decipher their lab values prior to physician appointments.

**MediLens AI** bridges this communication gap by extracting diagnostic test parameters from native PDFs, scanned images, and raw medical text. It categorizes parameters into intuitive status indicators (**NORMAL**, **BORDERLINE**, **HIGH**, **LOW**), displays dynamic reference range sliders, generates plain-language explanations in multiple languages (**English**, **Hindi**, **Kannada**), provides an interactive report assistant, and produces downloadable clinical summary PDFs.

---

## ✨ Key Features

- 📄 **Multi-Format Extraction (OCR & PDF)**: Native PDF parsing via `pypdf`, image and scanned document text extraction using Computer Vision OCR (`pytesseract`), with robust text cleaning.
- 🎯 **Visual Reference Range Gauges**: Horizontal interactive slider visualizers (`LOW |---▲---| HIGH`) illustrating exactly where a patient's numerical value falls relative to laboratory reference bounds.
- 📊 **Interactive Analytics Dashboard**: Summary metric counters and Chart.js distribution charts for instant status overviews.
- 🌐 **Multilingual Explanations**: Seamlessly switch educational summaries between **English**, **Hindi (हिंदी)**, and **Kannada (ಕನ್ನಡ)** while strictly keeping numerical values, test names, and units medically standard.
- 🤖 **Contextual AI Chatbot ("Ask About Your Report")**: An interactive assistant allowing patients to ask clarifying questions regarding out-of-range markers and prepare questions for their physician.
- ⚖️ **Side-by-Side Report Comparison**: Track changes across sequential visits (e.g., Baseline vs Follow-up) with neutral trend indicators (*Stable*, *Increased*, *Decreased*, *Returned to Standard Range*).
- 📥 **Downloadable Summary PDF**: Generates branded, clinical-grade summary PDF documents using ReportLab.
- 💾 **Local Report History & Instant Demo Samples**: SQLite persistence allowing users to save, review, compare, and delete past reports, alongside pre-seeded demo clinical cases (CBC, Metabolic Panel, Lipid Profile).
- ⚡ **Dual AI & Offline Engine**: Works 100% out of the box with zero external dependencies via the enhanced scikit-learn ML/NLP clinical rule engine, with optional Google Gemini API cloud integration.

---

## 🏗️ Architecture & Project Structure

```
Ai-medical-report-simplifier/
│
├── app.py                      # Flask core application & REST API routes
├── medical_dataset.csv         # Enriched medical dataset with clinical reference standards
├── requirements.txt            # Pinned project dependencies
├── .env.example                # Environment configuration template
├── .gitignore                  # Git ignore rules for secrets and databases
├── README.md                   # Project documentation
│
├── services/                   # Modular backend service layer
│   ├── __init__.py
│   ├── ocr_service.py          # PDF extraction, image OCR & text cleaning
│   ├── nlp_engine.py           # Offline ML/NLP engine (TF-IDF + KNN + clinical reference DB)
│   ├── ai_service.py           # Gemini AI cloud client with offline NLP fallback
│   ├── validation_service.py   # File validation, AI JSON verification, safety sanitization
│   ├── pdf_service.py          # ReportLab clinical-style PDF summary generator
│   └── history_service.py      # SQLite persistence for saved reports & comparison
│
├── templates/                  # Jinja2 HTML5 UI templates
│   ├── base.html               # Responsive navigation, healthcare theme & safety banner
│   ├── index.html              # Modern SaaS landing page & interactive demo showcases
│   ├── upload.html             # Drag-and-drop file upload & text paste interface
│   ├── dashboard.html          # Interactive analytics, range visualizer & chatbot UI
│   ├── compare.html            # Sequential report comparison view
│   ├── history.html            # Report history and deletion management
│   └── about.html              # Mission statement, privacy policy & medical disclaimer
│
├── static/                     # Frontend client assets
│   ├── css/
│   │   └── style.css           # Healthcare-tech styling (glassmorphism, status badges)
│   ├── js/
│   │   ├── app.js              # Global helper functions & toast notifications
│   │   ├── upload.js           # Drag-and-drop AJAX upload & validation
│   │   ├── dashboard.js        # Chart.js renderers, range gauge calculator & language switcher
│   │   └── chat.js             # Interactive "Ask About Your Report" AI Chatbot
│   └── images/
│       └── logo.svg            # MediLens AI modern SVG logo
│
├── data/                       # Local SQLite database storage
│   └── medilens.db             # Persistent reports database
│
└── tests/                      # Automated test suite
    └── test_app.py             # Unit tests for OCR, NLP, Validation, PDF, and Routes
```

---

## 💻 Tech Stack

- **Backend / Server**: Python 3.10+, Flask 3.x
- **AI & Machine Learning**: Google Gemini API (`google-generativeai`), scikit-learn (`TfidfVectorizer`, `KNeighborsClassifier`), Pandas
- **Document & Image Processing**: `pypdf`, `Pillow`, `pytesseract`, `reportlab`
- **Frontend / Client**: HTML5, CSS3, Modern JavaScript (ES6+), Bootstrap 5.3, Chart.js 4.4, Bootstrap Icons
- **Database**: SQLite3
- **Configuration & Security**: `python-dotenv`, CSRF & sanitization filters

---

## 🚀 Installation & Quickstart

### 1. Clone the Repository
```bash
git clone https://github.com/PreetiJoshi02/Ai-medical-report-simplifier.git
cd Ai-medical-report-simplifier
```

### 2. Set Up a Virtual Environment (Optional but recommended)
```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables (Optional)
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Edit `.env` to provide your Gemini API key (optional — if omitted, MediLens AI runs smoothly with the offline ML/NLP engine):
```env
GEMINI_API_KEY=your_gemini_api_key_here
FLASK_SECRET_KEY=a_secure_random_key_here
```

### 5. Run the Application
```bash
python app.py
```
Open your browser and navigate to: **`http://127.0.0.1:5000`**

---

## ☁️ Deploying to Vercel

MediLens AI is pre-configured for seamless **1-Click / Git Deployment on Vercel**:

1. Push your repository to GitHub (or use your existing fork/repo).
2. Go to [Vercel Dashboard](https://vercel.com/new) and click **"Add New Project"** -> **"Import Git Repository"**.
3. Select `Ai-medical-report-simplifier`.
4. **Configure Environment Variables** (under *Project Settings* -> *Environment Variables*):
   - `GEMINI_API_KEY`: *(Optional)* Your Google Gemini API Key.
   - `FLASK_SECRET_KEY`: A secure random string for sessions.
5. Click **"Deploy"**. Vercel will detect `vercel.json` and build the serverless functions automatically!

---

## 🧪 Running Automated Tests

Run the full unit test suite covering OCR, NLP parsing, classification, PDF generation, and REST routes:
```bash
python -m unittest tests/test_app.py -v
```

---

## 📡 API Reference

### `POST /api/analyze`
Processes an uploaded file (`file`) or raw text string (`report_text`).
- **Response**:
```json
{
  "success": true,
  "report_id": "a1b2c3d4",
  "data": {
    "patient_info": { "name": "Priya Verma", "age": "34 Years", "gender": "Female", "date": "15-Jan-2026" },
    "metrics": { "total_tests": 6, "normal": 4, "low": 1, "high": 1, "borderline": 0 },
    "tests": [
      {
        "test_name": "Hemoglobin (Hb)",
        "value": 10.4,
        "unit": "g/dL",
        "reference_range": "12.0 - 15.5 g/dL",
        "ref_min": 12.0,
        "ref_max": 15.5,
        "status": "LOW",
        "simple_explanation": "Your hemoglobin value is below standard reference range..."
      }
    ]
  }
}
```

### `POST /api/chat`
Contextual Q&A on a specific analyzed report.
- **Request Body**: `{ "report_id": "a1b2c3d4", "question": "What does my hemoglobin result mean?" }`
- **Response**: `{ "success": true, "answer": "..." }`

### `GET /download-pdf/<report_id>`
Generates and streams a downloadable, clinical-grade summary PDF report.

---

## 🔒 Privacy & Security

1. **Zero Secret Leaks**: API keys and secrets reside strictly in backend environment variables.
2. **In-Memory File Processing**: Uploaded documents are read in memory, sanitized, and not stored permanently.
3. **User-Controlled Data**: Past reports can be viewed, compared, and permanently deleted from local storage.
4. **Safe Error Handling**: Server errors never expose raw stack traces to client end-users.

---

## ⚠️ Safety & Medical Disclaimer

> **EDUCATIONAL USE ONLY:**  
> The summaries, charts, range indicators, and AI responses provided by MediLens AI are generated for general informational and educational purposes only. They are not intended as diagnostic criteria or treatment plans. Users must always seek the advice of a qualified physician or healthcare provider for medical evaluations, diagnosis, or changes to treatment.

---

## 👩‍💻 Author & Placement Portfolio

- **Developer**: Preeti Joshi
- **GitHub**: [@PreetiJoshi02](https://github.com/PreetiJoshi02)
- **Project**: MediLens AI — AI Medical Report Understanding Platform
