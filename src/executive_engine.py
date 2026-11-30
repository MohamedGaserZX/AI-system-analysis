import json
import os
import re
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
from analyze import build_analytics_context
from schemas import ExecutiveReport, PERSONA_GUIDELINES
from validator import validate_report_numbers

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
    timeout=45.0,
)
MODEL_ID = "meta-llama/llama-3.3-70b-instruct"
OUTPUT_DIR = Path("outputs")


def _clean_json_response(raw_text: str) -> str:
    """Strips markdown code fences if the LLM wraps JSON output."""
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def generate_executive_report(
    context_data: dict, persona: str = "CEO", max_retries: int = 3
) -> dict:
    """
    Generates a validated, Pydantic-structured Executive Report & Recommendations
    tailored to the requested stakeholder persona.
    """
    if persona not in PERSONA_GUIDELINES:
        raise ValueError(f"Unsupported persona '{persona}'. Choose from {list(PERSONA_GUIDELINES.keys())}")

    schema_json = json.dumps(ExecutiveReport.model_json_schema(), indent=2)

    system_instruction = f"""
    You are an AI Executive Reporting & Decision Intelligence Engine for NileCart.
    Target Stakeholder Persona: {persona}
    Persona Guidance: {PERSONA_GUIDELINES[persona]}

    STRICT GROUNDING & FORMATTING RULES:
    1. Output ONLY valid JSON matching this exact schema:
    {schema_json}
    2. Use ONLY exact numbers present in the input JSON. Copy numbers verbatim.
    3. NEVER perform arithmetic (no addition, subtraction, differences, or rounding like '1.27M').
    4. NEVER invent numeric targets or thresholds in recommendations (e.g., do not write 'reduce to 5%' if 5 is not in the input). Express expected impact qualitatively or using existing baseline metrics.
    5. Every recommendation must link a verified metric anomaly to a concrete business action.
    6. Set "target_persona" to "{persona}".
    """

    messages = [
        {"role": "system", "content": system_instruction},
        {"role": "user", "content": f"Verified Analytics Payload:\n{json.dumps(context_data, indent=2)}"},
    ]

    last_error = ""
    for attempt in range(1, max_retries + 1):
        try:
            response = client.chat.completions.create(
                model=MODEL_ID,
                messages=messages,
                temperature=0.0,
                max_tokens=4096,
                response_format={"type": "json_object"},
            )
            raw_content = response.choices[0].message.content
            cleaned_json = _clean_json_response(raw_content)

            # 1. Structural Validation via Pydantic
            report_obj = ExecutiveReport.model_validate_json(cleaned_json)

            # 2. Numerical Fact-Checking via Deterministic Guardrails
            is_valid, mismatched, checked_count = validate_report_numbers(report_obj, context_data)

            if is_valid:
                return {
                    "status": "VERIFIED",
                    "attempts": attempt,
                    "numbers_checked": checked_count,
                    "report": report_obj.model_dump(),
                }

            # If numbers mismatched, trigger self-correction retry
            last_error = f"Numerical mismatch detected: {mismatched} not found in ground truth."
            messages.append({"role": "assistant", "content": cleaned_json})
            messages.append({
                "role": "user",
                "content": (
                    f"GUARDRAIL ALERT: Your response cited numbers {mismatched} that do not exist in the input JSON. "
                    "Remove all calculated numbers or invented numeric targets, and regenerate the valid JSON using ONLY exact numbers from the Verified Analytics Payload."
                ),
            })

        except Exception as e:
            last_error = str(e)

    return {
        "status": "FAILED_VALIDATION",
        "attempts": max_retries,
        "error": last_error,
        "report": None,
    }


def export_reports(all_results: dict) -> tuple[Path, Path]:
    """Saves verified reports to both a clean Markdown file and a structured JSON file."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    md_path = OUTPUT_DIR / "week8_executive_reports.md"
    json_path = OUTPUT_DIR / "week8_executive_reports.json"

    # 1. Save full JSON payload
    json_path.write_text(json.dumps(all_results, indent=2), encoding="utf-8")

    # 2. Build clean, readable Markdown document
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "# NileCart — Weekly AI Executive Reports (Week 8 vs. Week 7)",
        f"*Generated automatically on {timestamp} | Model: `{MODEL_ID}`*\n",
        "---\n",
    ]

    for persona, res in all_results.items():
        lines.append(f"## {persona} Report")
        lines.append(
            f"**Validation Status:** `{res['status']}` | "
            f"**Attempts:** `{res['attempts']}` | "
            f"**Numbers Audited:** `{res.get('numbers_checked', 0)}`\n"
        )

        if res["status"] != "VERIFIED" or not res["report"]:
            lines.append(f"> **Error:** {res.get('error', 'Unknown validation failure')}\n\n---\n")
            continue

        rep = res["report"]
        lines.append("### Executive Summary")
        lines.append(f"{rep['executive_summary']}\n")

        lines.append("### Key Risks")
        for risk in rep["key_risks"]:
            lines.append(f"- {risk}")
        lines.append("")

        lines.append("### Growth Opportunities")
        for opp in rep["growth_opportunities"]:
            lines.append(f"- {opp}")
        lines.append("")

        lines.append("### Prioritized Action Recommendations")
        lines.append("| Priority | Issue | Root Cause | Recommended Action | Expected Impact |")
        lines.append("| :--- | :--- | :--- | :--- | :--- |")
        for rec in rep["recommendations"]:
            lines.append(
                f"| **{rec['priority']}** | {rec['issue']} | {rec['root_cause']} | "
                f"{rec['recommended_action']} | {rec['expected_impact']} |"
            )
        lines.append("\n---\n")

    md_path.write_text("\n".join(lines), encoding="utf-8")
    return md_path, json_path


if __name__ == "__main__":
    context = build_analytics_context()
    personas = ["CEO", "Operations Manager", "Marketing Lead"]
    all_reports = {}

    for role in personas:
        print(f"Generating & auditing report for: {role}...")
        result = generate_executive_report(context, persona=role)
        all_reports[role] = result
        print(
            f"  -> Status: {result['status']} "
            f"(Attempts: {result['attempts']}, Numbers Checked: {result.get('numbers_checked', 0)})"
        )

    md_file, json_file = export_reports(all_reports)
    print("\nDone! Reports exported successfully:")
    print(f"  - Markdown Report : {md_file}")
    print(f"  - JSON Archive    : {json_file}")