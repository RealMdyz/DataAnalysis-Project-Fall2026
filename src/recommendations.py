"""Seller improvement prioritization engine for Phase 4 (Track B)."""

from __future__ import annotations

import numpy as np
import pandas as pd


def build_window_priority_table(
    df: pd.DataFrame,
    aspect_cols: list[str],
    rating_col: str = "rating",
    pred_col: str = "pred_rating",
    min_reviews: int = 20,
    window_freq: str = "QS",
) -> pd.DataFrame:
    """Aggregate reviews into (parent_asin, window) units and rank aspects."""
    work = df.copy()
    work["date"] = pd.to_datetime(work["date"])
    work["window"] = work["date"].dt.to_period(window_freq).astype(str)
    work["is_neg"] = (work[rating_col] <= 2).astype(float)
    work["gap"] = np.clip(work[rating_col] - work[pred_col], -4.0, 4.0)

    counts = work.groupby(["parent_asin", "window"], observed=True).size()
    valid_keys = set(counts[counts >= min_reviews].index)
    work = work[work.set_index(["parent_asin", "window"]).index.isin(valid_keys)].copy()

    rows = []
    for (asin, win), g in work.groupby(["parent_asin", "window"], observed=True):
        n = len(g)
        conf = np.sqrt(n / (n + 20.0))
        neg_rate = float(g["is_neg"].mean())
        mean_rating = float(g[rating_col].mean())
        mean_gap = float(g["gap"].mean())

        for asp in aspect_cols:
            vals = g[asp].astype(float).to_numpy()
            neg_mask = g["is_neg"] == 1.0
            active_neg = float(g.loc[neg_mask, asp].mean()) if neg_mask.any() else 0.0
            if np.isnan(active_neg):
                active_neg = 0.0
            severity = float(np.mean(vals * (1.0 + g["is_neg"].to_numpy())))
            priority_score = severity * (0.5 + neg_rate) * conf
            rows.append(
                {
                    "parent_asin": asin,
                    "window": win,
                    "n_reviews": n,
                    "mean_rating": round(mean_rating, 3),
                    "mean_pred_gap": round(mean_gap, 3),
                    "neg_rate": round(neg_rate, 3),
                    "aspect": asp,
                    "aspect_mean": round(float(vals.mean()), 4),
                    "neg_aspect_intensity": round(active_neg, 4),
                    "confidence_factor": round(float(conf), 4),
                    "priority_score": round(priority_score, 4),
                }
            )

    out = pd.DataFrame(rows)
    if out.empty:
        return out
    out["priority_rank"] = (
        out.groupby(["parent_asin", "window"])["priority_score"]
        .rank(ascending=False, method="min")
        .astype(int)
    )
    return out.sort_values(["parent_asin", "window", "priority_rank"]).reset_index(drop=True)


def summarize_top_aspects(priority_df: pd.DataFrame, top_k: int = 1) -> pd.DataFrame:
    """Summarize how often each aspect appears as the top-K improvement priority."""
    if priority_df.empty:
        return pd.DataFrame()
    sub = priority_df[priority_df["priority_rank"] <= top_k]
    summary = (
        sub.groupby("aspect", observed=True)
        .agg(
            unit_count=("parent_asin", "count"),
            avg_priority_score=("priority_score", "mean"),
            avg_neg_rate=("neg_rate", "mean"),
        )
        .sort_values("unit_count", ascending=False)
        .reset_index()
    )
    summary["share_of_units"] = (summary["unit_count"] / summary["unit_count"].sum()).round(4)
    return summary.round(4)
