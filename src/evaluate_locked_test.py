"""Single-Shot Locked Test Set Audit (2022 - Mar 2023) for Phase 3 (Track B).

Strictly enforces:
- Frozen hyperparameters from configs/config.yaml (alpha=0.5, gamma=0.65).
- Zero leakage: preprocessing pipeline fitted strictly on Train (2015-2020);
  only `.transform()` is applied to Test (2022-Mar 2023).
- Comprehensive evaluation: 9 metrics, Cold-Start breakdown, 2022 vs. 2023
  temporal shift, Price-leakage ablation, and 500-iteration Paired Bootstrap CI.
"""

from __future__ import annotations

import gc
import sys
import time
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml
from scipy import sparse
from sklearn.metrics import average_precision_score, f1_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from evaluate import evaluate_by_cold_start, evaluate_predictions
from features import PHASE2_ASPECT_PATTERNS, MultimodalFeaturePipeline, prepare_base_dataframe
from models import (
    MacroMaeLateFusionStacker,
    build_linear_ridge,
    build_tree_hgb,
    compute_star_sample_weights,
)
from splits import assign_split


def main() -> None:
    t0 = time.time()
    cfg = yaml.safe_load(open(ROOT / "configs" / "config.yaml", encoding="utf-8"))
    PROC = ROOT / cfg["data"]["processed_dir"]
    INTERIM = ROOT / "data" / "interim"
    MODELS_DIR = ROOT / "models" / "phase3"
    REP3 = ROOT / "reports" / "phase3"
    FIG3 = ROOT / "figures" / "phase3"
    INTERIM.mkdir(parents=True, exist_ok=True)
    REP3.mkdir(parents=True, exist_ok=True)
    FIG3.mkdir(parents=True, exist_ok=True)

    SEED = cfg["seed"]
    BEST_ALPHA = cfg["phase3_modeling"]["best_hyperparameters"]["ridge_alpha"]
    BEST_GAMMA = cfg["phase3_modeling"]["best_hyperparameters"]["star_weight_gamma"]

    print("[1/6] Loading cached Train/Val and train-fitted pipeline...", flush=True)
    df_tv = pd.read_parquet(INTERIM / "phase3_base_tv_with_price.parquet")
    train_df = df_tv[df_tv["split"] == "train"].reset_index(drop=True)
    val_df = df_tv[df_tv["split"] == "validation"].reset_index(drop=True)
    del df_tv

    pipe_path = MODELS_DIR / "pipeline_with_price_svd32.joblib"
    gc.disable()
    try:
        pipe: MultimodalFeaturePipeline = joblib.load(pipe_path)
    finally:
        gc.enable()
    print(f"      Loaded Train ({len(train_df):,}) & pipeline in {time.time() - t0:.1f}s", flush=True)

    print("[2/6] Preparing Locked Test Set (2022 - Mar 2023)...", flush=True)
    t1 = time.time()
    test_cache = INTERIM / "phase3_base_test_with_price.parquet"
    if test_cache.exists():
        test_df = pd.read_parquet(test_cache)
    else:
        reviews = pd.read_parquet(PROC / "reviews_rc.parquet")
        reviews["date"] = pd.to_datetime(reviews["timestamp"], unit="ms")
        reviews["split"] = assign_split(reviews["date"], cfg)
        test_raw = reviews[reviews["split"] == "test"].drop_duplicates(
            subset=["user_id", "parent_asin", "timestamp", "rating"]
        ).reset_index(drop=True)
        del reviews
        meta = pd.read_parquet(PROC / "meta_rc.parquet")
        test_df = prepare_base_dataframe(test_raw, meta, include_price=True)
        test_df.to_parquet(test_cache, index=False)

    y_tr = train_df["rating"].to_numpy()
    y_te = test_df["rating"].to_numpy()
    print(
        f"      Locked Test ready: {len(test_df):,} reviews ({test_df['date'].min().date()} to {test_df['date'].max().date()}) in {time.time() - t1:.1f}s",
        flush=True,
    )

    print("[3/6] Transforming feature matrices (strict transform-only on Test)...", flush=True)
    t1 = time.time()
    aspect_cols = list(PHASE2_ASPECT_PATTERNS.keys())
    X_tr_tfidf, X_te_tfidf = pipe.transform_tfidf(train_df), pipe.transform_tfidf(test_df)
    X_tr_asp = pipe.aspect_scaler_.transform(train_df[aspect_cols].to_numpy(dtype=float))
    X_te_asp = pipe.aspect_scaler_.transform(test_df[aspect_cols].to_numpy(dtype=float))
    X_tr_struct, X_te_struct = pipe.transform_structured(train_df), pipe.transform_structured(test_df)
    X_tr_text_dn, X_te_text_dn = pipe.transform_text_dense(train_df), pipe.transform_text_dense(test_df)

    X_tr_text = sparse.hstack([X_tr_tfidf, sparse.csr_matrix(X_tr_asp)]).tocsr()
    X_te_text = sparse.hstack([X_te_tfidf, sparse.csr_matrix(X_te_asp)]).tocsr()
    X_tr_mm_sp = sparse.hstack([X_tr_text, sparse.csr_matrix(X_tr_struct)]).tocsr()
    X_te_mm_sp = sparse.hstack([X_te_text, sparse.csr_matrix(X_te_struct)]).tocsr()
    X_tr_mm_dn = np.hstack([X_tr_text_dn, X_tr_struct])
    X_te_mm_dn = np.hstack([X_te_text_dn, X_te_struct])
    print(f"      Matrices transformed in {time.time() - t1:.1f}s", flush=True)

    print("[4/6] Fitting locked models on Train (2015-2020) and predicting Test...", flush=True)
    t1 = time.time()
    pred_te_b5 = build_linear_ridge(alpha=1.0, seed=SEED).fit(X_tr_tfidf, y_tr).predict(X_te_tfidf)

    sw_full = compute_star_sample_weights(y_tr, gamma=BEST_GAMMA)
    pred_te_u4 = build_linear_ridge(alpha=BEST_ALPHA, seed=SEED).fit(
        X_tr_text, y_tr, sample_weight=sw_full
    ).predict(X_te_text)

    pre_mask = (train_df["date"] < pd.Timestamp("2020-01-01")).to_numpy()
    hold_mask = ~pre_mask
    y_pre, y_hold = y_tr[pre_mask], y_tr[hold_mask]
    sw_pre = compute_star_sample_weights(y_pre, gamma=BEST_GAMMA)
    p_h_text = build_linear_ridge(alpha=BEST_ALPHA, seed=SEED).fit(
        X_tr_text[pre_mask], y_pre, sample_weight=sw_pre
    ).predict(X_tr_text[hold_mask])

    def run_locked_multimodal(X_tr_st, X_te_st, X_tr_ms, X_te_ms, X_tr_md, X_te_md):
        p_h_struct = build_tree_hgb(max_iter=150, learning_rate=0.08, seed=SEED).fit(X_tr_st[pre_mask], y_pre, sample_weight=sw_pre).predict(X_tr_st[hold_mask])
        p_h_mm_lin = build_linear_ridge(alpha=BEST_ALPHA * 2.0, seed=SEED).fit(X_tr_ms[pre_mask], y_pre, sample_weight=sw_pre).predict(X_tr_ms[hold_mask])
        p_h_mm_tree = build_tree_hgb(max_iter=150, learning_rate=0.08, seed=SEED).fit(X_tr_md[pre_mask], y_pre, sample_weight=sw_pre).predict(X_tr_md[hold_mask])

        stacker = MacroMaeLateFusionStacker(seed=SEED).fit_from_holdout_predictions(
            [p_h_text, p_h_struct, p_h_mm_lin, p_h_mm_tree], y_hold
        )
        p_te_struct = build_tree_hgb(max_iter=200, learning_rate=0.08, seed=SEED).fit(X_tr_st, y_tr, sample_weight=sw_full).predict(X_te_st)
        p_te_mm_lin = build_linear_ridge(alpha=BEST_ALPHA * 2.0, seed=SEED).fit(X_tr_ms, y_tr, sample_weight=sw_full).predict(X_te_ms)
        p_te_mm_tree = build_tree_hgb(max_iter=200, learning_rate=0.08, seed=SEED).fit(X_tr_md, y_tr, sample_weight=sw_full).predict(X_te_md)
        return stacker.predict([pred_te_u4, p_te_struct, p_te_mm_lin, p_te_mm_tree])

    pred_te_mm_with_price = run_locked_multimodal(
        X_tr_struct, X_te_struct, X_tr_mm_sp, X_te_mm_sp, X_tr_mm_dn, X_te_mm_dn
    )

    keep_num_idx = [i for i, c in enumerate(pipe.numeric_cols_) if c not in ("price_is_missing", "log_price")]
    cat_idx = list(range(len(pipe.numeric_cols_), X_tr_struct.shape[1]))
    keep_struct_idx = keep_num_idx + cat_idx
    X_tr_st_np, X_te_st_np = X_tr_struct[:, keep_struct_idx], X_te_struct[:, keep_struct_idx]
    X_tr_ms_np = sparse.hstack([X_tr_text, sparse.csr_matrix(X_tr_st_np)]).tocsr()
    X_te_ms_np = sparse.hstack([X_te_text, sparse.csr_matrix(X_te_st_np)]).tocsr()
    X_tr_md_np = np.hstack([X_tr_text_dn, X_tr_st_np])
    X_te_md_np = np.hstack([X_te_text_dn, X_te_st_np])

    pred_te_mm_no_price = run_locked_multimodal(
        X_tr_st_np, X_te_st_np, X_tr_ms_np, X_te_ms_np, X_tr_md_np, X_te_md_np
    )
    print(f"      All locked models evaluated in {time.time() - t1:.1f}s", flush=True)

    test_rows = [
        evaluate_predictions("B5_tfidf_ridge_ref", y_te, pred_te_b5),
        evaluate_predictions("U4_tuned_text_aspects_only", y_te, pred_te_u4),
        evaluate_predictions("M_ablation_multimodal_WITHOUT_price", y_te, pred_te_mm_no_price),
        evaluate_predictions("M_final_tuned_multimodal_WITH_price", y_te, pred_te_mm_with_price),
    ]
    df_test_res = pd.DataFrame(test_rows).set_index("model").round(4)
    df_test_res.to_csv(REP3 / "phase3_test_results.csv")

    print("[5/6] Running Cold-Start, Temporal Shift & 500-iter Bootstrap CI...", flush=True)
    t1 = time.time()
    train_products = set(train_df["parent_asin"])
    seen_mask_te = test_df["parent_asin"].isin(train_products)
    df_test_cs = pd.concat([
        evaluate_by_cold_start("B5_tfidf_ridge_ref", y_te, pred_te_b5, seen_mask_te),
        evaluate_by_cold_start("U4_tuned_text_aspects_only", y_te, pred_te_u4, seen_mask_te),
        evaluate_by_cold_start("M_final_tuned_multimodal", y_te, pred_te_mm_with_price, seen_mask_te),
    ]).round(4)
    df_test_cs.to_csv(REP3 / "phase3_test_coldstart.csv")

    test_years = test_df["date"].dt.year.to_numpy()
    temp_rows = []
    for yr in sorted(np.unique(test_years)):
        ymask = (test_years == yr)
        for m_name, p_arr in [
            ("B5_tfidf_ridge_ref", pred_te_b5),
            ("U4_tuned_text_aspects_only", pred_te_u4),
            ("M_final_tuned_multimodal", pred_te_mm_with_price),
        ]:
            r = evaluate_predictions(m_name, y_te[ymask], p_arr[ymask])
            r["test_year"] = int(yr)
            r["n_reviews"] = int(ymask.sum())
            temp_rows.append(r)
    df_test_temp = pd.DataFrame(temp_rows).set_index(["test_year", "model"]).round(4)
    df_test_temp.to_csv(REP3 / "phase3_test_temporal_shift.csv")

    rng = np.random.default_rng(SEED)
    n_te = len(y_te)
    y_te_int = y_te.astype(int)
    is_neg_te = (y_te <= 2).astype(int)
    p_b5_c = np.clip(pred_te_b5, 1.0, 5.0)
    p_u4_c = np.clip(pred_te_u4, 1.0, 5.0)
    p_mm_c = np.clip(pred_te_mm_with_price, 1.0, 5.0)

    boot_te = {m: {"macro_MAE": [], "MAE": [], "F1_neg": [], "PR_AUC_neg": []} for m in ["B5", "U4", "MM", "Delta_MM_vs_B5", "Delta_MM_vs_U4"]}
    for _ in range(500):
        idx = rng.integers(0, n_te, size=n_te)
        yt, yti, yn = y_te[idx], y_te_int[idx], is_neg_te[idx]
        res_iter = {}
        for tag, parr in [("B5", p_b5_c[idx]), ("U4", p_u4_c[idx]), ("MM", p_mm_c[idx])]:
            ae = np.abs(parr - yt)
            m_mae = float(np.mean([ae[yti == s].mean() for s in range(1, 6)]))
            mae = float(ae.mean())
            f1 = float(f1_score(yn, parr < 2.5, zero_division=0))
            ap = float(average_precision_score(yn, -parr))
            for k, val in [("macro_MAE", m_mae), ("MAE", mae), ("F1_neg", f1), ("PR_AUC_neg", ap)]:
                boot_te[tag][k].append(val)
            res_iter[tag] = {"macro_MAE": m_mae, "MAE": mae, "F1_neg": f1, "PR_AUC_neg": ap}
        for k in ["macro_MAE", "MAE", "F1_neg", "PR_AUC_neg"]:
            boot_te["Delta_MM_vs_B5"][k].append(res_iter["MM"][k] - res_iter["B5"][k])
            boot_te["Delta_MM_vs_U4"][k].append(res_iter["MM"][k] - res_iter["U4"][k])

    boot_rows = []
    for tag, d in boot_te.items():
        row = {"comparison": tag}
        for k, arr in d.items():
            arr = np.asarray(arr)
            lo, hi = np.percentile(arr, [2.5, 97.5])
            row[f"{k}_mean"] = round(float(arr.mean()), 4)
            row[f"{k}_95CI"] = f"[{lo:.4f}, {hi:.4f}]"
        boot_rows.append(row)
    df_test_boot = pd.DataFrame(boot_rows).set_index("comparison")
    df_test_boot.to_csv(REP3 / "phase3_test_bootstrap_ci.csv")
    print(f"      Subgroups & Bootstrap completed in {time.time() - t1:.1f}s", flush=True)

    print("[6/6] Saving final benchmark figure...", flush=True)
    df_val_abl = pd.read_csv(REP3 / "phase3_price_leakage_and_ablation_val.csv", index_col="model")
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.3))

    ax = axes[0]
    models_plot = ["B5 Reference", "U4 Tuned Text", "Multimodal (No Price)", "Final Multimodal"]
    val_scores = [
        0.7240,
        df_val_abl.loc["U4_tuned_text_aspects_only", "macro_MAE"],
        df_val_abl.loc["M_ablation_multimodal_WITHOUT_price", "macro_MAE"],
        df_val_abl.loc["M_final_tuned_multimodal_WITH_price", "macro_MAE"],
    ]
    test_scores = [
        df_test_res.loc["B5_tfidf_ridge_ref", "macro_MAE"],
        df_test_res.loc["U4_tuned_text_aspects_only", "macro_MAE"],
        df_test_res.loc["M_ablation_multimodal_WITHOUT_price", "macro_MAE"],
        df_test_res.loc["M_final_tuned_multimodal_WITH_price", "macro_MAE"],
    ]
    x = np.arange(len(models_plot))
    w = 0.36
    b1 = ax.bar(x - w/2, val_scores, width=w, label="Validation (2021)", color="#60a5fa")
    b2 = ax.bar(x + w/2, test_scores, width=w, label="Locked Test (2022-2023)", color="#047857")
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2, h + 0.008, f"{h:.4f}", ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(x)
    ax.set_xticklabels(models_plot, rotation=12, fontsize=8.5)
    ax.set_ylabel("macro-MAE (lower is better)")
    ax.set_ylim(0, max(max(val_scores), max(test_scores)) + 0.12)
    ax.set_title("Validation vs. Locked Test Set Performance", loc="left")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=False)

    ax = axes[1]
    cs_models = ["B5_tfidf_ridge_ref", "U4_tuned_text_aspects_only", "M_final_tuned_multimodal"]
    cs_labels = ["B5 Reference", "U4 Tuned Text", "Final Multimodal"]
    seen_vals = [df_test_cs.loc[f"{m} [Seen]", "macro_MAE"] for m in cs_models]
    cold_vals = [df_test_cs.loc[f"{m} [Cold-Start]", "macro_MAE"] for m in cs_models]
    x2 = np.arange(len(cs_labels))
    b3 = ax.bar(x2 - w/2, seen_vals, width=w, label="Seen Products", color="#3b82f6")
    b4 = ax.bar(x2 + w/2, cold_vals, width=w, label="Cold-Start Products (~59%)", color="#f59e0b")
    for bar in list(b3) + list(b4):
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2, h + 0.008, f"{h:.4f}", ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(x2)
    ax.set_xticklabels(cs_labels, fontsize=8.5)
    ax.set_ylabel("Test macro-MAE (lower is better)")
    ax.set_ylim(0, max(cold_vals) + 0.12)
    ax.set_title("Locked Test Generalization: Seen vs. Cold-Start", loc="left")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=False)

    plt.tight_layout()
    plt.savefig(FIG3 / "fig_phase3_test_benchmark.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    print("\n================ LOCKED TEST RESULTS (2022 - MAR 2023) ================")
    print(df_test_res[["macro_MAE", "MAE", "RMSE", "R2", "F1_neg", "ROC_AUC_neg", "PR_AUC_neg"]].to_string())
    print("\n================ COLD-START BREAKDOWN (TEST SET) ======================")
    print(df_test_cs[["n_samples", "macro_MAE", "MAE", "RMSE", "R2", "F1_neg", "PR_AUC_neg"]].to_string())
    print("\n================ TEMPORAL SHIFT (2022 vs 2023) ========================")
    print(df_test_temp[["n_reviews", "macro_MAE", "MAE", "F1_neg", "PR_AUC_neg"]].to_string())
    print("\n================ PAIRED BOOTSTRAP 95% CI (TEST SET) ===================")
    print(df_test_boot.to_string())
    print(f"\nDONE! Total runtime: {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
