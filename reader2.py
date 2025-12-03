import camelot
import PyPDF2

import pandas as pd


month_map = {
    12: "farvardin",
    11: "ordibehesht",
    10: "khordad",
    9: "tir",
    8: "mordad",
    7: "shahrivar",
    6: "mehr",
    5: "aban",
    4: "azar",
    3: "dey",
    2: "bahman",
    1: "esfand",
}

# پیدا کردن شماره صفحه آخر
with open("document-1.pdf", "rb") as f:
    reader = PyPDF2.PdfReader(f)
    last_page = len(reader.pages)

# خواندن فقط صفحه آخر
tables = camelot.read_pdf("document-1.pdf", pages=str(last_page), flavor="lattice")

# فرض می‌کنیم جدول درست استخراج شده:
df = tables[0].df
result = {}
for _, row in df.iterrows():
    year = row[13]   # column 13 = year
    if year == 'ﻝﺎﺳ':
        continue
    for col_index, month_name in month_map.items():
        try:
            days = int(row[col_index])
        except:
            days = 0
        # Numeric month (01-12)
        month_num = list(month_map.keys()).index(col_index) + 1
        result[f"{year}-{month_num:02d}"] = days

print(result)

