import argparse
import logging
import os
import smtplib
import subprocess
import sys
import time
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from dotenv import load_dotenv

from analyze import build_analytics_context
from narratives import generate_weekly_narrative
from executive_engine import generate_executive_report, export_reports
from report_renderer import render_executive_html, save_html_briefing

load_dotenv()

# Configure Production Logging (File + Console)
LOG_DIR = Path("logs")
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler(LOG_DIR / "pipeline.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("NileCartPipeline")

STAKEHOLDER_DIRECTORY = {
    "CEO": "medo.gasir@gmail.com",
    "Operations Manager": "medo.gasir@gmail.com",
    "Marketing Lead": "medo.gasir@gmail.com",
}


def dispatch_email_briefing(recipient: str, persona: str, html_body: str) -> bool:
    """
    Sends HTML briefing via SMTP if credentials are configured in .env;
    otherwise simulates delivery safely in DRY-RUN mode for local testing/demos.
    """
    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")

    subject = f"[NileCart Intelligence] Weekly {persona} Briefing — Week 8"

    if not all([smtp_host, smtp_user, smtp_pass]):
        logger.info(f"[DRY-RUN DISPATCH] Simulated email to '{recipient}' | Subject: '{subject}'")
        return True

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = smtp_user
        msg["To"] = recipient
        msg.attach(MIMEText(html_body, "html", "utf-8"))

        with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.sendmail(smtp_user, [recipient], msg.as_string())

        logger.info(f"[SMTP DISPATCHED] Email successfully delivered to '{recipient}'")
        return True
    except Exception as e:
        logger.error(f"[SMTP ERROR] Failed to deliver email to '{recipient}': {e}")
        return False


def run_reporting_pipeline(personas: list[str]) -> dict:
    """Executes the end-to-end automated AI reporting pipeline."""
    start_time = time.time()
    logger.info("=" * 65)
    logger.info("STARTING NILECART AUTOMATED AI REPORTING PIPELINE")
    logger.info("=" * 65)

    # STAGE 1: Deterministic Data Extraction & Analytics
    logger.info("[STAGE 1/5] Running deterministic SQL/Pandas analytics...")
    context = build_analytics_context()
    kpis = context["overall_kpis"]
    logger.info(
        f"[STAGE 1 COMPLETE] Net Revenue W8: {kpis['net_revenue_w8']:,.0f} EGP "
        f"({kpis['net_revenue_wow_pct']}% WoW) | Return Rate: {kpis['return_rate_w8_pct']}%"
    )

    # STAGE 2: Weekly Executive Narrative
    logger.info("[STAGE 2/5] Generating grounded weekly AI narrative...")
    weekly_narrative = generate_weekly_narrative(context)
    logger.info("[STAGE 2 COMPLETE] Weekly AI narrative synthesized.")

    # STAGE 3 & 4: Persona Reports, Guardrail Auditing & HTML Rendering
    logger.info(f"[STAGE 3/5] Generating & auditing reports for personas: {personas}")
    all_results = {}
    delivered_count = 0

    for persona in personas:
        logger.info(f"  -> Processing persona: {persona}...")
        res = generate_executive_report(context, persona=persona, max_retries=3)
        all_results[persona] = res

        if res["status"] != "VERIFIED" or not res["report"]:
            logger.warning(
                f"  -> [BLOCKED BY GUARDRAIL] Report for '{persona}' failed validation "
                f"after {res['attempts']} attempts. Skipping dispatch."
            )
            continue

        logger.info(
            f"  -> [VERIFIED] '{persona}' passed guardrail check "
            f"({res['numbers_checked']} numbers audited in {res['attempts']} attempt(s))."
        )

        # Render HTML Briefing
        html_doc = render_executive_html(context, weekly_narrative, res)
        html_path = save_html_briefing(html_doc, persona)
        logger.info(f"  -> [RENDERED] HTML briefing saved to: {html_path}")

        # STAGE 5: Automated Delivery
        recipient = STAKEHOLDER_DIRECTORY.get(persona, "analytics@nilecart.example.com")
        if dispatch_email_briefing(recipient, persona, html_doc):
            delivered_count += 1

    # Export consolidated Markdown & JSON archives
    md_path, json_path = export_reports(all_results)
    elapsed = round(time.time() - start_time, 2)

    logger.info("-" * 65)
    logger.info(
        f"PIPELINE FINISHED in {elapsed}s | Briefings Delivered: {delivered_count}/{len(personas)}"
    )
    logger.info(f"Consolidated Archives: {md_path} & {json_path}")
    logger.info("=" * 65)

    return {
        "elapsed_seconds": elapsed,
        "delivered": delivered_count,
        "total_personas": len(personas),
        "results": all_results,
    }


def run_scheduled_demo(personas: list[str], interval_seconds: int = 30, cycles: int = 2) -> None:
    """Demonstrates automated recurring pipeline execution on a schedule."""
    logger.info(f"SCHEDULER STARTED: Running pipeline every {interval_seconds}s for {cycles} cycle(s)...")
    for cycle in range(1, cycles + 1):
        logger.info(f"\n>>> SCHEDULED TRIGGER #{cycle} at {datetime.now().strftime('%H:%M:%S')} <<<")
        run_reporting_pipeline(personas)
        if cycle < cycles:
            logger.info(f"Waiting {interval_seconds}s until next scheduled run...")
            time.sleep(interval_seconds)
    logger.info("SCHEDULER DEMO COMPLETED.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="NileCart Automated AI Reporting Pipeline")
    parser.add_argument(
        "--personas",
        nargs="+",
        default=["CEO", "Operations Manager", "Marketing Lead"],
        help="List of stakeholder personas to generate briefings for.",
    )
    parser.add_argument(
        "--schedule-demo",
        action="store_true",
        help="Run a live recurring schedule simulation (2 cycles).",
    )
    parser.add_argument(
        "--dashboard",
        action="store_true",
        help="Launch the Unified Streamlit Dashboard automatically after the pipeline finishes.",
    )
    args = parser.parse_args()

    if args.schedule_demo:
        run_scheduled_demo(args.personas, interval_seconds=20, cycles=2)
    else:
        run_reporting_pipeline(args.personas)

    if args.dashboard:
        dashboard_path = Path(__file__).resolve().parent / "dashboard_app.py"
        logger.info("Launching Unified Streamlit Dashboard...")
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(dashboard_path)])