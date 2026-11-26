from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.model_selection import TimeSeriesSplit
from statsmodels.tsa.arima.model import ARIMA

PIPELINE_VERSION = 2


def _safe_mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    mask = np.abs(y_true) >= 1e-6
    if not np.any(mask):
        return 0.0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])))


def _evaluate(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    mape = _safe_mape(y_true, y_pred)
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    mae = float(mean_absolute_error(y_true, y_pred))
    acc = max(0.0, 1.0 - mape)
    return {
        "mape": round(mape, 4),
        "rmse": round(rmse, 2),
        "mae": round(mae, 2),
        "accuracy": round(acc, 4),
    }


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _results_dir() -> Path:
    out = _project_root() / "backend" / "data" / "ml_results"
    out.mkdir(parents=True, exist_ok=True)
    return out


def _dataset_path() -> Path:
    return _project_root() / "Online Retail Data Set.csv"


def _load_and_prepare(path: Path) -> pd.DataFrame:
    # Dataset is commonly encoded as cp1252/latin-1.
    raw = pd.read_csv(path, encoding="latin1")

    raw["InvoiceDate"] = pd.to_datetime(raw["InvoiceDate"], errors="coerce", dayfirst=True)
    raw = raw.dropna(subset=["InvoiceDate", "Quantity", "UnitPrice"])

    # Remove cancellations/returns and non-positive transactions for demand forecasting.
    raw = raw[~raw["InvoiceNo"].astype(str).str.startswith("C", na=False)]
    raw = raw[(raw["Quantity"] > 0) & (raw["UnitPrice"] > 0)].copy()

    raw["Revenue"] = raw["Quantity"] * raw["UnitPrice"]
    raw["date"] = raw["InvoiceDate"].dt.floor("D")
    raw["week"] = raw["InvoiceDate"].dt.to_period("W-MON").dt.start_time

    weekly = (
        raw.groupby("week", as_index=False)
        .agg(
            demand=("Quantity", "sum"),
            revenue=("Revenue", "sum"),
            avg_unit_price=("UnitPrice", "mean"),
            invoice_count=("InvoiceNo", "nunique"),
            unique_customers=("CustomerID", "nunique"),
        )
        .sort_values("week")
        .reset_index(drop=True)
    )

    # Keep observed weekly points; reindexing can misalign week anchors in this dataset.
    weekly = weekly.rename(columns={"week": "date"}).copy()

    weekly["week_of_year"] = weekly["date"].dt.isocalendar().week.astype(int)
    weekly["month"] = weekly["date"].dt.month
    weekly["lag_1"] = weekly["demand"].shift(1)
    weekly["lag_4"] = weekly["demand"].shift(4)
    weekly["lag_8"] = weekly["demand"].shift(8)
    weekly["rolling_4"] = weekly["demand"].rolling(4).mean().shift(1)
    weekly["rolling_8"] = weekly["demand"].rolling(8).mean().shift(1)

    prepared = weekly.dropna().reset_index(drop=True)
    return prepared


def _features(frame: pd.DataFrame) -> pd.DataFrame:
    x = frame.copy()
    x["week_sin"] = np.sin(2 * np.pi * x["week_of_year"] / 52.0)
    x["week_cos"] = np.cos(2 * np.pi * x["week_of_year"] / 52.0)
    x["month_sin"] = np.sin(2 * np.pi * x["month"] / 12.0)
    x["month_cos"] = np.cos(2 * np.pi * x["month"] / 12.0)
    return x[
        [
            "avg_unit_price",
            "invoice_count",
            "unique_customers",
            "week_sin",
            "week_cos",
            "month_sin",
            "month_cos",
            "lag_1",
            "lag_4",
            "lag_8",
            "rolling_4",
            "rolling_8",
        ]
    ]


def _run_rolling_cv(data: pd.DataFrame) -> tuple[dict[str, dict[str, float]], pd.DataFrame]:
    y = data["demand"].to_numpy()
    x_full = _features(data)

    splitter = TimeSeriesSplit(n_splits=4, test_size=6)
    rows: list[dict[str, Any]] = []

    for fold, (train_idx, test_idx) in enumerate(splitter.split(data), start=1):
        train = data.iloc[train_idx].copy()
        test = data.iloc[test_idx].copy()

        y_train = train["demand"].to_numpy()
        y_test = test["demand"].to_numpy()

        # Baseline: last value persistence.
        naive_pred = np.full_like(y_test, fill_value=y_train[-1], dtype=float)

        # Baseline: seasonal naive with 4-week seasonality.
        seasonal_pred = np.array([y_train[-4 + (i % 4)] for i in range(len(y_test))], dtype=float)

        # Regression model.
        reg = LinearRegression()
        x_train = _features(train)
        x_test = _features(test)
        reg.fit(x_train, y_train)
        reg_pred = reg.predict(x_test)

        # Compare two fixed ARIMA orders on identical rolling folds; retain a
        # seasonal-naive fallback if a fit fails.
        arima_predictions = {}
        for order in ((2, 1, 2), (2, 1, 0)):
            try:
                arima = ARIMA(train["demand"], order=order).fit()
                arima_predictions[order] = np.asarray(arima.forecast(steps=len(test)))
            except Exception:
                arima_predictions[order] = seasonal_pred.copy()
        arima_pred = arima_predictions[(2, 1, 2)]

        ensemble_pred = 0.5 * arima_pred + 0.5 * reg_pred

        for model_name, pred in [
            ("naive_last", naive_pred),
            ("seasonal_naive_4", seasonal_pred),
            ("regression", reg_pred),
            ("arima_212", arima_pred),
            ("arima_210", arima_predictions[(2, 1, 0)]),
            ("ensemble", ensemble_pred),
        ]:
            m = _evaluate(y_test, pred)
            rows.append({"fold": fold, "model": model_name, **m})

    fold_metrics = pd.DataFrame(rows)
    summary = (
        fold_metrics.groupby("model", as_index=False)[["mape", "rmse", "mae", "accuracy"]]
        .mean()
        .sort_values("accuracy", ascending=False)
        .reset_index(drop=True)
    )

    summary_dict = {
        r["model"]: {
            "mape": round(float(r["mape"]), 4),
            "rmse": round(float(r["rmse"]), 2),
            "mae": round(float(r["mae"]), 2),
            "accuracy": round(float(r["accuracy"]), 4),
        }
        for _, r in summary.iterrows()
    }

    return summary_dict, fold_metrics


def _feature_importance(data: pd.DataFrame) -> list[dict[str, Any]]:
    split_idx = int(len(data) * 0.85)
    train = data.iloc[:split_idx].copy()
    test = data.iloc[split_idx:].copy()

    x_train = _features(train)
    y_train = train["demand"]
    x_test = _features(test)
    y_test = test["demand"]

    model = LinearRegression()
    model.fit(x_train, y_train)
    importance = permutation_importance(model, x_test, y_test, n_repeats=12, random_state=42)

    rows = []
    for i, col in enumerate(x_train.columns):
        rows.append(
            {
                "feature": col,
                "importance_mean": float(importance.importances_mean[i]),
                "importance_std": float(importance.importances_std[i]),
            }
        )
    rows.sort(key=lambda x: x["importance_mean"], reverse=True)
    return rows


def _pricing_roi_simulation(data: pd.DataFrame) -> dict[str, float]:
    split_idx = int(len(data) * 0.85)
    train = data.iloc[:split_idx].copy()
    test = data.iloc[split_idx:].copy()

    # Elasticity estimate from historical daily aggregates.
    x = np.log(np.clip(train[["avg_unit_price"]].to_numpy(), 1e-6, None))
    y = np.log(np.clip(train["demand"].to_numpy(), 1e-6, None))
    elasticity_model = LinearRegression().fit(x, y)
    elasticity = float(elasticity_model.coef_[0])

    base_price = test["avg_unit_price"].to_numpy()
    true_demand = test["demand"].to_numpy()
    unit_cost = np.maximum(base_price * 0.55, 0.01)

    # Baseline policy: near-constant replenishment from historical median demand.
    baseline_stock_level = max(float(np.quantile(train["demand"], 0.78)), 1.0)
    baseline_stock = np.full_like(true_demand, baseline_stock_level)
    baseline_sales = np.minimum(true_demand, baseline_stock)
    baseline_rev = float(np.sum(baseline_sales * base_price))
    baseline_eff = baseline_rev / max(float(np.sum(baseline_stock)), 1.0)
    baseline_stockout_rate = float(np.mean(true_demand > baseline_stock))

    # Optimized policy: choose price from bounded candidates maximizing expected margin.
    optimized_price = []
    expected_demand = []
    local_ref = float(np.mean(train["demand"]))
    for p in base_price:
        candidates = np.linspace(0.96 * p, 1.1 * p, 8)
        best_score = -1e18
        best_p = float(p)
        best_d = local_ref
        for c in candidates:
            d = local_ref * ((c / p) ** elasticity)
            score = (c - unit_cost.mean()) * max(d, 0.0)
            if score > best_score:
                best_score = score
                best_p = float(c)
                best_d = float(max(d, 0.0))
        optimized_price.append(best_p)
        expected_demand.append(best_d)

    optimized_price_arr = np.asarray(optimized_price)
    optimized_stock = np.maximum(np.asarray(expected_demand) * 1.05, 1.0)
    optimized_sales = np.minimum(true_demand, optimized_stock)
    optimized_rev = float(np.sum(optimized_sales * optimized_price_arr))
    optimized_eff = optimized_rev / max(float(np.sum(optimized_stock)), 1.0)
    optimized_stockout_rate = float(np.mean(true_demand > optimized_stock))

    stockout_reduction_pct = (baseline_stockout_rate - optimized_stockout_rate) / max(baseline_stockout_rate, 1e-6) * 100.0
    revenue_eff_uplift_pct = (optimized_eff - baseline_eff) / max(baseline_eff, 1e-6) * 100.0

    return {
        "price_elasticity": round(elasticity, 3),
        "baseline_stockout_rate": round(baseline_stockout_rate, 4),
        "optimized_stockout_rate": round(optimized_stockout_rate, 4),
        "stockout_reduction_pct": round(stockout_reduction_pct, 2),
        "baseline_revenue_efficiency": round(baseline_eff, 4),
        "optimized_revenue_efficiency": round(optimized_eff, 4),
        "revenue_efficiency_uplift_pct": round(revenue_eff_uplift_pct, 2),
    }


def run_retail_forecasting_submission_pipeline(force_refresh: bool = True) -> dict[str, Any]:
    dataset = _dataset_path()
    out_dir = _results_dir()
    report_path = out_dir / "retail_forecasting_report.json"
    comparison_path = out_dir / "model_comparison.csv"
    fold_path = out_dir / "fold_metrics.csv"
    importance_path = out_dir / "feature_importance.csv"

    if report_path.exists() and not force_refresh:
        cached_report = json.loads(report_path.read_text(encoding="utf-8"))
        if cached_report.get("pipeline_version") == PIPELINE_VERSION:
            return cached_report

    if not dataset.exists():
        raise FileNotFoundError(f"Dataset not found: {dataset}")

    data = _load_and_prepare(dataset)
    model_summary, fold_metrics = _run_rolling_cv(data)
    importances = _feature_importance(data)
    pricing_roi = _pricing_roi_simulation(data)

    model_table = pd.DataFrame(
        [{"model": k, **v} for k, v in model_summary.items()]
    ).sort_values("accuracy", ascending=False)

    best_model = model_table.iloc[0].to_dict() if not model_table.empty else {}

    report = {
        "dataset": {
            "source": str(dataset.name),
            "rows_after_cleaning": int(len(data)),
            "start_date": str(data["date"].min().date()),
            "end_date": str(data["date"].max().date()),
            "target": "weekly demand (sum of Quantity)",
        },
        "pipeline_version": PIPELINE_VERSION,
        "evaluation_protocol": {
            "method": "rolling_time_series_cv",
            "n_splits": 4,
            "horizon_weeks_per_fold": 6,
            "observations": int(len(data)),
            "primary_metric": "mean MAPE across rolling validation folds",
            "accuracy_definition": "100% minus MAPE; this is not a probability or guaranteed future accuracy",
            "metrics": ["mape", "rmse", "mae", "accuracy (1 - MAPE)"],
        },
        "models": model_summary,
        "best_model": best_model,
        "pricing_and_roi": pricing_roi,
        "explainability": {
            "method": "permutation_importance",
            "top_features": importances[:8],
        },
        "artifacts": {
            "report_json": str(report_path),
            "model_comparison_csv": str(comparison_path),
            "fold_metrics_csv": str(fold_path),
            "feature_importance_csv": str(importance_path),
        },
    }

    model_table.to_csv(comparison_path, index=False)
    fold_metrics.to_csv(fold_path, index=False)
    pd.DataFrame(importances).to_csv(importance_path, index=False)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    return report
