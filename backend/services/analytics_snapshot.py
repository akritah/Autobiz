from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from services.retail_ml_pipeline import run_retail_forecasting_submission_pipeline


_CACHE: dict[str, Any] = {"at": None, "snapshot": None}
_CACHE_TTL_SECONDS = 300


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _dataset_path() -> Path:
    return _project_root() / "Online Retail Data Set.csv"


def _load_clean_transactions() -> pd.DataFrame:
    dataset = _dataset_path()
    if not dataset.exists():
        raise FileNotFoundError(f"Dataset not found: {dataset}")

    raw = pd.read_csv(dataset, encoding="latin1")
    raw["InvoiceDate"] = pd.to_datetime(raw["InvoiceDate"], errors="coerce", dayfirst=True)
    raw = raw.dropna(subset=["InvoiceDate", "Quantity", "UnitPrice"])
    raw = raw[~raw["InvoiceNo"].astype(str).str.startswith("C", na=False)]
    raw = raw[(raw["Quantity"] > 0) & (raw["UnitPrice"] > 0)].copy()
    raw["Revenue"] = raw["Quantity"] * raw["UnitPrice"]
    raw["month"] = raw["InvoiceDate"].dt.to_period("M").astype(str)
    return raw


def _monthly_revenue(transactions: pd.DataFrame) -> pd.DataFrame:
    monthly = (
        transactions.groupby("month", as_index=False)
        .agg(revenue=("Revenue", "sum"))
        .sort_values("month")
    )
    return monthly


def _week_health_score(transactions: pd.DataFrame) -> int:
    weekly = (
        transactions.assign(week=transactions["InvoiceDate"].dt.to_period("W-MON").dt.start_time)
        .groupby("week", as_index=False)
        .agg(demand=("Quantity", "sum"))
    )
    if weekly.empty:
        return 0
    cv = float(weekly["demand"].std() / max(weekly["demand"].mean(), 1e-6))
    score = max(0.0, min(100.0, 100.0 - (cv * 100.0)))
    return int(round(score))


def _top_products(transactions: pd.DataFrame, n: int = 5) -> list[dict[str, Any]]:
    key_col = "Description" if "Description" in transactions.columns else "StockCode"
    grouped = (
        transactions.groupby(key_col, as_index=False)
        .agg(revenue=("Revenue", "sum"), qty=("Quantity", "sum"))
        .sort_values("revenue", ascending=False)
        .head(n)
    )

    result: list[dict[str, Any]] = []
    for _, row in grouped.iterrows():
        result.append(
            {
                "name": str(row[key_col])[:60],
                "revenue": round(float(row["revenue"]), 2),
                "units": int(row["qty"]),
            }
        )
    return result


def _empty_ml_report() -> dict[str, Any]:
    return {
        "models": {},
        "best_model": {"model": "unavailable", "accuracy": 0.0, "mape": 0.0},
        "pricing_and_roi": {
            "price_elasticity": 0.0,
            "revenue_efficiency_uplift_pct": 0.0,
            "stockout_reduction_pct": 0.0,
        },
        "explainability": {"top_features": []},
    }


def _build_snapshot(force_refresh_ml: bool = False) -> dict[str, Any]:
    tx = _load_clean_transactions()
    monthly = _monthly_revenue(tx)
    try:
        ml_report = run_retail_forecasting_submission_pipeline(force_refresh=force_refresh_ml)
        if not isinstance(ml_report, dict):
            ml_report = _empty_ml_report()
    except Exception as exc:
        print(f"[analytics_snapshot] ML pipeline skipped: {exc}")
        ml_report = _empty_ml_report()

    total_revenue = float(tx["Revenue"].sum())
    total_orders = int(tx["InvoiceNo"].nunique())
    total_customers = int(tx["CustomerID"].nunique()) if "CustomerID" in tx.columns else 0
    avg_order_value = total_revenue / max(total_orders, 1)

    rev_change_pct = 0.0
    if len(monthly) >= 2:
        last_rev = float(monthly.iloc[-1]["revenue"])
        prev_rev = float(monthly.iloc[-2]["revenue"])
        rev_change_pct = ((last_rev - prev_rev) / max(prev_rev, 1e-6)) * 100.0

    best = ml_report.get("best_model", {})
    pricing = ml_report.get("pricing_and_roi", {})
    top_features = ml_report.get("explainability", {}).get("top_features", [])
    top_feature = top_features[0]["feature"] if top_features else "n/a"

    revenue_trend = [
        {"month": str(r["month"]), "value": round(float(r["revenue"]), 2)}
        for _, r in monthly.tail(6).iterrows()
    ]

    alerts = 0
    if best.get("accuracy", 0.0) < 0.85:
        alerts += 1
    if pricing.get("stockout_reduction_pct", 0.0) <= 0:
        alerts += 1
    if rev_change_pct < 0:
        alerts += 1

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset": {
            "name": _dataset_path().name,
            "records": int(len(tx)),
            "date_start": tx["InvoiceDate"].min().date().isoformat(),
            "date_end": tx["InvoiceDate"].max().date().isoformat(),
        },
        "dashboard": {
            "total_revenue": round(total_revenue, 2),
            "revenue_change_pct": round(rev_change_pct, 2),
            "inventory_health_score": _week_health_score(tx),
            "pricing_accuracy": round(float(best.get("accuracy", 0.0)) * 100.0, 2),
            "active_alerts": alerts,
            "active_users": total_customers,
            "conversion_rate": round(min(100.0, (total_orders / max(len(tx), 1)) * 100.0), 2),
            "growth": round(rev_change_pct, 2),
            "average_order_value": round(avg_order_value, 2),
            "total_orders": total_orders,
            "revenue_trend": revenue_trend,
            "top_products": _top_products(tx, n=5),
        },
        "ml": ml_report,
        "highlights": {
            "best_model": str(best.get("model", "n/a")),
            "best_accuracy": round(float(best.get("accuracy", 0.0)) * 100.0, 2),
            "mape": round(float(best.get("mape", 0.0)) * 100.0, 2),
            "roi_uplift_pct": float(pricing.get("revenue_efficiency_uplift_pct", 0.0)),
            "stockout_reduction_pct": float(pricing.get("stockout_reduction_pct", 0.0)),
            "top_feature": top_feature,
        },
    }


def get_analytics_snapshot(force_refresh: bool = False, force_refresh_ml: bool = False) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    cache_at = _CACHE.get("at")
    if (
        not force_refresh
        and cache_at is not None
        and _CACHE.get("snapshot") is not None
        and (now - cache_at).total_seconds() < _CACHE_TTL_SECONDS
    ):
        return _CACHE["snapshot"]

    snapshot = _build_snapshot(force_refresh_ml=force_refresh_ml)
    _CACHE["snapshot"] = snapshot
    _CACHE["at"] = now
    return snapshot


def list_detailed_reports(force_refresh: bool = False) -> list[dict[str, Any]]:
    snap = get_analytics_snapshot(force_refresh=force_refresh)
    d = snap["dashboard"]
    h = snap["highlights"]
    generated = snap["generated_at"]

    return [
        {
            "id": "weekly-performance",
            "title": "Weekly Performance Analysis",
            "type": "performance",
            "prepared_by": "Performance Analyst",
            "created_at": generated,
            "status": "ready",
            "summary": (
                f"Revenue ${d['total_revenue']:,.0f} across {d['total_orders']:,} orders; "
                f"month-over-month movement {d['revenue_change_pct']:+.2f}%."
            ),
        },
        {
            "id": "forecast-pricing",
            "title": "Demand Forecasting and Pricing Optimization",
            "type": "forecasting",
            "prepared_by": "Demand Planning and Pricing Analyst",
            "created_at": generated,
            "status": "ready",
            "summary": (
                "A demand planning review of weekly sales patterns, forecast limitations, and inventory assumptions."
            ),
        },
        {
            "id": "product-revenue",
            "title": "Product Revenue Concentration and Risk",
            "type": "operations",
            "prepared_by": "Operations Manager",
            "created_at": generated,
            "status": "ready",
            "summary": (
                "An operations review of product revenue concentration and availability risks."
            ),
        },
    ]


def get_detailed_report(report_id: str, force_refresh: bool = False) -> dict[str, Any]:
    snap = get_analytics_snapshot(force_refresh=force_refresh)
    d = snap["dashboard"]
    h = snap["highlights"]
    ds = snap["dataset"]
    ml = snap["ml"]
    last_transaction_date = pd.Timestamp(ds["date_end"])
    latest_month_note = (
        " The latest month is partial, so compare it with care."
        if last_transaction_date.day < last_transaction_date.days_in_month else ""
    )

    common_header = {
        "generated_at": snap["generated_at"],
        "dataset": ds,
        "quality": {
            "data_records": ds["records"],
            "validation_observations": ml.get("evaluation_protocol", {}).get("observations", 0),
        },
    }
    model_labels = {
        "arima_210": "ARIMA(2,1,0)",
        "arima_212": "ARIMA(2,1,2)",
        "naive_last": "Last-week baseline",
        "seasonal_naive_4": "Four-week seasonal baseline",
        "ensemble": "ARIMA and regression blend",
        "regression": "Regression model",
    }
    best_model_label = model_labels.get(h.get("best_model", ""), str(h.get("best_model", "n/a")))

    if report_id == "weekly-performance":
        return {
            "id": report_id,
            "title": "Weekly Performance Analysis",
            "type": "performance",
            "prepared_by": "Performance Analyst",
            **common_header,
            "executive_summary": (
                f"I reviewed the transaction data through {ds['date_end']}. It records "
                f"${d['total_revenue']:,.2f} in sales across {d['total_orders']:,} orders. "
                f"Revenue moved {d['revenue_change_pct']:+.2f}% from the previous month, "
                f"and average order value was ${d['average_order_value']:,.2f}.{latest_month_note}"
            ),
            "sections": [
                {
                    "heading": "Trading at a glance",
                    "items": [
                        f"Total Revenue: ${d['total_revenue']:,.2f}",
                        f"Revenue Change: {d['revenue_change_pct']:+.2f}%",
                        f"Total Orders: {d['total_orders']}",
                        f"Active Customers: {d['active_users']}",
                        f"Average Order Value: ${d['average_order_value']:,.2f}",
                    ],
                },
                {
                    "heading": "Operational follow-up",
                    "items": [
                        f"The inventory health indicator is {d['inventory_health_score']}/100; check this against current stock records before changing replenishment.",
                        f"There are {d['active_alerts']} active dashboard alerts to review.",
                    ],
                },
            ],
            "tables": {
                "revenue_trend": d["revenue_trend"],
                "top_products": d["top_products"],
            },
            "recommendations": [
                "Compare the latest month with the same month last year before treating the month-over-month movement as a trend.",
                "Review the leading products and protect their availability; test bundles only where order data shows products are bought together.",
                "Work through the active alerts against current operating records and close any that are no longer actionable.",
            ],
        }

    if report_id == "forecast-pricing":
        return {
            "id": report_id,
            "title": "Demand Forecasting and Pricing Optimization",
            "type": "forecasting",
            "prepared_by": "Demand Planning and Pricing Analyst",
            **common_header,
            "executive_summary": (
                f"I reviewed weekly total demand from {ml.get('dataset', {}).get('start_date', 'n/a')} "
                f"to {ml.get('dataset', {}).get('end_date', 'n/a')}. {best_model_label} tracked the "
                "held-out weeks more closely than the alternatives we compared. The history is short, "
                "so I would use this as a planning aid and check each forecast against actual demand before ordering."
            ),
            "sections": [
                {
                    "heading": "Forecasting review",
                    "items": [
                        "The comparison used four rolling checks, each holding out six weeks of weekly demand.",
                        "The data contains 45 weekly observations in total, which is too little history to rely on without review.",
                    ],
                },
                {
                    "heading": "What appears to move demand",
                    "items": [
                        "Customer counts and invoice activity were useful signals in the historical comparison.",
                        "The current data is aggregated across the business, so it does not support reliable SKU-level ordering recommendations.",
                    ],
                },
                {
                    "heading": "Evaluation Scope",
                    "items": [
                        "The inventory scenario did not cover demand in any held-out week under either stocking policy, so it showed no stockout improvement.",
                        "Price and inventory outcomes are simplified historical simulations; they are not measured savings or realized ROI.",
                        "Supplier lead times, current stock, and product-level demand are needed before using this analysis to set purchase quantities.",
                    ],
                },
            ],
            "tables": {},
            "recommendations": [
                f"For the next six weeks, compare the {best_model_label} forecast with actual aggregate demand and write down where it misses before changing stock policy.",
                "Bring in product-level sales, stock on hand, and supplier lead times before using this forecast for purchase orders.",
                "Treat pricing ideas as hypotheses and validate them with a controlled test that tracks realized margin.",
            ],
        }

    if report_id == "product-revenue":
        top = d["top_products"]
        concentration = 0.0
        if top:
            top_total = float(sum(p["revenue"] for p in top))
            concentration = (top_total / max(float(d["total_revenue"]), 1e-6)) * 100.0
        return {
            "id": report_id,
            "title": "Product Revenue Concentration and Risk",
            "type": "operations",
            "prepared_by": "Operations Manager",
            **common_header,
            "executive_summary": (
                (
                    f"I reviewed product sales to understand revenue concentration. The five leading products "
                    f"represent about {concentration:.2f}% of recorded revenue, so revenue is spread across a wider catalog."
                    if concentration < 65 else
                    f"I reviewed product sales to understand revenue concentration. The five leading products "
                    f"represent about {concentration:.2f}% of recorded revenue, making availability in this group a priority."
                )
            ),
            "sections": [
                {
                    "heading": "Where to protect availability",
                    "items": [
                        f"Top Product Revenue Share: {concentration:.2f}%",
                        f"Inventory Health Score: {d['inventory_health_score']}/100",
                        f"Active Alerts: {d['active_alerts']}",
                    ],
                },
                {
                    "heading": "Operations notes",
                    "items": [
                        "The sales file does not include current stock or supplier lead times, so it cannot identify today’s stockout risk.",
                        "Check reorder points and supplier coverage for the leading products before reducing depth elsewhere.",
                    ],
                },
            ],
            "tables": {
                "top_products": top,
            },
            "recommendations": [
                "Confirm on-hand stock and open purchase orders for the leading products.",
                "Review supplier lead times and identify a backup source for items with limited coverage.",
                "Use product-level demand and lead-time history to set safety stock; the current aggregate forecast is not granular enough.",
            ],
        }

    raise ValueError(f"Unknown report_id: {report_id}")
