import json
import sqlite3
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components

from analyze import build_analytics_context
from narratives import generate_weekly_narrative, explain_chart_data
from executive_engine import generate_executive_report
from pipeline import run_reporting_pipeline

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "nilecart_analytics.db"
REPORTS_JSON_PATH = BASE_DIR / "outputs" / "week8_executive_reports.json"
BRIEFINGS_DIR = BASE_DIR / "outputs" / "briefings"
LOG_PATH = BASE_DIR / "logs" / "pipeline.log"

st.set_page_config(
    page_title="NileCart — Unified AI Reporting Hub",
    page_icon="📊",
    layout="wide",
)


def _pick_column(df: pd.DataFrame, candidates: list[str]) -> str | None:
    """Finds the first matching column name from a list of candidates."""
    for col in candidates:
        if col in df.columns:
            return col
    return None


@st.cache_data(ttl=120)
def load_dashboard_data():
    """Loads verified analytics context and joins normalized SQLite tables for Week 8 charts."""
    context = build_analytics_context()
    conn = sqlite3.connect(DB_PATH)
    tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]

    orders_df = pd.read_sql_query("SELECT * FROM orders", conn)

    # Auto-join normalized tables (products, customers, returns) if present
    if "products" in tables and "product_id" in orders_df.columns:
        prods_df = pd.read_sql_query("SELECT * FROM products", conn)
        overlap = [c for c in prods_df.columns if c in orders_df.columns and c != "product_id"]
        orders_df = orders_df.merge(prods_df.drop(columns=overlap), on="product_id", how="left")

    if "customers" in tables and "customer_id" in orders_df.columns:
        cust_df = pd.read_sql_query("SELECT * FROM customers", conn)
        overlap = [c for c in cust_df.columns if c in orders_df.columns and c != "customer_id"]
        orders_df = orders_df.merge(cust_df.drop(columns=overlap), on="customer_id", how="left")

    if "returns" in tables and "order_id" in orders_df.columns:
        ret_df = pd.read_sql_query("SELECT * FROM returns", conn)
        if "order_id" in ret_df.columns:
            ret_df["_returned_flag"] = 1
            ret_dedup = ret_df.drop_duplicates(subset=["order_id"])
            overlap = [c for c in ret_dedup.columns if c in orders_df.columns and c != "order_id"]
            orders_df = orders_df.merge(ret_dedup.drop(columns=overlap), on="order_id", how="left")
            orders_df["_returned_flag"] = orders_df["_returned_flag"].fillna(0).astype(int)

    conn.close()

    # Automatically filter Week 8 whether stored as week number or date
    week_col = _pick_column(orders_df, ["week", "week_num", "week_number", "week_id"])
    date_col = _pick_column(orders_df, ["order_date", "date", "created_at", "timestamp"])

    if week_col:
        latest_week = orders_df[week_col].max()
        w8_orders = orders_df[orders_df[week_col] == latest_week].copy()
    elif date_col:
        dt_series = pd.to_datetime(orders_df[date_col], errors="coerce")
        max_dt = dt_series.max()
        w8_orders = orders_df[dt_series >= (max_dt - pd.Timedelta(days=6))].copy()
    else:
        w8_orders = orders_df.copy()

    return context, w8_orders


# ==============================================================================
# SIDEBAR: System Architecture Status
# ==============================================================================
with st.sidebar:
    st.title("NileCart AI Hub")
    st.caption("End-to-End Decision Intelligence System")
    st.divider()

    st.markdown("**Active Guardrails & Architecture**")
    st.success("Deterministic Math Layer: Active")
    st.success("Pydantic Schema Contracts: Active")
    st.success("Zero-Hallucination Auditor: Active")
    st.divider()

    if st.button("Refresh Cached Data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# Load Data
context, w8_orders = load_dashboard_data()
kpis = context["overall_kpis"]

# ==============================================================================
# HEADER & TOP KPI STRIP
# ==============================================================================
st.title("NileCart — Unified AI Reporting & Decision Hub")
st.markdown(f"**Reporting Period:** `{context['reporting_period']}` | **Single Source of Truth:** `nilecart_analytics.db`")

c1, c2, c3, c4 = st.columns(4)
c1.metric(
    "Net Revenue (W8)",
    f"{kpis['net_revenue_w8']:,.0f} EGP",
    f"{kpis['net_revenue_wow_pct']}% WoW",
)
c2.metric(
    "Total Orders (W8)",
    f"{kpis['total_orders_w8']:,}",
    f"{kpis['total_orders_wow_pct']}% WoW",
)
ret_delta = round(kpis["return_rate_w8_pct"] - kpis["return_rate_w7_pct"], 2)
c3.metric(
    "Return Rate (W8)",
    f"{kpis['return_rate_w8_pct']}%",
    f"{ret_delta}% vs W7",
    delta_color="inverse",
)
c4.metric(
    "Marketing Spend (W8)",
    f"{kpis['marketing_spend_w8']:,.0f} EGP",
    f"{kpis['marketing_spend_wow_pct']}% WoW",
    delta_color="inverse",
)

st.divider()

# ==============================================================================
# UNIFIED 3-TAB INTERFACE (MODULES 2, 3 & 4)
# ==============================================================================
tab1, tab2, tab3 = st.tabs([
    "1. Interactive Analytics & Narratives (Module 2)",
    "2. Executive Persona Reports & Guardrails (Module 3)",
    "3. Automated Pipeline & HTML Briefings (Module 4)",
])

# ------------------------------------------------------------------------------
# TAB 1: Interactive Analytics & On-Demand Chart Explanations
# ------------------------------------------------------------------------------
with tab1:
    st.subheader("Weekly AI Executive Narrative")
    if st.button("Generate Fresh Weekly Narrative", key="btn_narrative"):
        with st.spinner("Synthesizing fact-grounded narrative..."):
            st.session_state["weekly_narrative"] = generate_weekly_narrative(context)

    if "weekly_narrative" in st.session_state:
        st.info(st.session_state["weekly_narrative"])
    else:
        st.caption("Click the button above to synthesize a 4-bullet executive narrative from verified Week 8 metrics.")

    st.markdown("---")
    col_left, col_right = st.columns(2)

    rev_col = _pick_column(w8_orders, ["net_revenue", "total_revenue", "revenue", "total_amount", "order_amount", "amount", "sales"])
    ret_col = _pick_column(w8_orders, ["_returned_flag", "is_returned", "returned", "return_flag", "is_return"])
    status_col = _pick_column(w8_orders, ["status", "order_status"])
    region_col = _pick_column(w8_orders, ["region", "city", "governorate"])
    cat_col = _pick_column(w8_orders, ["category", "product_category", "department"])

    if ret_col:
        w8_orders["_is_ret"] = pd.to_numeric(w8_orders[ret_col], errors="coerce").fillna(0)
    elif status_col:
        w8_orders["_is_ret"] = w8_orders[status_col].astype(str).str.lower().str.contains("return").astype(int)
    else:
        w8_orders["_is_ret"] = 0

    group_cols = [c for c in [region_col, cat_col] if c and c in w8_orders.columns]

    with col_left:
        st.subheader("Net Revenue by Region & Category (W8)")
        if rev_col and group_cols:
            w8_orders["net_revenue"] = (
                pd.to_numeric(w8_orders[rev_col], errors="coerce")
                .fillna(0)
                .where(w8_orders["_is_ret"] == 0, 0.0)
            )
            rev_summary = (
                w8_orders.groupby(group_cols, as_index=False)["net_revenue"]
                .sum()
                .round(2)
            )
            fig_rev = px.bar(
                rev_summary,
                x=group_cols[0],
                y="net_revenue",
                color=group_cols[1] if len(group_cols) > 1 else None,
                barmode="group",
                labels={"net_revenue": "Net Revenue (EGP)"},
            )
            st.plotly_chart(fig_rev, use_container_width=True)

            if st.button("Explain Revenue Chart", key="btn_explain_rev"):
                with st.spinner("Analyzing revenue drivers..."):
                    explanation = explain_chart_data(
                        "Net Revenue by Region & Category (Week 8)",
                        rev_summary.to_dict(orient="records"),
                        extra_context={"overall_kpis": kpis},
                    )
                    st.success(explanation)
        else:
            st.warning(f"Available columns: {list(w8_orders.columns)}")

    with col_right:
        st.subheader("Return Rate % by Region & Category (W8)")
        if group_cols:
            ret_summary = (
                w8_orders.groupby(group_cols, as_index=False)
                .agg(total_orders=("_is_ret", "count"), returns=("_is_ret", "sum"))
            )
            ret_summary["return_rate_pct"] = (
                (ret_summary["returns"] / ret_summary["total_orders"]) * 100
            ).round(2)

            fig_ret = px.bar(
                ret_summary,
                x=group_cols[0],
                y="return_rate_pct",
                color=group_cols[1] if len(group_cols) > 1 else None,
                barmode="group",
                labels={"return_rate_pct": "Return Rate (%)"},
            )
            st.plotly_chart(fig_ret, use_container_width=True)

            if st.button("Explain Return Rate Chart", key="btn_explain_ret"):
                with st.spinner("Diagnosing return spikes..."):
                    reasons = {}
                    reason_col = _pick_column(w8_orders, ["return_reason", "reason"])
                    if reason_col:
                        reasons = (
                            w8_orders[w8_orders["_is_ret"] == 1][reason_col]
                            .value_counts()
                            .to_dict()
                        )
                    explanation = explain_chart_data(
                        "Return Rate % by Region & Category (Week 8)",
                        ret_summary.to_dict(orient="records"),
                        extra_context={"return_reasons_breakdown": reasons},
                    )
                    st.warning(explanation)

# ------------------------------------------------------------------------------
# TAB 2: Persona-Driven Executive Reports & Guardrail Audit
# ------------------------------------------------------------------------------
with tab2:
    st.subheader("Stakeholder Decision Intelligence & Guardrail Verification")

    col_sel, col_act = st.columns([2, 1])
    with col_sel:
        selected_persona = st.selectbox(
            "Select Target Stakeholder Persona:",
            ["CEO", "Operations Manager", "Marketing Lead"],
        )
    with col_act:
        st.write("")
        st.write("")
        regenerate_btn = st.button("Generate & Audit Live Report", use_container_width=True)

    archived_reports = {}
    if REPORTS_JSON_PATH.exists():
        try:
            archived_reports = json.loads(REPORTS_JSON_PATH.read_text(encoding="utf-8"))
        except Exception:
            archived_reports = {}

    if regenerate_btn:
        with st.spinner(f"Generating & running numerical guardrails for {selected_persona}..."):
            fresh_res = generate_executive_report(context, persona=selected_persona, max_retries=3)
            st.session_state[f"report_{selected_persona}"] = fresh_res

    report_bundle = st.session_state.get(
        f"report_{selected_persona}", archived_reports.get(selected_persona)
    )

    if not report_bundle:
        st.info("No cached report found yet. Click 'Generate & Audit Live Report' or run the pipeline in Tab 3.")
    elif report_bundle.get("status") != "VERIFIED" or not report_bundle.get("report"):
        st.error(f"BLOCKED BY GUARDRAIL: {report_bundle.get('error', 'Validation failed.')}")
    else:
        rep = report_bundle["report"]
        st.success(
            f"**GUARDRAIL VERIFIED** — Audited **{report_bundle.get('numbers_checked', 0)}** numbers "
            f"against ground truth (Passed on Attempt #{report_bundle.get('attempts', 1)})."
        )

        st.markdown("### Executive Summary")
        st.write(rep["executive_summary"])

        r_col, o_col = st.columns(2)
        with r_col:
            st.markdown("### Key Risks")
            for risk in rep["key_risks"]:
                st.error(risk)
        with o_col:
            st.markdown("### Growth Opportunities")
            for opp in rep["growth_opportunities"]:
                st.success(opp)

        st.markdown("### Prioritized Prescriptive Recommendations")
        recs_df = pd.DataFrame(rep["recommendations"])
        st.dataframe(recs_df, use_container_width=True, hide_index=True)

# ------------------------------------------------------------------------------
# TAB 3: Automated Pipeline Control, HTML Briefings & Logs
# ------------------------------------------------------------------------------
with tab3:
    st.subheader("End-to-End Automated Reporting Pipeline")

    if st.button("Run Full Automated Pipeline Now (All 3 Personas)", type="primary"):
        with st.spinner("Executing 5-stage pipeline (Analytics -> Narratives -> Guardrails -> HTML -> Dispatch)..."):
            summary = run_reporting_pipeline(["CEO", "Operations Manager", "Marketing Lead"])
            st.success(
                f"Pipeline finished in {summary['elapsed_seconds']}s | "
                f"Briefings Delivered: {summary['delivered']}/{summary['total_personas']}"
            )

    st.markdown("---")
    st.subheader("Executive HTML Briefing Preview (Email-Ready Output)")

    briefing_files = sorted(BRIEFINGS_DIR.glob("*.html")) if BRIEFINGS_DIR.exists() else []
    if briefing_files:
        selected_html = st.selectbox(
            "Choose Rendered HTML Briefing:",
            briefing_files,
            format_func=lambda p: p.name,
        )
        html_content = selected_html.read_text(encoding="utf-8")
        components.html(html_content, height=680, scrolling=True)
    else:
        st.info("No HTML briefings rendered yet. Click 'Run Full Automated Pipeline Now' above.")

    st.markdown("---")
    st.subheader("Production Telemetry Logs (`logs/pipeline.log`)")
    if LOG_PATH.exists():
        log_lines = LOG_PATH.read_text(encoding="utf-8").splitlines()[-20:]
        st.code("\n".join(log_lines), language="log")
    else:
        st.caption("Log file will appear after the first pipeline run.")