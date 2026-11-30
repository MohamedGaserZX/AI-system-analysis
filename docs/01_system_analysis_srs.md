# System Analysis & Architecture: Automated AI Reporting System
**Project:** NileCart Weekly Executive Intelligence System  
**Role:** AI System Analyst & Architect  

---

## 1. Problem Statement & Business Objective
Traditional BI dashboards answer *"What happened?"* through static charts, leaving executives and managers to manually investigate *"Why did it happen?"* and *"What action should we take?"*.

**Objective:** Design and build an end-to-end automated AI reporting pipeline that ingests weekly e-commerce data, detects statistical anomalies, generates accurate natural-language narratives, provides persona-tailored recommendations, and validates all numerical outputs against ground-truth data before delivery.

---

## 2. Stakeholder & Persona Analysis
A single generic report fails to serve different organizational levels. Our system adapts its output based on the target persona:

| Stakeholder Persona | Primary Goal | Required Granularity | Tone & Format |
| :--- | :--- | :--- | :--- |
| **CEO / Executive** | High-level business health, major risks, and growth opportunities | Company-wide KPIs & Top 3 strategic drivers | Concise (5-line summary), strategic, action-oriented |
| **Operations Manager** | Supply chain efficiency, fulfillment bottlenecks, and return spikes | Region-level & Category-level operational anomalies | Detailed, diagnostic, root-cause focused |
| **Marketing Lead** | Campaign efficiency, ROAS optimization, and budget reallocation | Channel-level spend vs. conversion performance | Analytical, metric-heavy, tactical recommendations |

---

## 3. Architectural Design Decision: Code vs. LLM
The core principle of reliable AI System Analysis is **separating deterministic computation from generative reasoning**.

| Task | Responsible Layer | Why? |
| :--- | :--- | :--- |
| Data aggregation, WoW growth %, ROAS, Return Rate | **Deterministic Code (SQL / Python)** | LLMs are probabilistic and prone to arithmetic hallucinations. |
| Anomaly thresholding (e.g., Return rate > 15%) | **Deterministic Rules (Python)** | Ensures consistent, auditable business logic across runs. |
| Translating metrics into human-readable stories | **Generative AI (LLM)** | Excels at synthesis, context framing, and business communication. |
| Root-cause hypothesis & prescriptive actions | **Generative AI (LLM + Context)** | Connects multi-dimensional signals into actionable next steps. |
| Verifying numbers in the final text | **Deterministic Guardrails (Python)** | Guarantees 100% numerical accuracy before executive delivery. |

---

## 4. Functional & Non-Functional Requirements

### Functional Requirements (FR)
* **FR-1 (Data Ingestion):** Extract current week (Week 8) and previous week (Week 7) metrics from `nilecart_analytics.db`.
* **FR-2 (Driver Analysis):** Automatically rank top positive and negative drivers across `Category`, `Region`, and `Channel`.
* **FR-3 (AI Narratives & Dashboard Explanations):** Generate concise explanations for KPI movements and on-demand chart breakdowns.
* **FR-4 (Prescriptive Recommendations):** Output structured recommendations (`Issue`, `Root Cause`, `Action`, `Priority`, `Expected Impact`).
* **FR-5 (Automated Pipeline & Delivery):** Run on a scheduled trigger and export a formatted HTML executive report.

### Non-Functional Requirements (NFR)
* **NFR-1 (Zero Numerical Hallucination):** 100% of numbers cited in AI narratives must match SQL ground-truth values.
* **NFR-2 (Structured Output Reliability):** All LLM responses must strictly adhere to a predefined JSON/Pydantic schema.
* **NFR-3 (Latency):** End-to-end report generation must complete in under 15 seconds.
* **NFR-4 (Cost Efficiency):** Pre-aggregate data in Python to keep LLM input tokens under 2,500 tokens per run (~$0.01/report).
* **NFR-5 (Data Privacy):** No PII (customer names, emails, or raw transaction rows) is sent to external LLM APIs—only aggregated metrics.

---

## 5. System Architecture Diagram

```mermaid
flowchart LR
    DB[(SQLite DB\nnilecart_analytics.db)] --> EXT[1. Data Extractor\nSQL Queries]
    EXT --> MET[2. Deterministic Engine\nPandas KPIs & Anomalies]
    MET --> CTX[3. Context Builder\nAggregated JSON Payload]
    CTX --> LLM[4. AI Reasoning Layer\nNarratives & Recommendations]
    LLM --> VAL{5. Guardrails\nFact-Checker}
    VAL -->|Pass| DEL[6. Delivery Layer\nStreamlit UI & HTML Email]
    VAL -->|Number Mismatch| LLM
```