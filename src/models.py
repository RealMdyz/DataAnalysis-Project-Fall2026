"""Fast Model families and Multimodal Fusion architectures for Phase 3 (Track B)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge, SGDRegressor
from sklearn.neural_network import MLPRegressor


def build_linear_ridge(alpha: float = 5.0, seed: int = 42) -> Ridge:
    return Ridge(alpha=alpha, solver="lsqr", tol=1e-3, max_iter=200, random_state=seed)


def build_linear_elasticnet(alpha: float = 1e-5, l1_ratio: float = 0.15, seed: int = 42) -> SGDRegressor:
    return SGDRegressor(
        loss="squared_error",
        penalty="elasticnet",
        alpha=alpha,
        l1_ratio=l1_ratio,
        max_iter=10,
        tol=1e-3,
        random_state=seed,
    )


def build_tree_hgb(
    max_iter: int = 200,
    learning_rate: float = 0.08,
    max_leaf_nodes: int = 31,
    min_samples_leaf: int = 50,
    l2_regularization: float = 1.0,
    seed: int = 42,
) -> HistGradientBoostingRegressor:
    return HistGradientBoostingRegressor(
        max_iter=max_iter,
        learning_rate=learning_rate,
        max_leaf_nodes=max_leaf_nodes,
        min_samples_leaf=min_samples_leaf,
        l2_regularization=l2_regularization,
        random_state=seed,
    )


def build_neural_mlp(
    hidden_layer_sizes: tuple[int, ...] = (64, 32),
    alpha: float = 1e-3,
    learning_rate_init: float = 1.5e-3,
    max_iter: int = 10,
    seed: int = 42,
) -> MLPRegressor:
    return MLPRegressor(
        hidden_layer_sizes=hidden_layer_sizes,
        activation="relu",
        solver="adam",
        alpha=alpha,
        batch_size=4096,
        learning_rate_init=learning_rate_init,
        max_iter=max_iter,
        early_stopping=True,
        validation_fraction=0.1,
        n_iter_no_change=2,
        random_state=seed,
    )


@dataclass
class TemporalLateFusionStacker:
    """Fast leakage-safe temporal meta-learner combining unimodal & multimodal experts."""

    meta_alpha: float = 10.0
    seed: int = 42
    meta_model_: Ridge | None = None
    weights_: np.ndarray | None = None
    intercept_: float = 0.0

    def fit_meta_weights_from_matrices(
        self,
        pre_mask: np.ndarray,
        y_tr: np.ndarray,
        X_text_sp,
        X_struct,
        X_mm_sp,
        X_mm_dn,
    ) -> "TemporalLateFusionStacker":
        meta_mask = ~pre_mask
        y_sub_tr = y_tr[pre_mask]
        y_sub_meta = y_tr[meta_mask]

        m_text = build_linear_ridge(alpha=1.0, seed=self.seed).fit(X_text_sp[pre_mask], y_sub_tr)
        p_text = np.clip(m_text.predict(X_text_sp[meta_mask]), 1.0, 5.0)

        m_struct = build_tree_hgb(max_iter=120, seed=self.seed).fit(X_struct[pre_mask], y_sub_tr)
        p_struct = np.clip(m_struct.predict(X_struct[meta_mask]), 1.0, 5.0)

        m_mm_lin = build_linear_ridge(alpha=5.0, seed=self.seed).fit(X_mm_sp[pre_mask], y_sub_tr)
        p_mm_lin = np.clip(m_mm_lin.predict(X_mm_sp[meta_mask]), 1.0, 5.0)

        m_mm_tree = build_tree_hgb(max_iter=120, seed=self.seed).fit(X_mm_dn[pre_mask], y_sub_tr)
        p_mm_tree = np.clip(m_mm_tree.predict(X_mm_dn[meta_mask]), 1.0, 5.0)

        m_mm_mlp = build_neural_mlp(max_iter=8, seed=self.seed).fit(X_mm_dn[pre_mask], y_sub_tr)
        p_mm_mlp = np.clip(m_mm_mlp.predict(X_mm_dn[meta_mask]), 1.0, 5.0)

        Z_meta = np.column_stack([p_text, p_struct, p_mm_lin, p_mm_tree, p_mm_mlp])
        self.meta_model_ = Ridge(alpha=self.meta_alpha, positive=True, random_state=self.seed)
        self.meta_model_.fit(Z_meta, y_sub_meta)
        self.weights_ = self.meta_model_.coef_.copy()
        self.intercept_ = float(self.meta_model_.intercept_)
        return self

    def predict(self, expert_preds_list: list[np.ndarray]) -> np.ndarray:
        Z = np.column_stack([np.clip(p, 1.0, 5.0) for p in expert_preds_list])
        return self.meta_model_.predict(Z)


def compute_star_sample_weights(y: np.ndarray, gamma: float = 0.4) -> np.ndarray:
    """Compute normalized inverse-frequency sample weights per star rating (1..5)."""
    y_int = np.asarray(y, dtype=int)
    if gamma <= 0.0:
        return np.ones(len(y_int), dtype=float)
    counts = np.bincount(y_int, minlength=6)[1:6].astype(float)
    inv_freq = (counts.sum() / (5.0 * np.maximum(counts, 1.0))) ** gamma
    weights = inv_freq[y_int - 1]
    return weights / np.mean(weights)


@dataclass
class MacroMaeLateFusionStacker:
    """Leakage-safe temporal meta-learner optimizing macro-MAE directly on 2020 holdout."""

    seed: int = 42
    weights_: np.ndarray | None = None
    bias_: float = 0.0

    def fit_from_holdout_predictions(
        self,
        expert_preds_holdout: list[np.ndarray],
        y_holdout: np.ndarray,
    ) -> "MacroMaeLateFusionStacker":
        from scipy.optimize import minimize
        from evaluate import compute_macro_mae

        Z = np.column_stack([np.clip(p, 1.0, 5.0) for p in expert_preds_holdout])
        k = Z.shape[1]

        def loss_fn(params: np.ndarray) -> float:
            w = params[:k]
            b = params[k]
            pred = np.clip(Z @ w + b, 1.0, 5.0)
            return compute_macro_mae(y_holdout, pred)

        init_params = np.append(np.full(k, 1.0 / k), 0.0)
        bounds = [(0.0, 1.5)] * k + [(-0.5, 0.5)]
        res = minimize(loss_fn, init_params, method="SLSQP", bounds=bounds, options={"maxiter": 200})
        self.weights_ = res.x[:k].copy()
        self.bias_ = float(res.x[k])
        return self

    def predict(self, expert_preds_list: list[np.ndarray]) -> np.ndarray:
        Z = np.column_stack([np.clip(p, 1.0, 5.0) for p in expert_preds_list])
        return np.clip(Z @ self.weights_ + self.bias_, 1.0, 5.0)
