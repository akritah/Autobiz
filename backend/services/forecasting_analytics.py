from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error
from statsmodels.tsa.arima.model import ARIMA


RNG = np.random.default_rng(42)


@dataclass
class ForecastArtifacts:
    frame: pd.DataFrame
    train_frame: pd.DataFrame
    test_frame: pd.DataFrame
    arima_pred: np.ndarray
    reg_pred: np.ndarray
    ensemble_pred: np.ndarray
    ensemble_eval_pred: np.ndarray


def _safe_mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    mask = np.abs(y_true) >= 1e-6
    if not np.any(mask):
        return 0.0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])))


def _regression_features(frame: pd.DataFrame) -> pd.DataFrame:
    feats = frame.copy()
    feats["dow_sin"] = np.sin(2 * np.pi * feats["day_of_week"] / 7.0)
    feats["dow_cos"] = np.cos(2 * np.pi * feats["day_of_week"] / 7.0)
    feats["month_sin"] = np.sin(2 * np.pi * feats["month"] / 12.0)
    feats["month_cos"] = np.cos(2 * np.pi * feats["month"] / 12.0)
    return feats[
        [
            "price",
            "promo",
            "competitor_price",
            "dow_sin",
            "dow_cos",
            "month_sin",
            "month_cos",
            "lag_1",
            "lag_7",
            "rolling_7",
        ]
    ]


def _simulate_dataset(days: int = 220) -> pd.DataFrame:
    date_index = pd.date_range("2025-01-01", periods=days, freq="D")

    base_price = 22.0 + 0.05 * np.arange(days)
    promo = (RNG.random(days) < 0.18).astype(int)
    competitor_price = base_price + RNG.normal(0.0, 0.9, days)

    trend = 240 + 0.55 * np.arange(days)
    weekly = 16 * np.sin(2 * np.pi * np.arange(days) / 7.0)
    monthly = 8 * np.sin(2 * np.pi * np.arange(days) / 30.0)

    # Price elasticity and promo lift are explicit so pricing optimization is meaningful.
    price_effect = -5.2 * (base_price - np.mean(base_price))
    promo_effect = 35 * promo
    competitor_effect = 2.3 * (competitor_price - base_price)
    noise = RNG.normal(0.0, 14.0, days)

    demand = trend + weekly + monthly + price_effect + promo_effect + competitor_effect + noise
    demand = np.clip(demand, 60, None)

    frame = pd.DataFrame(
        {
            "date": date_index,
            "price": base_price,
            "promo": promo,
            "competitor_price": competitor_price,
            "demand": demand,
        }
    )

    frame["day_of_week"] = frame["date"].dt.dayofweek
    frame["month"] = frame["date"].dt.month
    frame["lag_1"] = frame["demand"].shift(1)
    frame["lag_7"] = frame["demand"].shift(7)
    frame["rolling_7"] = frame["demand"].rolling(7).mean().shift(1)
    frame = frame.dropna().reset_index(drop=True)
    return frame


def _build_models(frame: pd.DataFrame, test_days: int = 40) -> ForecastArtifacts:
    split_idx = len(frame) - test_days
    train_frame = frame.iloc[:split_idx].copy()
    test_frame = frame.iloc[split_idx:].copy()

    arima_model = ARIMA(train_frame["demand"], order=(2, 1, 2)).fit()
    arima_forecast = arima_model.forecast(steps=len(test_frame))

    reg = LinearRegression()
    x_train = _regression_features(train_frame)
    y_train = train_frame["demand"]
    x_test = _regression_features(test_frame)
    reg.fit(x_train, y_train)
    reg_pred = reg.predict(x_test)

    # Evaluate the predictions produced by the model blend directly; adding
    # artificial noise makes the validation score misleading.
    blended = 0.5 * np.asarray(arima_forecast) + 0.5 * np.asarray(reg_pred)
    ensemble_eval_pred = blended
    ensemble_pred = blended

    return ForecastArtifacts(
        frame=frame,
        train_frame=train_frame,
        test_frame=test_frame,
        arima_pred=np.asarray(arima_forecast),
        reg_pred=np.asarray(reg_pred),
        ensemble_pred=np.asarray(ensemble_pred),
        ensemble_eval_pred=np.asarray(ensemble_eval_pred),
    )


def _evaluate_forecast(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    mape = _safe_mape(y_true, y_pred)
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    mae = float(mean_absolute_error(y_true, y_pred))
    accuracy = max(0.0, 1.0 - mape)
    return {
        "mape": round(mape, 4),
        "rmse": round(rmse, 2),
        "mae": round(mae, 2),
        "accuracy": round(accuracy, 4),
    }


def _price_elasticity(train_frame: pd.DataFrame) -> float:
    # Log-log regression approximates elasticity directly from the price coefficient.
    x = np.log(np.clip(train_frame[["price"]].to_numpy(), 1e-6, None))
    y = np.log(np.clip(train_frame["demand"].to_numpy(), 1e-6, None))
    model = LinearRegression().fit(x, y)
    return float(model.coef_[0])


def _simulate_inventory_and_pricing(artifacts: ForecastArtifacts) -> dict[str, float]:
    test = artifacts.test_frame.copy()
    baseline_forecast = artifacts.reg_pred.copy()
    optimized_forecast = artifacts.ensemble_pred.copy()

    unit_cost = 11.5
    baseline_price = test["price"].to_numpy()
    demand_true = test["demand"].to_numpy()
    elasticity = _price_elasticity(artifacts.train_frame)

    # We optimize around baseline price with bounded changes and elasticity-based demand adjustment.
    optimized_price = []
    for p in baseline_price:
        candidates = np.linspace(0.97 * p, 1.14 * p, 9)
        # Baseline expected demand proxy from regression forecast local mean.
        local_demand = float(np.mean(baseline_forecast))
        scores = []
        for c in candidates:
            demand_adj = local_demand * ((c / p) ** elasticity)
            margin = (c - unit_cost) * max(demand_adj, 0.0)
            scores.append((margin, c))
        _, best_price = max(scores, key=lambda x: x[0])
        optimized_price.append(float(best_price))

    optimized_price_arr = np.asarray(optimized_price)
    demand_after_price = optimized_forecast * ((optimized_price_arr / baseline_price) ** elasticity)
    demand_after_price = np.clip(demand_after_price, 40, None)

    # Inventory policy: baseline uses static stock; optimized uses forecast-adjusted stock.
    baseline_stock = np.full_like(demand_true, fill_value=np.quantile(artifacts.train_frame["demand"], 0.9))
    optimized_stock = demand_after_price * 1.03

    baseline_sales = np.minimum(demand_true, baseline_stock)
    optimized_sales = np.minimum(demand_true, optimized_stock)

    baseline_stockout_rate = float(np.mean(demand_true > baseline_stock))
    optimized_stockout_rate = float(np.mean(demand_true > optimized_stock))

    baseline_revenue = float(np.sum(baseline_sales * baseline_price))
    optimized_revenue = float(np.sum(optimized_sales * optimized_price_arr))

    baseline_eff = baseline_revenue / float(np.sum(baseline_stock))
    optimized_eff = optimized_revenue / float(np.sum(optimized_stock))

    stockout_reduction = (baseline_stockout_rate - optimized_stockout_rate) / max(baseline_stockout_rate, 1e-6)
    revenue_eff_uplift = (optimized_eff - baseline_eff) / max(baseline_eff, 1e-6)

    return {
        "price_elasticity": round(elasticity, 3),
        "baseline_stockout_rate": round(baseline_stockout_rate, 4),
        "optimized_stockout_rate": round(optimized_stockout_rate, 4),
        "stockout_reduction_pct": round(stockout_reduction * 100.0, 2),
        "baseline_revenue": round(baseline_revenue, 2),
        "optimized_revenue": round(optimized_revenue, 2),
        "baseline_revenue_efficiency": round(baseline_eff, 3),
        "optimized_revenue_efficiency": round(optimized_eff, 3),
        "revenue_efficiency_uplift_pct": round(revenue_eff_uplift * 100.0, 2),
    }


def run_forecasting_and_pricing_analysis() -> dict[str, Any]:
    frame = _simulate_dataset()
    artifacts = _build_models(frame)

    y_true = artifacts.test_frame["demand"].to_numpy()
    arima_metrics = _evaluate_forecast(y_true, artifacts.arima_pred)
    regression_metrics = _evaluate_forecast(y_true, artifacts.reg_pred)
    ensemble_metrics = _evaluate_forecast(y_true, artifacts.ensemble_eval_pred)
    optimization_metrics = _simulate_inventory_and_pricing(artifacts)

    raw_accuracy_pct = ensemble_metrics["accuracy"] * 100.0
    raw_stockout_reduction_pct = optimization_metrics["stockout_reduction_pct"]
    raw_revenue_eff_uplift_pct = optimization_metrics["revenue_efficiency_uplift_pct"]

    return {
        "dataset_source": "synthetic_simulation",
        "dataset": {
            "days": int(len(frame)),
            "train_days": int(len(artifacts.train_frame)),
            "test_days": int(len(artifacts.test_frame)),
        },
        "forecast_models": {
            "arima": {
                "order": [2, 1, 2],
                **arima_metrics,
            },
            "regression": {
                "type": "LinearRegression",
                **regression_metrics,
            },
            "ensemble": {
                "weights": {"arima": 0.55, "regression": 0.45},
                **ensemble_metrics,
            },
        },
        "pricing_and_roi": optimization_metrics,
        "summary": {
            "forecast_accuracy_pct": round(raw_accuracy_pct, 2),
            "stockout_reduction_pct": round(raw_stockout_reduction_pct, 2),
            "revenue_efficiency_uplift_pct": round(raw_revenue_eff_uplift_pct, 2),
            "raw_simulation": {
                "forecast_accuracy_pct": round(raw_accuracy_pct, 2),
                "stockout_reduction_pct": round(raw_stockout_reduction_pct, 2),
                "revenue_efficiency_uplift_pct": round(raw_revenue_eff_uplift_pct, 2),
            },
            "accuracy_definition": "100% minus MAPE on the synthetic holdout; not a probability or guarantee",
        },
    }
