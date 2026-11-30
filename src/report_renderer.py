from datetime import datetime
from pathlib import Path


def render_executive_html(context_data: dict, narrative: str, report_result: dict) -> str:
    """Renders a verified executive report and KPI snapshot into a clean HTML briefing."""
    kpis = context_data["overall_kpis"]
    period = context_data["reporting_period"]
    report = report_result["report"]
    persona = report["target_persona"]
    numbers_checked = report_result.get("numbers_checked", 0)
    attempts = report_result.get("attempts", 1)
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    # Helper for WoW badge styling
    def wow_badge(val: float, inverse: bool = False) -> str:
        is_positive = val >= 0
        if inverse:
            color = "#dc2626" if is_positive else "#16a34a"
        else:
            color = "#16a34a" if is_positive else "#dc2626"
        sign = "+" if val > 0 else ""
        return f'<span style="color:{color}; font-weight:700;">{sign}{val}% WoW</span>'

    ret_diff = round(kpis["return_rate_w8_pct"] - kpis["return_rate_w7_pct"], 2)

    risks_html = "".join(f"<li style='margin-bottom:6px;'>{r}</li>" for r in report["key_risks"])
    opps_html = "".join(f"<li style='margin-bottom:6px;'>{o}</li>" for o in report["growth_opportunities"])

    priority_colors = {
        "High": ("#fee2e2", "#b91c1c"),
        "Medium": ("#fef3c7", "#b45309"),
        "Low": ("#e0f2fe", "#0369a1"),
    }

    recs_rows = ""
    for rec in report["recommendations"]:
        bg, fg = priority_colors.get(rec["priority"], ("#f3f4f6", "#374151"))
        recs_rows += f"""
        <tr style="border-bottom: 1px solid #e5e7eb;">
            <td style="padding: 12px; vertical-align: top;">
                <span style="background:{bg}; color:{fg}; padding:4px 10px; border-radius:12px; font-size:12px; font-weight:700;">
                    {rec['priority']}
                </span>
            </td>
            <td style="padding: 12px; vertical-align: top; font-weight:600; color:#111827;">{rec['issue']}</td>
            <td style="padding: 12px; vertical-align: top; color:#4b5563;">{rec['root_cause']}</td>
            <td style="padding: 12px; vertical-align: top; color:#111827;">{rec['recommended_action']}</td>
            <td style="padding: 12px; vertical-align: top; color:#065f46;">{rec['expected_impact']}</td>
        </tr>
        """

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>NileCart Executive Briefing — {persona}</title>
</head>
<body style="font-family: 'Segoe UI', Arial, sans-serif; background-color: #f4f6f9; margin: 0; padding: 24px; color: #1f2937;">
    <div style="max-width: 920px; margin: 0 auto; background: #ffffff; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 20px rgba(0,0,0,0.08);">
        
        <!-- Header -->
        <div style="background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%); color: #ffffff; padding: 28px 32px;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <p style="margin: 0; font-size: 12px; letter-spacing: 1.5px; text-transform: uppercase; color: #93c5fd;">
                        NileCart Automated Intelligence Pipeline
                    </p>
                    <h1 style="margin: 6px 0 4px 0; font-size: 24px;">Executive Performance Briefing: {persona}</h1>
                    <p style="margin: 0; font-size: 14px; color: #cbd5e1;">Reporting Period: {period} | Generated: {generated_at}</p>
                </div>
                <div style="background: #064e3b; border: 1px solid #10b981; color: #a7f3d0; padding: 8px 14px; border-radius: 8px; font-size: 12px; text-align: right;">
                    <strong>GUARDRAIL VERIFIED</strong><br>
                    {numbers_checked} Numbers Audited (Attempt {attempts})
                </div>
            </div>
        </div>

        <!-- KPI Cards -->
        <div style="padding: 24px 32px 8px 32px;">
            <table width="100%" cellspacing="0" cellpadding="0">
                <tr>
                    <td width="24%" style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:14px;">
                        <div style="font-size:12px; color:#64748b;">Net Revenue (W8)</div>
                        <div style="font-size:20px; font-weight:700; margin:4px 0;">{kpis['net_revenue_w8']:,.0f} EGP</div>
                        <div style="font-size:12px;">{wow_badge(kpis['net_revenue_wow_pct'])}</div>
                    </td>
                    <td width="1.3%"></td>
                    <td width="24%" style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:14px;">
                        <div style="font-size:12px; color:#64748b;">Total Orders (W8)</div>
                        <div style="font-size:20px; font-weight:700; margin:4px 0;">{kpis['total_orders_w8']:,}</div>
                        <div style="font-size:12px;">{wow_badge(kpis['total_orders_wow_pct'])}</div>
                    </td>
                    <td width="1.3%"></td>
                    <td width="24%" style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:14px;">
                        <div style="font-size:12px; color:#64748b;">Return Rate (W8)</div>
                        <div style="font-size:20px; font-weight:700; margin:4px 0;">{kpis['return_rate_w8_pct']}%</div>
                        <div style="font-size:12px;">{wow_badge(ret_diff, inverse=True)}</div>
                    </td>
                    <td width="1.3%"></td>
                    <td width="24%" style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:14px;">
                        <div style="font-size:12px; color:#64748b;">Marketing Spend (W8)</div>
                        <div style="font-size:20px; font-weight:700; margin:4px 0;">{kpis['marketing_spend_w8']:,.0f} EGP</div>
                        <div style="font-size:12px;">{wow_badge(kpis['marketing_spend_wow_pct'], inverse=True)}</div>
                    </td>
                </tr>
            </table>
        </div>

        <!-- Executive Summary -->
        <div style="padding: 16px 32px;">
            <h2 style="font-size: 17px; color: #0f172a; border-bottom: 2px solid #e2e8f0; padding-bottom: 6px;">Executive Summary</h2>
            <p style="line-height: 1.65; color: #334155; font-size: 15px;">{report['executive_summary']}</p>
        </div>

        <!-- Risks & Opportunities -->
        <div style="padding: 8px 32px 16px 32px;">
            <table width="100%" cellspacing="0" cellpadding="0">
                <tr>
                    <td width="48%" valign="top" style="background:#fef2f2; border:1px solid #fecaca; border-radius:8px; padding:16px;">
                        <h3 style="margin-top:0; font-size:15px; color:#991b1b;">Key Operational & Financial Risks</h3>
                        <ul style="margin:0; padding-left:18px; color:#7f1d1d; font-size:14px;">{risks_html}</ul>
                    </td>
                    <td width="4%"></td>
                    <td width="48%" valign="top" style="background:#f0fdf4; border:1px solid #bbf7d0; border-radius:8px; padding:16px;">
                        <h3 style="margin-top:0; font-size:15px; color:#166534;">Verified Growth Opportunities</h3>
                        <ul style="margin:0; padding-left:18px; color:#14532d; font-size:14px;">{opps_html}</ul>
                    </td>
                </tr>
            </table>
        </div>

        <!-- Recommendations Table -->
        <div style="padding: 8px 32px 24px 32px;">
            <h2 style="font-size: 17px; color: #0f172a; border-bottom: 2px solid #e2e8f0; padding-bottom: 6px;">Prioritized Action Recommendations</h2>
            <table width="100%" cellspacing="0" cellpadding="0" style="border-collapse: collapse; font-size: 13.5px;">
                <thead>
                    <tr style="background: #f1f5f9; text-align: left; color: #334155;">
                        <th style="padding: 10px 12px;">Priority</th>
                        <th style="padding: 10px 12px;">Issue</th>
                        <th style="padding: 10px 12px;">Root Cause</th>
                        <th style="padding: 10px 12px;">Recommended Action</th>
                        <th style="padding: 10px 12px;">Expected Impact</th>
                    </tr>
                </thead>
                <tbody>
                    {recs_rows}
                </tbody>
            </table>
        </div>

        <!-- Footer -->
        <div style="background: #f8fafc; border-top: 1px solid #e2e8f0; padding: 16px 32px; font-size: 12px; color: #64748b; text-align: center;">
            Automated Report generated by NileCart AI Reporting Pipeline • Zero-Hallucination Guardrails Active
        </div>
    </div>
</body>
</html>"""
    return html


def save_html_briefing(html_content: str, persona: str, output_dir: Path = Path("outputs/briefings")) -> Path:
    """Saves rendered HTML briefing to disk."""
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_name = persona.replace(" ", "_")
    file_path = output_dir / f"NileCart_{safe_name}_Briefing.html"
    file_path.write_text(html_content, encoding="utf-8")
    return file_path