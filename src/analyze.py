import sqlite3
import json
from pathlib import Path
import pandas as pd

DB_PATH = Path("data/nilecart_analytics.db")


def load_weekly_data():
    """Extracts Week 8 (Current) and Week 7 (Previous) data from SQLite."""
    conn = sqlite3.connect(DB_PATH)

    orders_query = """
    SELECT 
        o.order_id,
        o.order_date,
        o.region,
        o.quantity,
        o.total_revenue,
        o.total_cost,
        o.status,
        o.return_reason,
        p.product_name,
        p.category
    FROM orders o
    JOIN products p ON o.product_id = p.product_id
    """
    orders_df = pd.read_sql_query(orders_query, conn)
    marketing_df = pd.read_sql_query("SELECT * FROM marketing_spend", conn)
    conn.close()

    orders_df["order_date"] = pd.to_datetime(orders_df["order_date"])
    marketing_df["spend_date"] = pd.to_datetime(marketing_df["spend_date"])

    max_date = orders_df["order_date"].max()
    w8_start = max_date - pd.Timedelta(days=6)
    w7_start = max_date - pd.Timedelta(days=13)
    w7_end = max_date - pd.Timedelta(days=7)

    w8_orders = orders_df[orders_df["order_date"] >= w8_start].copy()
    w7_orders = orders_df[
        (orders_df["order_date"] >= w7_start) & (orders_df["order_date"] <= w7_end)
    ].copy()

    w8_mkt = marketing_df[marketing_df["spend_date"] >= w8_start].copy()
    w7_mkt = marketing_df[
        (marketing_df["spend_date"] >= w7_start) & (marketing_df["spend_date"] <= w7_end)
    ].copy()

    return w8_orders, w7_orders, w8_mkt, w7_mkt


def pct_change(current, previous):
    if previous == 0:
        return 0.0
    return round(((current - previous) / previous) * 100, 2)


def build_analytics_context():
    """Computes deterministic KPIs, drivers, and anomalies as a clean JSON payload."""
    w8_orders, w7_orders, w8_mkt, w7_mkt = load_weekly_data()

    # 1. Overall KPIs (Completed Orders for Net Revenue)
    w8_comp = w8_orders[w8_orders["status"] == "Completed"]
    w7_comp = w7_orders[w7_orders["status"] == "Completed"]

    w8_rev = round(w8_comp["total_revenue"].sum(), 2)
    w7_rev = round(w7_comp["total_revenue"].sum(), 2)

    w8_orders_cnt = len(w8_orders)
    w7_orders_cnt = len(w7_orders)

    w8_ret_rate = round((len(w8_orders[w8_orders["status"] == "Returned"]) / w8_orders_cnt) * 100, 2)
    w7_ret_rate = round((len(w7_orders[w7_orders["status"] == "Returned"]) / w7_orders_cnt) * 100, 2)

    w8_spend = round(w8_mkt["spend_amount"].sum(), 2)
    w7_spend = round(w7_mkt["spend_amount"].sum(), 2)

    # 2. Category & Region Breakdown (To isolate Operational Drivers)
    def summarize_segment(df):
        grouped = df.groupby(["category", "region"]).agg(
            total_orders=("order_id", "count"),
            completed_rev=("total_revenue", lambda x: x[df.loc[x.index, "status"] == "Completed"].sum()),
            returned_orders=("status", lambda x: (x == "Returned").sum()),
        ).reset_index()
        grouped["return_rate_pct"] = round((grouped["returned_orders"] / grouped["total_orders"]) * 100, 2)
        return grouped

    seg_w8 = summarize_segment(w8_orders)
    seg_w7 = summarize_segment(w7_orders)
    seg_merged = pd.merge(seg_w8, seg_w7, on=["category", "region"], suffixes=("_w8", "_w7"))
    seg_merged["rev_wow_pct"] = seg_merged.apply(
        lambda r: pct_change(r["completed_rev_w8"], r["completed_rev_w7"]), axis=1
    )
    seg_merged["orders_wow_pct"] = seg_merged.apply(
        lambda r: pct_change(r["total_orders_w8"], r["total_orders_w7"]), axis=1
    )

    # Top Return Reasons in Week 8
    return_reasons = (
        w8_orders[w8_orders["status"] == "Returned"]
        .groupby(["category", "region", "return_reason"])
        .size()
        .reset_index(name="count")
        .sort_values("count", ascending=False)
        .head(5)
        .to_dict(orient="records")
    )

    # 3. Marketing Channel & Category Performance (To isolate Ad Spend Drivers)
    mkt_w8 = w8_mkt.groupby(["category", "channel"]).agg(
        spend_w8=("spend_amount", "sum"),
        conversions_w8=("conversions", "sum")
    ).reset_index()
    mkt_w7 = w7_mkt.groupby(["category", "channel"]).agg(
        spend_w7=("spend_amount", "sum"),
        conversions_w7=("conversions", "sum")
    ).reset_index()

    mkt_merged = pd.merge(mkt_w8, mkt_w7, on=["category", "channel"])
    mkt_merged["spend_wow_pct"] = mkt_merged.apply(
        lambda r: pct_change(r["spend_w8"], r["spend_w7"]), axis=1
    )
    mkt_merged["conv_wow_pct"] = mkt_merged.apply(
        lambda r: pct_change(r["conversions_w8"], r["conversions_w7"]), axis=1
    )
    mkt_merged["cpa_w8"] = round(mkt_merged["spend_w8"] / mkt_merged["conversions_w8"].replace(0, 1), 2)
    mkt_merged["cpa_w7"] = round(mkt_merged["spend_w7"] / mkt_merged["conversions_w7"].replace(0, 1), 2)

    # Filter notable drivers (anomalies & growth spikes)
    notable_segments = seg_merged[
        (seg_merged["rev_wow_pct"].abs() >= 20) | (seg_merged["return_rate_pct_w8"] >= 15)
    ].to_dict(orient="records")

    notable_marketing = mkt_merged[
        (mkt_merged["spend_wow_pct"].abs() >= 30) | (mkt_merged["conv_wow_pct"].abs() >= 20)
    ].to_dict(orient="records")

    context = {
        "reporting_period": "Week 8 vs. Week 7 (WoW)",
        "overall_kpis": {
            "net_revenue_w8": w8_rev,
            "net_revenue_w7": w7_rev,
            "net_revenue_wow_pct": pct_change(w8_rev, w7_rev),
            "total_orders_w8": w8_orders_cnt,
            "total_orders_w7": w7_orders_cnt,
            "total_orders_wow_pct": pct_change(w8_orders_cnt, w7_orders_cnt),
            "return_rate_w8_pct": w8_ret_rate,
            "return_rate_w7_pct": w7_ret_rate,
            "marketing_spend_w8": w8_spend,
            "marketing_spend_w7": w7_spend,
            "marketing_spend_wow_pct": pct_change(w8_spend, w7_spend),
        },
        "notable_category_region_drivers": notable_segments,
        "top_return_reasons_w8": return_reasons,
        "notable_marketing_drivers": notable_marketing,
    }
    return context


if __name__ == "__main__":
    ctx = build_analytics_context()
    print(json.dumps(ctx, indent=2))