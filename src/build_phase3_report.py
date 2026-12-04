"""Reproducible Phase 3 Benchmark Report Builder (Markdown + Styled RTL PDF)."""

from __future__ import annotations

import base64
import csv
import html
import pathlib
import re
import shutil
import subprocess


def csv_to_tables(csv_path: pathlib.Path, cols: list[str] | None = None) -> tuple[str, str]:
    if not csv_path.exists():
        msg = f"فایل {csv_path.name} یافت نشد."
        return f"> {msg}", f"<p><em>{html.escape(msg)}</em></p>"

    with csv_path.open(encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        rows = list(reader)

    if not rows:
        return "", ""

    use_cols = [c for c in cols if c in fieldnames] if cols else fieldnames
    md_lines = [
        "| " + " | ".join(use_cols) + " |",
        "| " + " | ".join(["---"] * len(use_cols)) + " |",
    ]
    for r in rows:
        md_lines.append("| " + " | ".join(str(r.get(c, "")).strip() for c in use_cols) + " |")

    th_html = "".join(f"<th>{html.escape(h)}</th>" for h in use_cols)
    body_rows = []
    for r in rows:
        tds = []
        for idx, c in enumerate(use_cols):
            val = html.escape(str(r.get(c, "")).strip())
            tds.append(f"<td><code>{val}</code></td>" if idx == 0 else f"<td class='num'>{val}</td>")
        body_rows.append("<tr>" + "".join(tds) + "</tr>")
    html_table = f"<table><thead><tr>{th_html}</tr></thead><tbody>{''.join(body_rows)}</tbody></table>"
    return "\n".join(md_lines), html_table


def format_inline(text: str) -> str:
    escaped = html.escape(text)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    return escaped


def md_block_to_html(md_text: str) -> str:
    lines = md_text.splitlines()
    out = []
    in_ul = False
    for line in lines:
        s = line.strip()
        if not s:
            if in_ul:
                out.append("</ul>")
                in_ul = False
            continue
        if s == "---":
            if in_ul:
                out.append("</ul>")
                in_ul = False
            out.append("<hr>")
        elif s.startswith("### "):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            out.append(f"<h3>{format_inline(s[4:])}</h3>")
        elif s.startswith("## "):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            out.append(f"<h2>{format_inline(s[3:])}</h2>")
        elif s.startswith("# "):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            out.append(f"<h1>{format_inline(s[2:])}</h1>")
        elif s.startswith("- ") or s.startswith("* "):
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{format_inline(s[2:])}</li>")
        elif re.match(r"^\d+\.\s+", s):
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{format_inline(re.sub(r'^\d+\.\s+', '', s))}</li>")
        else:
            if in_ul:
                out.append("</ul>")
                in_ul = False
            out.append(f"<p>{format_inline(s)}</p>")
    if in_ul:
        out.append("</ul>")
    return "\n".join(out)


def find_browser() -> str:
    candidates = [
        shutil.which("msedge"),
        shutil.which("chrome"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for path in candidates:
        if path and pathlib.Path(path).exists():
            return str(path)
    raise FileNotFoundError("مرورگر Edge یا Chrome یافت نشد.")


def main() -> None:
    root = pathlib.Path(__file__).resolve().parents[1]
    rep3 = root / "reports" / "phase3"
    fig3 = root / "figures" / "phase3"
    rep3.mkdir(parents=True, exist_ok=True)

    core_cols = ["model", "macro_MAE", "MAE", "RMSE", "R2", "Precision_neg", "Recall_neg", "F1_neg", "ROC_AUC_neg", "PR_AUC_neg"]
    cs_cols = ["model", "n_samples", "macro_MAE", "MAE", "RMSE", "R2", "F1_neg", "PR_AUC_neg"]

    t_base_md, t_base_html = csv_to_tables(rep3 / "phase3_baselines_val.csv", core_cols)
    t_uni_md, t_uni_html = csv_to_tables(rep3 / "phase3_unimodal_val.csv", core_cols)
    t_fam_md, t_fam_html = csv_to_tables(rep3 / "phase3_multimodal_families_val.csv", core_cols)
    t_tune_md, t_tune_html = csv_to_tables(
        rep3 / "phase3_hyperparam_search_val.csv",
        ["model", "stage", "alpha", "gamma", "macro_MAE", "MAE", "RMSE", "F1_neg", "PR_AUC_neg"],
    )
    t_abl_md, t_abl_html = csv_to_tables(rep3 / "phase3_price_leakage_and_ablation_val.csv", core_cols)
    t_sub_md, t_sub_html = csv_to_tables(rep3 / "phase3_subgroup_stability_val.csv")
    t_boot_v_md, t_boot_v_html = csv_to_tables(
        rep3 / "phase3_bootstrap_ci_val.csv",
        ["model", "macro_MAE_mean", "macro_MAE_95CI", "MAE_mean", "MAE_95CI", "F1_neg_mean", "F1_neg_95CI", "PR_AUC_neg_mean"],
    )
    t_err_md, t_err_html = csv_to_tables(rep3 / "phase3_error_taxonomy_val.csv")
    t_test_md, t_test_html = csv_to_tables(rep3 / "phase3_test_results.csv", core_cols)
    t_test_cs_md, t_test_cs_html = csv_to_tables(rep3 / "phase3_test_coldstart.csv", cs_cols)
    t_test_tmp_md, t_test_tmp_html = csv_to_tables(
        rep3 / "phase3_test_temporal_shift.csv",
        ["test_year", "model", "n_reviews", "macro_MAE", "MAE", "RMSE", "F1_neg", "PR_AUC_neg"],
    )
    t_test_boot_md, t_test_boot_html = csv_to_tables(
        rep3 / "phase3_test_bootstrap_ci.csv",
        ["comparison", "macro_MAE_mean", "macro_MAE_95CI", "MAE_mean", "MAE_95CI", "F1_neg_mean", "F1_neg_95CI", "PR_AUC_neg_mean"],
    )

    sections = [
        (
            """# گزارش جامع فاز سوم: مدل‌سازی پیش‌بینانه، طراحی آزمایش و ارزیابی چندوجهی
**پروژه درس تحلیل داده — پاییز ۱۴۰۵ | مسیر ب: Amazon Reviews'23 (Toys & Games — Remote & App Controlled)**
**دانشجو:** محمدیاسین زارع | **نقش در معماری پروژه:** موتور وزن‌دهی نارضایتی برای اولویت‌بندی بهبود محصول

---

## ۱. صورت‌بندی مسئله، پروتکل ضدنشت و معیارهای ارزیابی
هدف فاز سوم ساخت و ممیزی یک موتور پیش‌بین چندوجهی است که از ترکیب **متن نقد، شدت ۵ جنبه کشف‌شده در فاز دوم و متادیتای ساخت‌یافته کالا**، امتیاز رضایت مشتری (۱ تا ۵ ستاره) را برآورد کرده و نقدهای منفی (`rating <= 2`) را شناسایی کند. خروجی کالیبره‌شده این مدل در فاز چهارم به‌عنوان موتور وزن‌دهی برای رتبه‌بندی اولویت‌های بهبود محصول به فروشندگان به کار می‌رود.

- **تقسیم‌بندی زمانی و ضدنشت (`src/splits.py` و `src/features.py`):**
  - **آموزش (`Train: 2015–2020`):** ۴۷۸٬۴۲۶ نقد — تمامی آمارهای جایگذاری، مقیاس‌گذاری (`StandardScaler`)، واژه‌نامه `TF-IDF` (۲۰۰٬۰۰۰ ویژگی)، مؤلفه‌های فشرده `SVD-32` و سابقه تاریخی محصولات منحصراً روی این بازه فیت شده‌اند.
  - **اعتبارسنجی (`Validation: 2021`):** ۱۴۲٬۵۹۷ نقد (`۷۷٫۴٪` کالای دیده‌شده و `۲۲٫۶٪` کالای جدید `Cold-Start`) — مورد استفاده برای مقایسه معماری‌ها و تنظیم هایپرپارامترها.
  - **مجموعه آزمون قفل‌شده (`Locked Test: 2022–Mar 2023`):** ۱۵۶٬۸۳۷ نقد (`۵۸٫۶۸٪` کالای دیده‌نشده `Cold-Start`) — تا پایان قفل شدن پارامترها در `configs/config.yaml` کاملاً بسته ماند و تنها یک بار (`Single-Shot`) مورد ارزیابی قرار گرفت.
- **معیار اصلی و معیارهای مکمل (`src/evaluate.py`):** به دلیل چولگی شدید توزیع امتیازها (`~۶۴٪` نقد ۵ ستاره)، **میانگین قدرمطلق خطای ماکرو (`macro-MAE`)** روی ۵ کلاس ستاره به‌عنوان معیار اصلی انتخاب شد تا خطا روی شکایت‌های ۱ و ۲ ستاره پنهان نماند. در کنار آن، `MAE`، `RMSE`، $R^2$ و پنج معیار تشخیص نقد منفی (`Precision_neg`, `Recall_neg`, `F1_neg`, `ROC_AUC_neg`, `PR_AUC_neg`) گزارش شده‌اند.""",
            "",
            "",
        ),
        (
            """## ۲. بازتولید خطوط مبنای ساده و مرجع (`B0` تا `B5`) روی اعتبارسنجی (۲۰۲۱)
پیش از هرگونه مدل‌سازی پیچیده، شش خط مبنای ساده و قابل تفسیر روی پارتیشن اعتبارسنجی ارزیابی شدند. خط مبنای `B5_tfidf_ridge_ref` با `macro-MAE = 0.7240` و `F1_neg = 0.7389` به‌عنوان خط مرجع اصلی فاز سوم تثبیت شد؛ همچنین بررسی عملکرد `B5` روی محصولات جدید نشان داد که این مدل به سابقه شناسه کالا وابسته نیست (`0.7192` روی Seen در برابر `0.7403` روی Cold-Start).""",
            t_base_md,
            t_base_html,
        ),
        (
            """## ۳. مقایسه مدل‌های تک‌وجهی (`Structured-only` در برابر `Text-only`) — الزام مسیر ب
برای سنجش قدرت پیش‌بینی مستقل هر وجه اطلاعاتی، مدل‌های تک‌وجهی ساخت‌یافته (`S1_struct_ridge` و `S2_struct_hgb` شامل قیمت، پرچم مفقودی قیمت، خرید تأییدشده، فصل خرید، زیرگروه و سابقه تاریخی کالا) در برابر مدل‌های تک‌وجهی متنی (`U1` تا `U4`) مقایسه شدند:
- ویژگی‌های ساخت‌یافته به‌تنهایی فاقد قدرت تفکیک کافی برای پیش‌بینی امتیاز هر نقد هستند (`macro-MAE = 1.4452`)؛ زیرا دو خریدار از یک کالای یکسان می‌توانند تجربه‌های کاملاً متفاوتی ثبت کنند.
- در مقابل، بازنمایی متنی و جنبه‌های فاز دوم (`U4_text_aspects_ridge` با `macro-MAE = 0.7340`) تمام بار اصلی تشخیص نارضایتی را به دوش می‌کشد.""",
            t_uni_md,
            t_uni_html,
        ),
        (
            """## ۴. مقایسه ۳ خانواده مدل متفاوت و راهبردهای ادغام چندوجهی (`Early` vs. `Late Fusion`)
مطابق الزام مشترک ۴ و الزام مسیر ب (بند ۳)، سه خانواده مدل کاملاً متفاوت روی ویژگی‌های چندوجهی آموزش داده شدند:
1. **خانواده خطی منظم‌شده:** `M1_linear_ridge_multimodal` ($L_2$) و `M2_linear_elasticnet_multimodal` ($L_1 + L_2$) روی فضای تُنُک ۲۰۰٬۰۳۶ بُعدی.
2. **خانواده درختی تقویتی (GBDT):** `M3_tree_hgb_multimodal` (`HistGradientBoostingRegressor`) روی فضای فشرده ۶۸ بُعدی (`SVD-32` + ۵ جنبه + ۳۱ ویژگی ساخت‌یافته).
3. **خانواده شبکه عصبی:** `M4_nn_mlp_multimodal` (`MLPRegressor` دو لایه پنهان) روی فضای ۶۸ بُعدی.
4. **ادغام در سطح تصمیم (`M5_late_fusion_stacking`):** ترکیب متخصصان تک‌وجهی و چندوجهی از طریق یک فرامدل یادگرفته‌شده روی بازه اعتبارسنجی داخلی `۲۰۲۰` (بدون نشتی از آینده).

نتایج نشان داد الحاق ساده ویژگی‌ها (`Early Fusion` در `M1` با `macro-MAE = 0.7859`) به دلیل غلبه مقیاس ویژگی‌های ساخت‌یافته بر درایه‌های کوچک `TF-IDF` دچار سوگیری می‌شود، اما سپردن هر وجه به الگوریتم تخصصی خودش در **`Late Fusion`** میانگین خطای کل (`MAE`) را از `0.5455` به **`0.5318`** کاهش داد.""",
            t_fam_md,
            t_fam_html,
        ),
        (
            """## ۵. تنظیم هایپرپارامترها (`Alpha` و `Star-Balancing Gamma`) روی اعتبارسنجی
دلیل اصلی محدود ماندن مدل‌های خام در معیار `macro-MAE`، عدم هم‌راستایی تابع خطای آموزش (`MSE` با وزن برابر) با غلبه ۶۴ درصدی نقدهای ۵ ستاره بود. با جست‌وجوی نظام‌مند دو مرحله‌ای روی `Train/Val`:
- انتخاب ضریب منظم‌سازی **`alpha = 0.5`** و اعمال وزن‌دهی متوازن کلاس‌های ستاره $w_s \\propto (1/N_s)^\\gamma$ با توان **`gamma = 0.65`** خطای `macro-MAE` را از `0.7240` (`B5`) به **`0.6825`** (مدل متنی+جنبه) و **`0.6836`** (مدل چندوجهی نهایی) کاهش داد و `F1_neg` را به **`0.7804`–`0.7846`** رساند.""",
            t_tune_md,
            t_tune_html,
        ),
        (
            """## ۶. آزمون حذفی نشت قیمت (`With` vs. `Without Price`) و پایداری در زیرگروه‌ها
مطابق بند ۱۱ کارت پروژه و ممیزی فاز اول، حذف کامل ویژگی‌های قیمت (`price` و `price_is_missing`) تنها **`+0.0013` ستاره** تغییر در `macro-MAE` ایجاد کرد (`0.6836` به `0.6849`) که اثبات می‌کند مدل به نشت احتمالی حذف قیمت در داده‌های ۲۰۲۳ آمازون متکی نیست. همچنین روی کالاهای دیده‌نشده اعتبارسنجی (`Cold-Start`)، مدل نهایی به `macro-MAE = 0.7213` رسید که از کل خط مبنای `B5` (`0.7240`) بهتر است.""",
            t_abl_md,
            t_abl_html,
        ),
        (
            """### پایداری بهبود ادغام چندوجهی در ۶ زیرگروه پرتکرار محصول
ادغام چندوجهی در دسته‌های اصلی و پرحجم (`Vehicles`، `Quadcopters` و `Robots`) بهبود ملموسی نسبت به مدل تک‌وجهی متنی ایجاد کرده، اما در قطعات یدکی (`Vehicle Parts` و `Accessories`) به دلیل نویز بالای سابقه کالا، مدل متنی اندکی دقیق‌تر است.""",
            t_sub_md,
            t_sub_html,
        ),
        (
            """## ۷. عدم قطعیت آماری (`Paired Bootstrap 95% CI`) و تحلیل خطا (`Error Analysis`)
با اجرای **۱٬۰۰۰ تکرار Paired Bootstrap** روی ۱۴۲٬۵۹۷ نقد اعتبارسنجی، بهبود مدل نهایی نسبت به `B5` با اختلاف **`-0.0403`** و بازه اطمینان ۹۵٪ **`[-0.0429, -0.0374]`** از نظر آماری کاملاً معنادار ($p < 0.001$) تأیید شد. در مقایسه مدل چندوجهی با مدل متنی تنظیم‌شده، دو مدل در `macro-MAE` هم‌ارز هستند (`95% CI: [-0.0008, +0.0031]`) اما مدل چندوجهی در `MAE` (`[-0.0136, -0.0113]`) و `RMSE` برتری معنادار دارد.""",
            t_boot_v_md,
            t_boot_v_html,
        ),
        (
            """### دسته‌بندی سیستماتیک الگوهای شکست (`Error Taxonomy` روی خطاهای بزرگ $\\ge 2.0$ ستاره)
مدل روی **۹۶٫۸۰٪** نقدها خطایی کمتر از ۲ ستاره دارد و تنها **۴٬۵۶۰ نقد (`3.20%`)** دچار خطای بزرگ شده‌اند که به ۴ الگوی مشخص زیر تفکیک شدند:""",
            t_err_md,
            t_err_html,
        ),
        (
            """## ۸. ممیزی قفل‌شده و یک‌باره مجموعه آزمون (`Locked Test Set: 2022–Mar 2023`)
پس از قفل کردن تمام پارامترها در `configs/config.yaml`، مدل‌های کاندید **فقط یک بار** روی ۱۵۶٬۸۳۷ نقد آینده (`2022–Mar 2023`) ارزیابی شدند:
- **برتری پایدار در آینده:** مدل چندوجهی نهایی به `macro-MAE = 0.7025` (`F1_neg = 0.7666`) و مدل متنی+جنبه تنظیم‌شده به `macro-MAE = 0.6915` (`F1_neg = 0.7804`) دست یافتند که هر دو با اختلاف معنادار خط مبنای `B5` (`0.7305`) را شکست دادند.
- **نبود نشت قیمت در داده‌های ۲۰۲۲–۲۰۲۳:** حذف کامل ویژگی‌های قیمت تنها `+0.0015` ستاره تغییر ایجاد کرد (`0.7040` در برابر `0.7025`).""",
            t_test_md,
            t_test_html,
        ),
        (
            """### تفکیک عملکرد روی کالاهای دیده‌شده (`Seen`) در برابر کالاهای جدید (`Cold-Start` — ۵۸٫۶۸٪ تست)
روی کالاهای دیده‌شده (`64,800` نقد)، مدل چندوجهی بهترین دقت تشخیص شکایت (`F1_neg = 0.7918`, `PR_AUC_neg = 0.8823`, `macro-MAE = 0.6955`) را ثبت کرد؛ در حالی که روی کالاهای کاملاً جدید (`92,037` نقد `Cold-Start`)، مدل تک‌وجهی متنی+جنبه (`macro-MAE = 0.6892`, `F1_neg = 0.7726`) به دلیل نداشتن نویز سابقه محصول تعمیم‌پذیری بالاتری نشان داد.""",
            t_test_cs_md,
            t_test_cs_html,
        ),
        (
            """### بررسی رانش زمانی (`Test 2022` در برابر `Test Q1 2023`) و بازه‌های اطمینان Test Set
عملکرد مدل‌ها در سه‌ماهه اول ۲۰۲۳ (`37,199` نقد) نه‌تنها افت نکرد، بلکه نسبت به سال ۲۰۲۲ بهبود نیز یافت (`0.6997` برای چندوجهی و `0.6867` برای متنی+جنبه).""",
            t_test_tmp_md,
            t_test_tmp_html,
        ),
        (
            """### جدول بازه‌های اطمینان ۹۵٪ بوت‌استرپ زوجی روی مجموعه آزمون""",
            t_test_boot_md,
            t_test_boot_html,
        ),
    ]

    md_parts = []
    html_parts = []
    for narrative, tbl_md, tbl_html in sections:
        md_parts.append(narrative)
        if tbl_md:
            md_parts.append("\n" + tbl_md + "\n")
        html_parts.append(md_block_to_html(narrative))
        if tbl_html:
            html_parts.append(tbl_html)

    figures_meta = [
        ("fig_phase3_unimodal_comparison.png", "شکل ۱: مقایسه مدل‌های تک‌وجهی ساخت‌یافته (Structured-only) و متنی (Text-only) روی اعتبارسنجی ۲۰۲۱"),
        ("fig_phase3_model_families_fusion.png", "شکل ۲: مقایسه ۳ خانواده مدل (خطی، درختی، شبکه عصبی) و راهبردهای Early vs. Late Fusion"),
        ("fig_phase3_tuning_and_price_ablation.png", "شکل ۳: اثر تنظیم توان متوازن‌سازی ستاره‌ها (Gamma) و آزمون حذفی نشت قیمت (With vs. Without Price)"),
        ("fig_phase3_bootstrap_and_error_analysis.png", "شکل ۴: توزیع Paired Bootstrap (۱٬۰۰۰ تکرار) و دسته‌بندی ۴ الگوی خطاهای بزرگ روی اعتبارسنجی"),
        ("fig_phase3_test_benchmark.png", "شکل ۵: بنچمارک نهایی مجموعه آزمون قفل‌شده (2022–Mar 2023) و مقایسه Seen در برابر Cold-Start"),
    ]

    md_parts.append("\n## ۹. پیوست نمودارهای تحلیلی فاز سوم\n")
    html_parts.append("<h2>۹. پیوست نمودارهای تحلیلی فاز سوم</h2>")
    for fname, caption in figures_meta:
        fpath = fig3 / fname
        md_parts.append(f"- **{caption}:** `figures/phase3/{fname}`")
        if fpath.exists():
            b64 = base64.b64encode(fpath.read_bytes()).decode("ascii")
            html_parts.append(
                f'<div class="fig-box"><img src="data:image/png;base64,{b64}" alt="{html.escape(caption)}">'
                f'<div class="caption">{html.escape(caption)}</div></div>'
            )

    (rep3 / "phase3.md").write_text("\n\n".join(md_parts), encoding="utf-8")

    full_html = f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<style>
  @page {{ size: A4; margin: 15mm 14mm; }}
  body {{ font-family: "Vazirmatn", "Segoe UI", Tahoma, sans-serif; line-height: 1.8; color: #1e293b; font-size: 9.8pt; text-align: justify; }}
  h1 {{ font-size: 14.5pt; color: #0f172a; background: #eff6ff; border-right: 5px solid #1d4ed8; padding: 11px 14px; border-radius: 4px; margin-bottom: 14px; }}
  h2 {{ font-size: 11.8pt; color: #1e3a8a; border-bottom: 2px solid #cbd5e1; padding-bottom: 4px; margin-top: 20px; page-break-after: avoid; }}
  h3 {{ font-size: 10.4pt; color: #334155; margin-top: 14px; page-break-after: avoid; }}
  p {{ margin: 7px 0; }}
  ul {{ padding-right: 20px; margin: 7px 0; }}
  li {{ margin-bottom: 4px; }}
  blockquote {{ background: #f8fafc; border-right: 4px solid #64748b; margin: 10px 0; padding: 6px 12px; color: #475569; }}
  table {{ border-collapse: collapse; width: 100%; margin: 12px 0; font-size: 8.1pt; page-break-inside: avoid; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 5px 6px; text-align: right; vertical-align: middle; }}
  th {{ background-color: #1e3a8a; color: #ffffff; font-weight: bold; }}
  td.num {{ direction: ltr; text-align: center; font-family: Consolas, monospace; }}
  tr:nth-child(even) {{ background-color: #f8fafc; }}
  code {{ font-family: Consolas, "Courier New", monospace; background: #f1f5f9; color: #b91c1c; padding: 1px 4px; border-radius: 3px; font-size: 8.2pt; direction: ltr; unicode-bidi: embed; display: inline-block; }}
  hr {{ border: none; border-top: 1px solid #e2e8f0; margin: 12px 0; }}
  .fig-box {{ text-align: center; margin: 14px 0; padding: 8px; border: 1px solid #e2e8f0; border-radius: 6px; page-break-inside: avoid; }}
  .fig-box img {{ max-width: 92%; height: auto; }}
  .caption {{ font-size: 8.6pt; color: #475569; margin-top: 5px; font-weight: bold; }}
</style>
</head>
<body>
{''.join(html_parts)}
</body>
</html>"""

    temp_html = rep3 / "_temp_phase3.html"
    pdf_out = rep3 / "phase3.pdf"
    temp_html.write_text(full_html, encoding="utf-8")

    browser = find_browser()
    subprocess.run(
        [browser, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf_out.resolve()}", temp_html.resolve().as_uri()],
        check=True,
    )
    if temp_html.exists():
        temp_html.unlink()

    print(f"SUCCESS: Phase 3 report generated at {pdf_out} ({pdf_out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
