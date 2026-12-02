"""Centralized evaluation metrics for Phase 3 predictive modeling.

Computes all regression metrics (macro-MAE, MAE, RMSE, R2), negative-review
classification metrics (Precision, Recall, F1, ROC-AUC, PR-AUC), per-star MAE,
and subgroup breakdowns (seen vs. cold-start products) as specified in
PROJECT_CARD.md (items 8-10) and configs/config.yaml.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    f1_score,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
    root_mean_squared_error,
)


def compute_macro_mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Mean Absolute Error computed per true star rating (1..5), then averaged."""
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred, dtype=float)
    per_star = [np.abs(y_pred[y_true == s] - s).mean() for s in range(1, 6)]
    return float(np.mean(per_star))


def evaluate_predictions(
    name: str,
    y_true: np.ndarray,
    y_pred: np.ndarray,
    neg_max_star: int = 2,
    neg_threshold: float = 2.5,
) -> dict:
    """Return a flat dictionary of all required regression and classification metrics."""
    y_true = np.asarray(y_true, dtype=float)
    y_pred_clipped = np.clip(np.asarray(y_pred, dtype=float), 1.0, 5.0)

    is_neg_true = y_true <= neg_max_star
    is_neg_pred = y_pred_clipped < neg_threshold
    # Higher score = more likely to be negative review
    neg_score = -y_pred_clipped

    metrics = {
        "model": name,
        "n_samples": int(len(y_true)),
        "macro_MAE": compute_macro_mae(y_true, y_pred_clipped),
        "MAE": float(mean_absolute_error(y_true, y_pred_clipped)),
        "RMSE": float(root_mean_squared_error(y_true, y_pred_clipped)),
        "R2": float(r2_score(y_true, y_pred_clipped)),
        "Precision_neg": float(precision_score(is_neg_true, is_neg_pred, zero_division=0)),
        "Recall_neg": float(recall_score(is_neg_true, is_neg_pred, zero_division=0)),
        "F1_neg": float(f1_score(is_neg_true, is_neg_pred, zero_division=0)),
        "ROC_AUC_neg": float(roc_auc_score(is_neg_true, neg_score)),
        "PR_AUC_neg": float(average_precision_score(is_neg_true, neg_score)),
    }

    for s in range(1, 6):
        mask = y_true == s
        metrics[f"MAE_{s}star"] = float(np.abs(y_pred_clipped[mask] - s).mean()) if mask.any() else np.nan

    return metrics


def evaluate_by_cold_start(
    name: str,
    y_true: np.ndarray,
    y_pred: np.ndarray,
    seen_mask: np.ndarray,
    neg_max_star: int = 2,
    neg_threshold: float = 2.5,
) -> pd.DataFrame:
    """Evaluate separately on seen products (in train) vs. cold-start products."""
    seen_mask = np.asarray(seen_mask, dtype=bool)
    rows = [
        evaluate_predictions(f"{name} [All]", y_true, y_pred, neg_max_star, neg_threshold),
        evaluate_predictions(f"{name} [Seen]", y_true[seen_mask], y_pred[seen_mask], neg_max_star, neg_threshold),
        evaluate_predictions(f"{name} [Cold-Start]", y_true[~seen_mask], y_pred[~seen_mask], neg_max_star, neg_threshold),
    ]
    return pd.DataFrame(rows).set_index("model")