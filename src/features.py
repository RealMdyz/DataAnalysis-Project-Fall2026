"""Leakage-safe feature engineering pipeline for Phase 3 (Track B: Multimodal).

Strictly separates `fit` (on Train 2015-2020 only) from `transform` (on Val/Test)
to prevent preprocessing leakage across:
1. Structured metadata & temporal features (price + missing flag, subgroup, store,
   verified purchase, image count, holiday season, review length, and train-only
   product/store/subgroup rating priors).
2. Textual representations (TF-IDF + fast TruncatedSVD components + Phase 2 aspect
   lexicon intensities).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from text_utils import clean_text

PHASE2_ASPECT_PATTERNS = {
    "aspect_rc_car_performance": re.compile(
        r"\b(?:car|cars|truck|tire|tires|wheel|wheels|speed|fast|drive|driving|steering|motor|terrain|offroad|off-road)\b",
        re.I,
    ),
    "aspect_value_price_shipping": re.compile(
        r"\b(?:price|money|worth|cheap|expensive|value|shipping|box|arrived|return|refund|seller|cost|quality)\b",
        re.I,
    ),
    "aspect_drone_flight_camera": re.compile(
        r"\b(?:drone|fly|flying|flight|camera|video|photo|hover|propeller|blade|wind|altitude|controller|remote|range|signal)\b",
        re.I,
    ),
    "aspect_battery_charging": re.compile(
        r"\b(?:battery|batteries|charge|charging|charger|usb|life|die|died|dead|minute|minutes|power|plug)\b",
        re.I,
    ),
    "aspect_gift_kids_engagement": re.compile(
        r"\b(?:son|daughter|kid|kids|gift|christmas|birthday|grandson|love|loved|loves|fun|play|playing|year old)\b",
        re.I,
    ),
}


def parse_subgroup(categories_str: str) -> str:
    try:
        cats = json.loads(categories_str) if isinstance(categories_str, str) else []
        return (cats + [None] * 3)[2] or "(none)"
    except Exception:
        return "(none)"


def prepare_base_dataframe(
    reviews_df: pd.DataFrame,
    meta_df: pd.DataFrame,
    include_price: bool = True,
) -> pd.DataFrame:
    """Merge review and product metadata using fast vectorized operations (zero leakage)."""
    meta_cols = ["parent_asin", "categories"]
    for c in ["price", "store", "average_rating", "rating_number"]:
        if c in meta_df.columns:
            meta_cols.append(c)

    meta_sub = meta_df[meta_cols].drop_duplicates(subset=["parent_asin"]).copy()
    meta_sub["subgroup"] = meta_sub["categories"].map(parse_subgroup)
    meta_sub = meta_sub.drop(columns=["categories"])

    df = reviews_df.merge(meta_sub, on="parent_asin", how="left")
    df["subgroup"] = df["subgroup"].fillna("(none)")
    df["store"] = df["store"].fillna("(unknown)") if "store" in df.columns else "(unknown)"

    raw_text = df["text"].fillna("").astype(str)
    if "clean" not in df.columns:
        df["clean"] = raw_text.map(clean_text)

    clean_s = df["clean"].fillna("").astype(str)
    df["char_len"] = clean_s.str.len()
    if "words" not in df.columns:
        df["words"] = clean_s.str.split().str.len()

    df["title_len"] = df["title"].fillna("").astype(str).str.len() if "title" in df.columns else 0
    df["exclamation_count"] = raw_text.str.count("!")
    df["question_count"] = raw_text.str.count(r"\?")
    df["upper_ratio"] = raw_text.str.count(r"[A-Z]") / np.maximum(raw_text.str.len(), 1)

    df["verified_int"] = df["verified_purchase"].fillna(False).astype(int) if "verified_purchase" in df.columns else 0
    df["has_image"] = (df["n_images"].fillna(0) > 0).astype(int) if "n_images" in df.columns else 0
    df["log_words"] = np.log1p(df["words"])
    df["log_char_len"] = np.log1p(df["char_len"])

    dt = pd.to_datetime(df["timestamp"], unit="ms")
    df["review_month"] = dt.dt.month
    df["month_sin"] = np.sin(2 * np.pi * df["review_month"] / 12.0)
    df["month_cos"] = np.cos(2 * np.pi * df["review_month"] / 12.0)
    df["is_q4_holiday"] = df["review_month"].isin([10, 11, 12]).astype(int)

    if include_price and "price" in df.columns:
        price_num = pd.to_numeric(df["price"], errors="coerce")
        df["price_is_missing"] = price_num.isna().astype(int)
        df["price_raw"] = price_num
    else:
        df["price_is_missing"] = 1
        df["price_raw"] = np.nan

    denom = np.maximum(df["words"].to_numpy(), 1)
    for col, pattern in PHASE2_ASPECT_PATTERNS.items():
        df[col] = clean_s.str.count(pattern).to_numpy() / denom

    return df


@dataclass
class MultimodalFeaturePipeline:
    """Leakage-safe feature builder supporting Structured, Text, and Multimodal modes."""

    include_price: bool = True
    tfidf_max_features: int = 200_000
    tfidf_min_df: int = 5
    svd_components: int = 32
    random_state: int = 42

    global_mean_: float = 0.0
    subgroup_prior_: pd.Series = field(default_factory=pd.Series)
    store_prior_: pd.Series = field(default_factory=pd.Series)
    product_prior_: pd.Series = field(default_factory=pd.Series)
    product_count_: pd.Series = field(default_factory=pd.Series)

    num_imputer_: SimpleImputer = field(default_factory=lambda: SimpleImputer(strategy="median"))
    num_scaler_: StandardScaler = field(default_factory=StandardScaler)
    ohe_: OneHotEncoder = field(
        default_factory=lambda: OneHotEncoder(handle_unknown="ignore", min_frequency=50, sparse_output=False)
    )
    tfidf_: TfidfVectorizer | None = None
    svd_tfidf_: TfidfVectorizer | None = None
    svd_: TruncatedSVD | None = None
    aspect_scaler_: StandardScaler = field(default_factory=StandardScaler)
    numeric_cols_: list[str] = field(default_factory=list)

    def _compute_smoothed_prior(self, df: pd.DataFrame, group_col: str, smoothing: float = 10.0) -> pd.Series:
        stats = df.groupby(group_col)["rating"].agg(["sum", "count"])
        return (stats["sum"] + smoothing * self.global_mean_) / (stats["count"] + smoothing)

    def fit(self, train_df: pd.DataFrame) -> "MultimodalFeaturePipeline":
        y = train_df["rating"].to_numpy(dtype=float)
        self.global_mean_ = float(np.mean(y))

        self.subgroup_prior_ = self._compute_smoothed_prior(train_df, "subgroup", smoothing=10.0)
        self.store_prior_ = self._compute_smoothed_prior(train_df, "store", smoothing=15.0)
        self.product_prior_ = self._compute_smoothed_prior(train_df, "parent_asin", smoothing=10.0)
        self.product_count_ = train_df.groupby("parent_asin")["rating"].size()

        num_df = self._extract_raw_structured_numeric(train_df)
        self.numeric_cols_ = list(num_df.columns)
        imputed = self.num_imputer_.fit_transform(num_df)
        self.num_scaler_.fit(imputed)
        self.ohe_.fit(train_df[["subgroup"]])

        # Full TF-IDF for linear/sparse models (Train only)
        self.tfidf_ = TfidfVectorizer(
            min_df=self.tfidf_min_df,
            max_features=self.tfidf_max_features,
            ngram_range=(1, 2),
            sublinear_tf=True,
            lowercase=True,
        )
        self.tfidf_.fit(train_df["clean"])

        # Fast compact TF-IDF + TruncatedSVD for dense models (Trees / MLP)
        self.svd_tfidf_ = TfidfVectorizer(
            min_df=10,
            max_features=35_000,
            ngram_range=(1, 2),
            sublinear_tf=True,
            lowercase=True,
        )
        X_svd_tr = self.svd_tfidf_.fit_transform(train_df["clean"])
        self.svd_ = TruncatedSVD(
            n_components=self.svd_components,
            n_iter=2,
            random_state=self.random_state,
        )
        self.svd_.fit(X_svd_tr)

        aspect_cols = list(PHASE2_ASPECT_PATTERNS.keys())
        self.aspect_scaler_.fit(train_df[aspect_cols].to_numpy(dtype=float))
        return self

    def _extract_raw_structured_numeric(self, df: pd.DataFrame) -> pd.DataFrame:
        out = pd.DataFrame(index=df.index)
        out["verified_int"] = df["verified_int"].to_numpy(dtype=float)
        out["has_image"] = df["has_image"].to_numpy(dtype=float)
        out["log_words"] = df["log_words"].to_numpy(dtype=float)
        out["log_char_len"] = df["log_char_len"].to_numpy(dtype=float)
        out["title_len"] = df["title_len"].to_numpy(dtype=float)
        out["exclamation_count"] = df["exclamation_count"].to_numpy(dtype=float)
        out["question_count"] = df["question_count"].to_numpy(dtype=float)
        out["upper_ratio"] = df["upper_ratio"].to_numpy(dtype=float)
        out["month_sin"] = df["month_sin"].to_numpy(dtype=float)
        out["month_cos"] = df["month_cos"].to_numpy(dtype=float)
        out["is_q4_holiday"] = df["is_q4_holiday"].to_numpy(dtype=float)

        sub_p = df["subgroup"].map(self.subgroup_prior_).fillna(self.global_mean_)
        out["train_subgroup_prior"] = sub_p.to_numpy(dtype=float)
        out["train_store_prior"] = df["store"].map(self.store_prior_).fillna(sub_p).to_numpy(dtype=float)
        out["train_product_prior"] = df["parent_asin"].map(self.product_prior_).fillna(sub_p).to_numpy(dtype=float)
        out["train_product_log_count"] = np.log1p(
            df["parent_asin"].map(self.product_count_).fillna(0.0).to_numpy(dtype=float)
        )

        if self.include_price:
            out["price_is_missing"] = df["price_is_missing"].to_numpy(dtype=float)
            out["log_price"] = np.log1p(np.maximum(df["price_raw"].to_numpy(dtype=float), 0.0))

        return out

    def transform_structured(self, df: pd.DataFrame) -> np.ndarray:
        """Dense matrix of structured & metadata features only (zero raw text)."""
        num_df = self._extract_raw_structured_numeric(df)[self.numeric_cols_]
        X_num = self.num_scaler_.transform(self.num_imputer_.transform(num_df))
        X_cat = self.ohe_.transform(df[["subgroup"]])
        return np.hstack([X_num, X_cat])

    def transform_tfidf(self, df: pd.DataFrame) -> sparse.csr_matrix:
        """High-dimensional sparse TF-IDF matrix (for linear models)."""
        return self.tfidf_.transform(df["clean"])

    def transform_text_dense(self, df: pd.DataFrame) -> np.ndarray:
        """Compact dense text matrix: TruncatedSVD + scaled Phase 2 aspect intensities."""
        X_svd = self.svd_.transform(self.svd_tfidf_.transform(df["clean"]))
        aspect_cols = list(PHASE2_ASPECT_PATTERNS.keys())
        X_asp = self.aspect_scaler_.transform(df[aspect_cols].to_numpy(dtype=float))
        return np.hstack([X_svd, X_asp])

    def transform_text_sparse_with_aspects(self, df: pd.DataFrame) -> sparse.csr_matrix:
        """Sparse TF-IDF + Phase 2 aspect features (Text-only full representation)."""
        X_tfidf = self.transform_tfidf(df)
        aspect_cols = list(PHASE2_ASPECT_PATTERNS.keys())
        X_asp = self.aspect_scaler_.transform(df[aspect_cols].to_numpy(dtype=float))
        return sparse.hstack([X_tfidf, sparse.csr_matrix(X_asp)]).tocsr()

    def transform_multimodal_sparse(self, df: pd.DataFrame) -> sparse.csr_matrix:
        """Early Fusion sparse matrix: Text (TF-IDF + Aspects) + Structured metadata."""
        X_text = self.transform_text_sparse_with_aspects(df)
        X_struct = self.transform_structured(df)
        return sparse.hstack([X_text, sparse.csr_matrix(X_struct)]).tocsr()

    def transform_multimodal_dense(self, df: pd.DataFrame) -> np.ndarray:
        """Early Fusion dense matrix: SVD Text + Aspects + Structured metadata (for Trees/MLP)."""
        X_text = self.transform_text_dense(df)
        X_struct = self.transform_structured(df)
        return np.hstack([X_text, X_struct])


def load_or_build_train_val_bundle(root_dir, cfg, include_price: bool = True, svd_components: int = 32):
    """Cache prepared train/val dataframes and fitted pipeline locally (git-ignored) for fast runs."""
    import joblib
    from pathlib import Path
    from splits import assign_split

    root = Path(root_dir)
    proc_dir = root / cfg["data"]["processed_dir"]
    interim_dir = root / "data" / "interim"
    models_dir = root / "models" / "phase3"
    interim_dir.mkdir(parents=True, exist_ok=True)
    models_dir.mkdir(parents=True, exist_ok=True)

    tag = "with_price" if include_price else "no_price"
    base_cache = interim_dir / f"phase3_base_tv_{tag}.parquet"
    pipe_cache = models_dir / f"pipeline_{tag}_svd{svd_components}.joblib"

    if base_cache.exists():
        df_all = pd.read_parquet(base_cache)
    else:
        reviews = pd.read_parquet(proc_dir / "reviews_rc.parquet").drop_duplicates().reset_index(drop=True)
        meta = pd.read_parquet(proc_dir / "meta_rc.parquet")
        reviews["date"] = pd.to_datetime(reviews["timestamp"], unit="ms")
        reviews["split"] = assign_split(reviews["date"], cfg)
        reviews = reviews[reviews["split"].isin(["train", "validation"])].reset_index(drop=True)
        df_all = prepare_base_dataframe(reviews, meta, include_price=include_price)
        df_all.to_parquet(base_cache, index=False)

    train_df = df_all[df_all["split"] == "train"].reset_index(drop=True)
    val_df = df_all[df_all["split"] == "validation"].reset_index(drop=True)

    if pipe_cache.exists():
        import gc
        gc.disable()
        try:
            pipe = joblib.load(pipe_cache)
        finally:
            gc.enable()
    else:
        pipe = MultimodalFeaturePipeline(
            include_price=include_price,
            svd_components=svd_components,
            random_state=cfg["seed"],
        )
        pipe.fit(train_df)
        joblib.dump(pipe, pipe_cache)

    return train_df, val_df, pipe
