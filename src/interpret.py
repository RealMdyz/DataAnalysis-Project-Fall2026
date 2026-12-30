"""Model interpretability utilities for Phase 4 (Track B).

Extracts global feature/aspect attributions from linear components and produces
per-review local driver summaries without touching locked test splits.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import sparse


def top_tfidf_drivers(
    vectorizer,
    coef: np.ndarray,
    n_vocab: int,
    top_k: int = 25,
) -> pd.DataFrame:
    """Return highest positive and negative n-gram weights from the text slice."""
    feature_names = np.asarray(vectorizer.get_feature_names_out())
    weights = np.asarray(coef[:n_vocab], dtype=float)
    neg_idx = np.argsort(weights)[:top_k]
    pos_idx = np.argsort(weights)[-top_k:][::-1]

    rows = []
    for rank, i in enumerate(neg_idx, start=1):
        rows.append({"direction": "negative_rating", "rank": rank, "term": feature_names[i], "weight": round(float(weights[i]), 5)})
    for rank, i in enumerate(pos_idx, start=1):
        rows.append({"direction": "positive_rating", "rank": rank, "term": feature_names[i], "weight": round(float(weights[i]), 5)})
    return pd.DataFrame(rows)


def aspect_attribution_table(
    aspect_cols: list[str],
    coef_aspects: np.ndarray,
    df_aspects: pd.DataFrame,
) -> pd.DataFrame:
    """Combine model aspect weights with observed mean/negative-review intensity."""
    rows = []
    neg_mask = df_aspects.index  # caller can pass filtered frame if needed
    _ = neg_mask
    for col, w in zip(aspect_cols, coef_aspects):
        s = df_aspects[col].astype(float)
        rows.append(
            {
                "aspect": col,
                "model_weight": round(float(w), 5),
                "mean_intensity": round(float(s.mean()), 4),
                "std_intensity": round(float(s.std()), 4),
            }
        )
    return pd.DataFrame(rows).sort_values("model_weight")


def local_linear_contributions(
    X_row: sparse.spmatrix,
    vectorizer,
    coef: np.ndarray,
    n_vocab: int,
    top_n: int = 5,
) -> dict[str, list[tuple[str, float]]]:
    """Compute top negative and positive token contributions for a single review."""
    row_csr = X_row.tocsr()
    cols = row_csr.indices
    vals = row_csr.data
    mask = cols < n_vocab
    cols = cols[mask]
    vals = vals[mask]
    contribs = vals * coef[cols]
    if len(contribs) == 0:
        return {"neg_drivers": [], "pos_drivers": []}
    names = vectorizer.get_feature_names_out()
    order = np.argsort(contribs)
    neg = [(str(names[cols[i]]), round(float(contribs[i]), 4)) for i in order[:top_n] if contribs[i] < 0]
    pos = [(str(names[cols[i]]), round(float(contribs[i]), 4)) for i in order[::-1][:top_n] if contribs[i] > 0]
    return {"neg_drivers": neg, "pos_drivers": pos}
