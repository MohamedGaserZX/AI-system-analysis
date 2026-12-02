# NileCart Analytics — Automated AI Reporting & Decision Intelligence System

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Unified_Hub-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-Schema_Validation-E92063?style=for-the-badge&logo=pydantic&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Analytics_DB-003B57?style=for-the-badge&logo=sqlite&logoColor=white)

An end-to-end **Automated AI Reporting & Decision Intelligence System** engineered around one strict production rule: **Zero Numerical Hallucination**. 

Unlike standard LLM wrappers that risk rounding, miscalculating, or fabricating metrics, **NileCart Analytics** decouples deterministic mathematical computation from natural-language synthesis—auditing every AI-generated number against ground-truth SQLite records before executive delivery.

---

## System Architecture

![NileCart Analytics Architecture](assets/architecture.png)

### How It Works Under the Hood

1. **Deterministic Math Layer (`SQLite` + `Pandas`)**
   * All revenue figures, Week-over-Week (WoW) deltas, and root-cause anomalies (e.g., regional or category return-rate spikes) are computed strictly via SQL and Pandas. The LLM never performs arithmetic.
2. **Zero-Hallucination Guardrails & Self-Correction (`Pydantic` + Custom Fact-Checker)**
   * Every AI-generated executive report is validated against strict Pydantic schemas and audited by a deterministic numerical verifier.
   * If the model cites a single figure absent from the verified ground-truth payload, the guardrail blocks the output and triggers an **automated self-correction retry loop**.
3. **Stakeholder-Specific Decision Intelligence**
   * Tailors executive summaries, key risks, growth opportunities, and prioritized action tables specifically for:
     * **CEO** (Net revenue trajectory, strategic risks, and macro growth drivers)
     * **Operations Manager** (Return rate anomalies, fulfillment bottlenecks, and defect diagnostics)
     * **Marketing Lead** (Marketing spend efficiency, WoW order volume, and channel optimization)
4. **5-Stage Automated Pipeline & Email Briefings**
   * Orchestrates data extraction, narrative synthesis, guardrail auditing, fault isolation, production logging, and renders email-ready HTML briefings stamped with a **`GUARDRAIL VERIFIED`** badge.
5. **Unified 3-Tab Streamlit Hub & Automated Testing**
   * Combines interactive Plotly visualizations with on-demand AI chart explainers, audited persona reports, live HTML briefing previews, and telemetry logs—backed by a Python `unittest` suite.

---

## Project Structure

```text
nilecart-analytics/
├── assets/
│   └── architecture.png           # System architecture diagram
├── data/
│   └── nilecart_analytics.db      # Normalized SQLite database (orders, products, customers, returns)
├── src/
│   ├── analyze.py                 # Deterministic SQL & Pandas KPI calculation engine
│   ├── narratives.py              # Grounded weekly narrative & chart explanation generator
│   ├── schemas.py                 # Strict Pydantic data contracts for structured LLM outputs
│   ├── validator.py               # Numerical fact-checker & anti-hallucination guardrail
│   ├── executive_engine.py        # Persona-driven report engine with auto-retry loop
│   ├── report_renderer.py         # Email-ready HTML briefing generator
│   ├── pipeline.py                # 5-stage automated orchestrator & SMTP dispatcher
│   └── dashboard_app.py           # Unified 3-Tab Streamlit Decision Hub
├── tests/
│   └── test_guardrails.py         # Automated unit tests for guardrails & schema validation
├── .env.example                   # Environment variables template
├── .gitignore                     # Secret & artifact exclusions
└── requirements.txt               # Project dependencies
```

---

## Quickstart & Installation

### 1. Clone the Repository
```bash
git clone [https://github.com/](https://github.com/)<your-username>/<your-repo-name>.git
cd <your-repo-name>
```

### 2. Create a Virtual Environment & Install Dependencies
```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env` and add your API key:
```bash
cp .env.example .env
```
```env
OPENROUTER_API_KEY=your_openrouter_api_key_here

# Optional SMTP settings (leave blank to run safely in DRY-RUN mode)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASS=your_app_password
```

---

## Usage

### Run Automated Guardrail Unit Tests
Verify that the numerical fact-checker and Pydantic schemas catch fabricated numbers and invalid fields:
```bash
python -m unittest discover -s tests -v
```

### Run the Full Pipeline & Auto-Launch the Unified Dashboard
Executes all 5 reporting stages (analytics, narratives, guardrail auditing, HTML rendering, and email dispatch) and opens the Streamlit hub automatically:
```bash
python src/pipeline.py --dashboard
```

### Launch the Streamlit Hub Standalone
```bash
streamlit run src/dashboard_app.py
```

---

## Tech Stack

* **Language & Data:** Python 3.11+, SQLite, Pandas
* **AI & Validation:** OpenRouter API (Llama 3.3 70B), Pydantic
* **Visualization & UI:** Streamlit, Plotly
* **Automation & QA:** `unittest`, `smtplib` (SMTP), `logging`
