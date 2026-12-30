"""Reproducible Phase 4 Report Builder (Markdown + Styled RTL PDF)."""

from __future__ import annotations

import csv
import html
import pathlib
import re
import shutil
import subprocess


def csv_to_tables(csv_path: pathlib.Path, max_rows: int = 25) -> tuple[str, str]:
    if not csv_path.exists():
        msg = f"فایل {csv_path.name} یافت نشد."
        return f"> {msg}", f"<p><em>{html.escape(msg)}</em></p>"

    with csv_path.open(encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames or []
        rows = list(reader)[:max_rows]

    if not cols or not rows:
        return "", ""

    md_lines = [
        "| " + " | ".join(cols) + " |",
        "| " + " | ".join(["---"] * len(cols)) + " |",
    ]
    for r in rows:
        md_lines.append("| " + " | ".join(str(r.get(c, "")).strip() for c in cols) + " |")

    th_html = "".join(f"<th>{html.escape(c)}</th>" for c in cols)
    body_rows = []
    for r in rows:
        tds = []
        for idx, c in enumerate(cols):
            val = html.escape(str(r.get(c, "")).strip())
            tds.append(f"<td><code>{val}</code></td>" if idx == 0 else f"<td class='num'>{val}</td>")
        body_rows.append("<tr>" + "".join(tds) + "</tr>")
    return "\n".join(md_lines), f"<table><thead><tr>{th_html}</tr></thead><tbody>{''.join(body_rows)}</tbody></table>"


def format_inline(text: str) -> str:
    escaped = html.escape(text)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    return escaped


def md_to_html(md_text: str) -> str:
    lines = md_text.splitlines()
    out, in_ul = [], False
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
        else:
            if in_ul:
                out.append("</ul>")
                in_ul = False
            out.append(f"<p>{format_inline(s)}</p>")
    if in_ul:
        out.append("</ul>")
    return "\n".join(out)


def find_browser() -> str:
    for p in [
        shutil.which("msedge"),
        shutil.which("chrome"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]:
        if p and pathlib.Path(p).exists():
            return str(p)
    raise FileNotFoundError("مرورگر Edge یا Chrome یافت نشد.")


def main() -> None:
    root = pathlib.Path(__file__).resolve().parents[1]
    rep4 = root / "reports" / "phase4"
    rep4.mkdir(parents=True, exist_ok=True)

    err_md, err_html = csv_to_tables(rep4 / "phase4_error_cases_summary.csv")
    imp_md, imp_html = csv_to_tables(rep4 / "phase4_aspect_impact_summary.csv")
    sub_md, sub_html = csv_to_tables(rep4 / "phase4_subgroup_fairness.csv", max_rows=21)
    sen_md, sen_html = csv_to_tables(rep4 / "phase4_sensitivity_min_reviews.csv", max_rows=20)

    body_md = f"""# گزارش جامع فاز چهارم: تفسیرپذیری، زیرگروه‌ها و اولویت‌بندی تصمیم
**پروژه درس تحلیل داده — پاییز ۱۴۰۵ | مسیر ب: Amazon Reviews'23**

## ۱. تفسیر جهانی و محلی (تسک ۴.۱ — نوت‌بوک ۱۸)
تحلیل خطاهای بزرگ و وزن‌های جنبه‌ها نشان می‌دهد بخش عمده خطاهای مدل مربوط به کالیبراسیون شدت و امتیازهای میانی است.
{err_md}

## ۲. موتور اولویت‌بندی بهبود برای فروشنده (تسک ۴.۲ — نوت‌بوک ۱۹)
تجمیع نقدها در واحد `(parent_asin, window)` با ضریب اطمینان حجم نمونه، اولویت‌های `Top-K` را استخراج می‌کند.
{imp_md}

## ۳. ممیزی زیرگروه‌ها و انصاف (تسک ۴.۳ — نوت‌بوک ۲۰)
مقایسه `Seen` در برابر `Cold-Start`، رانش زمانی و پایداری زیرگروه‌ها.
{sub_md}

## ۴. تحلیل حساسیت، هزینه خطا و تمایز همبستگی از علیت (تسک ۴.۴ — نوت‌بوک ۲۱)
- **تحلیل حساسیت:** تغییر آستانه `min_reviews` به `10, 20, 50` جایگاه اول را حفظ می‌کند و روی جنبه‌های ثانویه اثر می‌گذارد.
- **هزینه خطاها:** از دست رفتن شکایت واقعی (`False Negative`) هزینه نارضایتی و مرجوعی دارد؛ هشدار کاذب (`False Positive`) هزینه بررسی تیم محصول را بالا می‌برد.
- **همبستگی در برابر علیت:** رتبه‌بندی مبتنی بر شواهد مشاهده‌ای است و بدون آزمایش مداخله‌ای (A/B Test) ادعای علّی ندارد.
{sen_md}
"""
    (rep4 / "phase4.md").write_text(body_md, encoding="utf-8")

    html_body = (
        md_to_html(
            """# گزارش جامع فاز چهارم: تفسیرپذیری، زیرگروه‌ها و اولویت‌بندی تصمیم
**پروژه درس تحلیل داده — پاییز ۱۴۰۵ | مسیر ب: Amazon Reviews'23**
## ۱. تفسیر جهانی و محلی (تسک ۴.۱ — نوت‌بوک ۱۸)"""
        )
        + err_html
        + md_to_html("## ۲. موتور اولویت‌بندی بهبود برای فروشنده (تسک ۴.۲ — نوت‌بوک ۱۹)")
        + imp_html
        + md_to_html("## ۳. ممیزی زیرگروه‌ها و انصاف (تسک ۴.۳ — نوت‌بوک ۲۰)")
        + sub_html
        + md_to_html(
            """## ۴. تحلیل حساسیت، هزینه خطا و تمایز همبستگی از علیت (تسک ۴.۴ — نوت‌بوک ۲۱)
- **تحلیل حساسیت:** تغییر آستانه `min_reviews` به `10, 20, 50` جایگاه اول را حفظ می‌کند.
- **هزینه خطاها:** `False Negative` هزینه مرجوعی و `False Positive` هزینه بررسی دارد.
- **همبستگی در برابر علیت:** نتایج مشاهده‌ای‌اند و نیازمند آزمون مداخله‌ای برای ادعای علّی هستند."""
        )
        + sen_html
    )

    full_html = f"""<!DOCTYPE html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 14mm; }}
body {{ font-family: "Vazirmatn", Tahoma, sans-serif; font-size: 9.5pt; line-height: 1.75; color: #1e293b; }}
h1 {{ font-size: 14pt; background: #eff6ff; border-right: 4px solid #1d4ed8; padding: 10px 12px; }}
h2 {{ font-size: 11.5pt; color: #1e3a8a; border-bottom: 1.5px solid #cbd5e1; margin-top: 16px; }}
table {{ width: 100%; border-collapse: collapse; margin: 10px 0; font-size: 7.8pt; }}
th, td {{ border: 1px solid #cbd5e1; padding: 4px 6px; text-align: right; }}
th {{ background: #1e3a8a; color: #fff; }}
td.num {{ direction: ltr; text-align: center; font-family: Consolas, monospace; }}
</style></head><body>{html_body}</body></html>"""

    temp_html = rep4 / "_temp_phase4.html"
    pdf_out = rep4 / "phase4.pdf"
    temp_html.write_text(full_html, encoding="utf-8")
    browser = find_browser()
    subprocess.run(
        [browser, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf_out.resolve()}", temp_html.resolve().as_uri()],
        check=True,
    )
    if temp_html.exists():
        temp_html.unlink()
    print(f"Generated {pdf_out} ({pdf_out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
