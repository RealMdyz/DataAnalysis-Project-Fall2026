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

    th_html = "".join(f'<th dir="ltr">{html.escape(c)}</th>' for c in cols)
    body_rows = []
    for r in rows:
        tds = []
        for idx, c in enumerate(cols):
            val = html.escape(str(r.get(c, "")).strip())
            if c in {"aspect", "error_category", "model", "audit_scope"}:
                tds.append(f'<td class="ltr"><code>{val}</code></td>')
            elif idx == 0:
                tds.append(f"<td>{val}</td>")
            else:
                tds.append(f'<td class="num">{val}</td>')
        body_rows.append("<tr>" + "".join(tds) + "</tr>")
    html_table = (
        '<div class="table-wrap"><table><thead><tr>'
        + th_html
        + "</tr></thead><tbody>"
        + "".join(body_rows)
        + "</tbody></table></div>"
    )
    return "\n".join(md_lines), html_table


def format_inline(text: str) -> str:
    escaped = html.escape(text)
    escaped = re.sub(r"`([^`]+)`", r'<code dir="ltr">\1</code>', escaped)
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

    s1_narrative = """# گزارش جامع فاز چهارم: تفسیرپذیری، زیرگروه‌ها و اولویت‌بندی تصمیم
**پروژه درس تحلیل داده — پاییز ۱۴۰۵ | مسیر ب: Amazon Reviews'23 (اسباب‌بازی‌های کنترل از راه دور و اپ‌محور)**

در فاز چهارم، خروجی‌های فاز دوم (۵ جنبه کشف‌شده) و فاز سوم (مدل‌های پیش‌بینی امتیاز و ممیزی آزمون قفل‌شده) را از سطح «عدد خام» به **تصمیم‌یار قابل دفاع برای فروشنده** رساندیم.

## ۱. تفسیر جهانی و محلی و داستان خطاها (تسک ۴.۱ — نوت‌بوک ۱۸)
به‌جای اکتفا به میانگین خطا، خطاهای بزرگ اعتبارسنجی را به ۴ الگوی قابل تفسیر دسته‌بندی کردیم:
- **کالیبراسیون شدت و امتیاز میانی (`57.72%`، `2,632` مورد):** بزرگ‌ترین سهم خطاها مربوط به مرزهای ظریف لحن در امتیازهای میانی است.
- **تضاد احساسی در یک نقد (`26.38%`، `1,203` مورد):** نقدهایی که هم تعریف دارند و هم شکایت، میانگین را به سمت منفی (`-0.6365`) می‌کشند.
- **نقدهای بسیار کوتاه/مبهم (`9.89%`، `451` مورد) و ناهماهنگی متن و ستاره (`6.01%`، `274` مورد):** کم‌تعدادترین اما شدیدترین خطاها هستند (به‌ویژه طعنه/ناهماهنگی با میانگین خطای امضاشده `-1.4959`)."""

    s2_narrative = """## ۲. موتور اولویت‌بندی بهبود برای فروشنده و داستان اعداد (تسک ۴.۲ — نوت‌بوک ۱۹)
نقدها را در واحد `(parent_asin, window)` (پنجره فصلی `Q`) تجمیع کردیم و با ضریب اطمینان حجم نمونه، اولویت `Top-1` هر واحد را استخراج کردیم.
- **چرا `aspect_gift_kids_engagement` در صدر است؟** در آستانه `min_reviews=20`، این جنبه در `1,946` واحد (`48.71%`) رتبه اول شده و میانگین نرخ نارضایتی `0.2023` دارد؛ یعنی هم فراوانی بالایی دارد و هم در شکایت‌ها تکرار می‌شود.
- **نکته روش‌شناختی مهم:** در اجرای اولیه نوت‌بوک ۱۹، برای ساخت جدول اولویت از کش فاز ۳ استفاده شد؛ پس در گزارش نهایی باید روی این نکته تأکید شود که امتیازدهی نهایی محصول در تولید باید با پیش‌بینی کالیبره‌شده مدل (`pred_rating`) جایگزین شود."""

    s3_narrative = """## ۳. ممیزی زیرگروه‌ها، Cold-Start و انصاف (تسک ۴.۳ — نوت‌بوک ۲۰)
عملکرد مدل‌ها را در `cold_start_test` (`156,837` نقد؛ `64,800` Seen و `92,037` Cold-Start) و `temporal_test` (`2022` در برابر `Q1 2023`) مقایسه کردیم:
- روی **کالاهای جدید (`Cold-Start`)**، مدل متنی+جنبه (`U4_tuned_text_aspects_only`) با `macro_MAE = 0.6892` از مدل چندوجهی (`0.7117`) دقیق‌تر است؛ چون به سابقه تاریخی نویزی وابسته نیست.
- روی **کالاهای دیده‌شده (`Seen`)**، مدل چندوجهی (`M_final_tuned_multimodal`) بهترین تشخیص شکایت (`F1_neg = 0.7918`) را می‌دهد.
- **پیامد برای فروشنده:** برای کالای تازه‌وارد نباید صرفاً به تاریخچه عددی تکیه کرد؛ وزن‌دهی باید با حجم نمونه تعدیل شود."""

    s4_narrative = """## ۴. تحلیل حساسیت، هزینه خطا و تمایز همبستگی از علیت (تسک ۴.۴ — نوت‌بوک ۲۱)
- **تحلیل حساسیت (`min_reviews = 10, 20, 50`):** رتبه اول (`aspect_gift_kids_engagement`) در هر سه آستانه ثابت ماند (`39.0%`، `48.71%` و `52.83%`)، اما جایگاه نسبی جنبه‌های میانی مثل `aspect_battery_charging` و `aspect_rc_car_performance` با سخت‌گیرتر شدن فیلتر حجم نمونه جابه‌جا شد.
- **هزینه خطاها:** `False Negative` (از دست رفتن شکایت واقعی) هزینه مرجوعی و ریزش مشتری دارد؛ `False Positive` (هشدار کاذب) هزینه بررسی و دوباره‌کاری تیم محصول را بالا می‌برد.
- **تمایز همبستگی از علیت:** رتبه‌بندی فعلی مبتنی بر همبستگی مشاهده‌ای در داده‌های آمازون است و بدون آزمون مداخله‌ای (`A/B Test` یا بازرسی مهندسی واقعی) ادعای علّی ندارد."""

    body_md = "\n\n".join([s1_narrative, err_md, s2_narrative, imp_md, s3_narrative, sub_md, s4_narrative, sen_md])
    (rep4 / "phase4.md").write_text(body_md, encoding="utf-8")

    html_body = (
        md_to_html(s1_narrative)
        + err_html
        + md_to_html(s2_narrative)
        + imp_html
        + md_to_html(s3_narrative)
        + sub_html
        + md_to_html(s4_narrative)
        + sen_html
    )

    full_html = f"""<!DOCTYPE html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 13mm; }}
body {{ font-family: "Vazirmatn", Tahoma, sans-serif; font-size: 9.2pt; line-height: 1.75; color: #1e293b; }}
h1 {{ font-size: 13.5pt; background: #eff6ff; border-right: 4px solid #1d4ed8; padding: 9px 12px; }}
h2 {{ font-size: 11.2pt; color: #1e3a8a; border-bottom: 1.5px solid #cbd5e1; margin-top: 15px; page-break-after: avoid; }}
ul {{ padding-right: 18px; margin: 6px 0; }}
li {{ margin-bottom: 4px; }}
.table-wrap {{ overflow-x: auto; margin: 8px 0 12px; }}
table {{ width: 100%; border-collapse: collapse; font-size: 7.4pt; page-break-inside: avoid; }}
th, td {{ border: 1px solid #cbd5e1; padding: 4px 5px; text-align: right; }}
th {{ background: #1e3a8a; color: #fff; font-family: Consolas, monospace; text-align: center; }}
td.num, td.ltr {{ direction: ltr; text-align: center; font-family: Consolas, monospace; }}
code {{ direction: ltr; unicode-bidi: embed; font-size: 7.2pt; }}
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
