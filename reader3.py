import camelot
import PyPDF2
import pandas as pd

# صفحه‌های ریز دستمزد
TARGET_PAGES = "3-4"

# ماه‌ها به ترتیب ستون‌ها
salary_months = [
    "farvardin", "ordibehesht", "khordad", "tir",
    "mordad", "shahrivar", "mehr", "aban",
    "azar", "dey", "bahman", "esfand"
]

tables = camelot.read_pdf("document.pdf", pages=TARGET_PAGES, flavor="lattice")

salary_result = {}

for table in tables:
    df = table.df
    print(df)

    # اسکیپ ردیف‌هایی که عنوان هستند یا داده ناقص دارند
    for _, row in df.iterrows():

        # تشخیص سال (ستون آخر معمولا سال است)
        try:
            year = row.iloc[-2].strip()
            if not year.isdigit():
                continue
        except:
            continue

        # ستون کارگاه معمولاً قبل از سال قرار دارد
        company = row.iloc[-6].strip()

        # آماده‌سازی ساختار خروجی
        if year not in salary_result:
            salary_result[year] = {}
        if company not in salary_result[year]:
            salary_result[year][company] = {}

        # ستون‌های دستمزد (۱۲ ستون قبل از ستون کارگاه)
        salary_cols = row.iloc[-14:-2]

        for i, month_name in enumerate(salary_months):
            value = salary_cols.iloc[i].replace(",", "").strip()

            # تبدیل به عدد
            try:
                value = int(value)
            except:
                value = 0

            salary_result[year][company][month_name] = value

print(salary_result)
