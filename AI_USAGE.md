<div dir="rtl">

# گزارش استفاده از هوش مصنوعی

طبق بخش ۱۲ سند پروژه، برای هر استفاده نام ابزار، هدف، پرامپت یا روش اصلی، نحوه‌ی اعتبارسنجی و محدودیت‌ها ثبت می‌شود.

## ابزارها

| ابزار | نقش کلی در پروژه |
|---|---|
| Claude (Anthropic) | راهنمای روش، توضیح مفاهیم، پیش‌نویس کد و متن؛ تصمیم‌ها و اجرای کد با دانشجو است |

## روش کلی

- پیش از هر مرحله، مفهوم و تله‌های آن توضیح داده می‌شود؛ تصمیم نهایی با دانشجوست.
- کد پیشنهادی را دانشجو خودش اجرا می‌کند و خروجی‌ها را بررسی و تفسیر می‌کند.
- هر عدد گزارش از خروجی کد اجراشده می‌آید، نه از متن تولیدشده.

## ثبت جلسه‌ها

| تاریخ | ابزار | هدف | پرامپت یا روش اصلی | اعتبارسنجی | محدودیت |
|---|---|---|---|---|---|
| ۲۱ مهر ۱۴۰۵ | Claude | مرور سند پروژه، مقایسه‌ی مسیرها، صورت‌بندی سؤال | خلاصه‌ی سند و بحث روی ایده‌ی «اولویت‌بندی بهبود محصول» | تطبیق با متن سند پروژه | سؤال نهایی بعد از دیدن داده بازبینی می‌شود |
| ۲۱ مهر ۱۴۰۵ | Claude | ساخت اسکلت مخزن | ساختار پیشنهادی بخش ۱۱ سند | بررسی دستی فایل‌ها | — |
| ۲۱ مهر ۱۴۰۵ | Claude | خلاصه‌ی صفحه‌ی رسمی داده و آموزش مفاهیم منشأ داده (مشاهده‌ای بودن، واحد مشاهده، خودگزینی، `parent_asin`) | خواندن صفحه‌ی رسمی Amazon Reviews'23 و توضیح مفهومی | تطبیق ارقام با صفحه‌ی رسمی؛ توضیح مفاهیم به زبان خودم | مجوز داده هنوز بررسی نشده |
| ۲۲ و ۲۳ مهر ۱۴۰۵ | Claude | نوشتن اسکریپت دانلود (`src/download_data.py`) و اسکریپت بررسی دسته (`src/scan_category.py`)؛ بررسی مجوز داده | توضیح نیاز (دانلود قابل‌ادامه با ثبت اثر انگشت؛ شمارش محصولات کنترل از راه دور با دو تعریف) | اجرای هر دو اسکریپت روی سیستم خودم؛ تطبیق تعداد محصولات و نقدها با صفحه‌ی رسمی (۸۹۰ هزار محصول، ۱۶٫۳ میلیون نقد) | تعریف کنترل از راه دور به درستی دسته‌بندی آمازون وابسته است؛ قطعات یدکی هنوز بررسی نشده |
| ۲۳ مهر ۱۴۰۵ | Claude | نوشتن اسکریپت ساخت زیرمجموعه (`src/build_subset.py`) و نوت‌بوک ممیزی ساختار (`notebooks/01_structure_audit.ipynb`)؛ توضیح خروجی‌ها و پیش‌نویس جمع‌بندی | توضیح نیاز و پرسیدن معنی هر جدول خروجی | اجرای اسکریپت و نوت‌بوک روی سیستم خودم؛ تطبیق تعداد محصول و نقد زیرمجموعه با شمارش تسک ۳ (۷۱٬۰۴۶ و ۸۶۲٬۴۴۴)؛ مرور تک‌تک خروجی‌ها | برچسب زیرشاخه‌های آمازون دقیق نیست؛ ناقص بودن داده‌ی ۲۰۲۳ فرضیه است و هنوز تأیید نشده |
| ۲۳ مهر ۱۴۰۵ | Claude | نوشتن نوت‌بوک ممیزی کیفیت (`notebooks/02_data_quality.ipynb`)، پیشنهاد تصمیم برای هر مشکل و پیش‌نویس جمع‌بندی | توضیح الزامات سند (گمشده، تکراری، ناممکن، نوع، پرت) و پرسیدن معنی جدول‌ها | اجرای نوت‌بوک روی سیستم خودم؛ نگاه به نمونه‌های تکراری، پرت‌ها و کاربران پرنقد | تصمیم‌ها اولیه‌اند و در فاز ۲ با خواندن نمونه‌ها بازبینی می‌شوند |
| ۲۳ مهر ۱۴۰۵ | Claude | نوشتن نوت‌بوک ممیزی چندوجهی (`notebooks/03_multimodal_audit.ipynb`)، مقایسه‌ی گزینه‌های وجه دوم و پیش‌نویس جمع‌بندی | توضیح الزامات چندوجهی سند و پرسیدن معنی جدول دسترس‌پذیری | اجرای نوت‌بوک روی سیستم خودم؛ انتخاب وجه‌ها (متن، زمان، اطلاعات ساخت‌یافته) پس از دیدن نمودارها | علت گمشدگی قیمت فرضیه است و تأیید نشده |
| ۳۰ مهر ۱۴۰۵ | Claude | نوشتن تابع پاک‌سازی متن (`src/text_utils.py`) و نوت‌بوک ممیزی متن (`notebooks/04_text_audit.ipynb`)؛ پیش‌نویس جمع‌بندی | توضیح الزامات ممیزی متن سند؛ روش کلمات متمایز با نسبت لگاریتمی | اجرای نوت‌بوک روی سیستم خودم؛ خواندن نمونه‌ی نقدهای کوتاه، بلند و غیرانگلیسی | تشخیص زبان تقریبی است؛ کلمات متمایز فقط نگاه اکتشافی‌اند، نه روش استخراج جنبه |
| ۳۰ مهر ۱۴۰۵ | Claude | نوشتن نوت‌بوک تحلیل اکتشافی تک‌متغیره و چندمتغیره (`notebooks/05_eda.ipynb`) و پیش‌نویس جمع‌بندی | توضیح الزامات تسک‌های ۸ و ۹ سند؛ پرسیدن معنی جدول‌های خلاصه، تعامل، محبوبیت و طول | اجرای نوت‌بوک روی سیستم خودم و مرور تک‌تک جدول‌ها و نمودارها | توضیح‌های الگوها (فصل هدیه، سوگیری بقا، قله‌ی پهپادهای ارزان) فرضیه‌اند |
| ۵ آبان ۱۴۰۵ | Claude | نوشتن نوت‌بوک امکان‌پذیری بازه‌ها (`notebooks/06_window_feasibility.ipynb`) و پیشنهاد آستانه و بازه‌ی تحلیل | توضیح واحد گزارش و پرسیدن پیامد آستانه‌های مختلف | اجرای نوت‌بوک روی سیستم خودم؛ انتخاب آستانه‌ی ۲۰ نقد و بازه‌ی ۲۰۱۵ تا مارس ۲۰۲۳ پس از دیدن جدول‌ها | ناقص بودن داده‌ی ۲۰۲۳ از مقایسه با ۲۰۲۲ استنباط شده است |
| ۷ آبان ۱۴۰۵ | Claude | نوشتن نوت‌بوک خط مبنا و معیارها (`notebooks/08_baselines.ipynb`)؛ پیشنهاد شکل هدف، معیار macro-MAE و شش خط مبنا؛ پیش‌نویس جمع‌بندی | پرسیدن معنی هر معیار (MAE، macro-MAE، F1، AP، اسپیرمن) و هر خط مبنا با مثال عددی | اجرای نوت‌بوک روی سیستم خودم؛ مرور جدول نتایج، خطا به تفکیک امتیاز و محصولات جدید؛ تأیید تصمیم‌ها پس از فهم مثال‌ها | تنظیمات B5 عمداً تنظیم نشده‌اند؛ آستانه‌ی ۲٫۵ قراردادی است |
| ۷ آبان ۱۴۰۵ | Claude | پیشنهاد سه سؤال اولیه و استدلال انتخاب سؤال اصلی؛ شمارش جفت بازه‌های متوالی (`notebooks/06_window_feasibility.ipynb`، بخش ۹)؛ مرور ۱۴ بند کارت پروژه و یکی کردن اعداد | پرسیدن الزام سند برای سه سؤال و بررسی سازگاری اعداد کارت با نوت‌بوک‌ها | تأیید سه سؤال و دلیل انتخاب پس از بحث؛ اجرای نوت‌بوک ۶ روی سیستم خودم | درصد افزایش نقد منفی فقط روی جفت‌های آموزش حساب شد |
| ۷ آبان ۱۴۰۵ | Claude | پیش‌نویس و ساخت گزارش فاز ۱ (`reports/phase1.pdf`) و برگه‌ی اعداد (`reports/phase1/numbers_sheet.md`)؛ بازگرداندن جمع‌بندی‌های جاافتاده‌ی نوت‌بوک‌های ۱، ۲، ۴، ۵ و ۷ | خواستن گزارش کامل از روی جمع‌بندی نوت‌بوک‌ها، جدول‌های `reports/phase1/` و کارت پروژه، بدون عدد جدید | خواندن کامل گزارش و تطبیق اعداد با برگه‌ی اعداد و خروجی نوت‌بوک‌ها | متن گزارش پیش‌نویس هوش مصنوعی است و پس از خواندن من نهایی شد |
## Phase 2: Progress Log (Preprocessing & Text Representation)
- **Tool**: Gemini / Claude Code
- **Scope**: Guidance on sentence tokenization pipeline, resolving Python environment conflicts (pyarrow/fastparquet/scikit-learn on Windows), implementing dual text representation (TF-IDF & all-MiniLM-L6-v2), and UMAP dimensionality reduction.
- **Validation**: All scripts and models were executed locally in VS Code notebook environment; outputs (matrix shapes, execution time, and UMAP distribution plots) were independently validated.
- **Tool**: Gemini
- **Scope**: Assisting with K-Means clustering pipeline on 5D UMAP embeddings, hyperparameter selection using Elbow (Inertia) and Silhouette Score, and c-TF-IDF keyword extraction for aspect interpretation.
- **Validation**: Executed locally in VS Code (`10_phase2_clustering.ipynb`); verified cluster separation plots, aspect keyword coherence, and rating distributions across clusters.
- **Tool**: Gemini
- **Scope**: Assisting with cluster stability evaluation using Adjusted Rand Index (ARI) across random seeds and 80% subsamples, and aggregating review-level aspect ratios merged with structured product metadata.
- **Validation**: Executed locally in VS Code (`11_phase2_stability_and_features.ipynb`); verified high ARI stability (~0.97) and leak-free feature matrix generation (`14,792 x 30`).

## Phase 3 (Task 3.1): Leakage-Safe Evaluation Infrastructure & Baseline Reproduction
- **Tool**: Gemini
- **Scope**: Assisting with modularizing the centralized evaluation suite (`src/evaluate.py`) covering 9 regression and negative-review classification metrics, plus reproducing Phase 1 baselines (B0–B5) on validation (2021) with seen vs. cold-start breakdown.
- **Validation**: Executed locally in `notebooks/12_phase3_baselines_and_eval.ipynb`; verified exact reproduction of reference `B5 macro-MAE = 0.724` without loading test data.
## Phase 3 (Task 3.2): Leakage-Safe Feature Pipeline & Unimodal Baselines
- **Tool**: Gemini
- **Scope**: Implementing `MultimodalFeaturePipeline` (`src/features.py`) with strict train-only `fit` for smoothed priors, imputation, scaling, one-hot encoding, TF-IDF, TruncatedSVD, and Phase 2 aspect intensities; evaluating Structured-only vs. Text-only baselines on Validation (2021) in `notebooks/13_phase3_unimodal_baselines.ipynb`.
- **Validation**: Verified zero-leakage transformations and compared unimodal regression/classification metrics against `B5` (`macro-MAE = 0.7240`), including seen vs. cold-start breakdowns.
</div>

## Phase 3 (Task 3.3): Three Model Families & Multimodal Fusion
- **Tool**: Gemini
- **Scope**: Implementing modular model builders (src/models.py) across three distinct families (Regularized Linear Ridge/ElasticNet, Histogram Gradient Boosted Trees, and Multi-Layer Perceptron Neural Network) plus TemporalLateFusionStacker combining text, Phase 2 aspects, and structured metadata in 
otebooks/14_phase3_model_families_and_fusion.ipynb.
- **Validation**: Executed locally on Validation (2021); demonstrated that decision-level Late Fusion (M5_late_fusion_stacking, MAE = 0.5318, macro-MAE = 0.7345) substantially outperforms naive feature-level Early Fusion (M1, macro-MAE = 0.7859) and dense compressed models (M3, M4).

## Phase 3 (Task 3.4): Hyperparameter Tuning, Price Leakage Ablation & Subgroup Stability
- **Tool**: Gemini
- **Scope**: Implementing inverse-frequency star-rating sample weights (compute_star_sample_weights) and direct macro-MAE temporal meta-optimization (MacroMaeLateFusionStacker) in src/models.py; executing validation-only tuning (lpha=0.5, gamma=0.65), price-leakage ablation (With vs. Without Price), cold-start evaluation, and subgroup stability checks in 
otebooks/15_phase3_tuning_and_ablations.ipynb; locking hyperparameters in configs/config.yaml.
- **Validation**: Tuned models reduced validation macro-MAE from  .7240 (B5) to  .6825 (Tuned Text+Aspects) and  .6836 (Tuned Multimodal WITH price; MAE = 0.6335, F1_neg = 0.7804, PR_AUC_neg = 0.8719). Removing price features changed macro-MAE by only +0.0013 ( .6849), confirming absence of price-missingness leakage.

## Phase 3 (Task 3.5): Uncertainty Quantification (Bootstrap) & Error Analysis
- **Tool**: Gemini
- **Scope**: Implementing 1,000-iteration paired bootstrap confidence intervals (95% CI) across B5, tuned unimodal text, and tuned multimodal models, plus a 4-category failure taxonomy on large errors (|error| >= 2.0 stars) in 
otebooks/16_phase3_uncertainty_and_error_analysis.ipynb.
- **Validation**: Confirmed statistically significant improvement over B5 (delta macro-MAE = -0.0403, 95% CI [-0.0429, -0.0374]; delta F1_neg = +0.0409, 95% CI [+0.0376, +0.0440]) and categorized the 3.20% large-error cases into mid-star calibration (57.7%), mixed-sentiment contrast (26.4%), ultra-short reviews (9.9%), and user rating-text mismatch noise (6.0%).

## Phase 3 (Task 3.6): Single-Shot Locked Test Set Audit (2022 - Mar 2023)
- **Tool**: Gemini
- **Scope**: Implementing the standalone reproducible audit script src/evaluate_locked_test.py and 
otebooks/17_phase3_locked_test_evaluation.ipynb to evaluate frozen candidate models once on the locked Test set (156,837 reviews), including 9 metrics, Cold-Start breakdown (58.68% unseen products), temporal shift (2022 vs. Q1 2023), price ablation, and 500-iteration paired bootstrap confidence intervals.
- **Validation**: Verified statistically significant gains on Test over B5 ( .7305): Tuned Multimodal reached macro-MAE = 0.7025 (delta = -0.0279, 95% CI [-0.0303, -0.0253]; F1_neg = 0.7666) and Tuned Text+Aspects reached  .6915 (F1_neg = 0.7804), with Multimodal excelling on Seen products ( .6955, F1_neg = 0.7918) and Tuned Text+Aspects generalizing strongest on Cold-Start products ( .6892).
## Phase 3 (Task 3.7): Reproducible Benchmark Report, Documentation & Tagging
- **Tool**: Gemini
- **Scope**: Creating `src/build_phase3_report.py` to automatically compile all validation/test CSV tables and 5 figures into `reports/phase3/phase3.md` and `reports/phase3/phase3.pdf`, updating `README.md` (fixing code fence and adding Phase 3 highlights, notebooks 12–17, and phase status), and tagging `phase-3`.
- **Validation**: Verified generated PDF layout, figure embedding, exact traceability of metrics to CSV outputs, and clean Git repository state (`phase-3` tag pushed).
## Phase 4 (Task 4.1): Global & Local Attribution Module
- **Tool**: Gemini
- **Scope**: Created src/interpret.py to extract TF-IDF directional weights, Phase 2 aspect attributions, and per-review token contributions for seller-facing explanations.
- **Validation**: Verified module syntax and slice alignment with frozen text representations.

## Phase 4 (Task 4.2): Seller Improvement Prioritization Engine
- **Tool**: Gemini
- **Scope**: Implemented src/recommendations.py with uild_window_priority_table and summarize_top_aspects to aggregate (parent_asin, window) units, damp low-volume noise, and rank improvement priorities.
- **Validation**: Verified module syntax, ranking logic, and alignment with Phase 2 aspect columns.

## Phase 4 (Tasks 4.1 & 4.2 Notebooks): Explanations & Prioritization Notebooks
- **Tool**: Gemini
- **Scope**: Added 
otebooks/18_phase4_global_and_local_explanations.ipynb and 
otebooks/19_phase4_seller_prioritization_engine.ipynb to align Phase 4 notebook numbering (18–21) with src/interpret.py and src/recommendations.py.
- **Validation**: Verified notebook JSON structure and CSV output paths under eports/phase4/.

## Phase 4 (Task 4.2 Fix): Period Frequency Alignment
- **Tool**: Gemini
- **Scope**: Replaced QS with Q in uild_window_priority_table (src/recommendations.py) for pandas period compatibility.
- **Validation**: Re-ran notebook 19 to generate seller priority CSV outputs.

## Phase 4 (Tasks 4.3 & 4.4): Subgroup Fairness, Sensitivity & Output CSVs
- **Tool**: Gemini
- **Scope**: Executed notebooks 18–21 to generate eports/phase4/phase4_error_cases_summary.csv, phase4_seller_priorities_sample.csv, phase4_aspect_impact_summary.csv, phase4_subgroup_fairness.csv, and phase4_sensitivity_min_reviews.csv.
- **Validation**: Confirmed Top-1 priority stability across min_reviews thresholds (10, 20, 50) and consolidated Seen/Cold-Start/temporal audit tables.

## Phase 4 (Task 4.5): Reproducible Report, README Update & Tagging
- **Tool**: Gemini
- **Scope**: Built src/build_phase4_report.py to generate eports/phase4/phase4.md and eports/phase4/phase4.pdf, updated README.md phase status to done, and tagged phase-4.
- **Validation**: Verified generated PDF output and clean Git tag push.

## Phase 4 (Task 4.5 Refinement): Narrative Report & Submission Archive
- **Tool**: Gemini
- **Scope**: Updated src/build_phase4_report.py to include analytical narrative, error-taxonomy interpretation, Cold-Start vs. Seen trade-offs, causality caveats, and LTR table formatting in eports/phase4/phase4.pdf; packaged Phase4_Submission.zip.
- **Validation**: Regenerated eports/phase4/phase4.md and eports/phase4/phase4.pdf and verified archive contents.
