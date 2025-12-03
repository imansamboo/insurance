import camelot
import PyPDF2
import pdfplumber
import re

import pandas as pd
import math

import requests
import base64
pdf_path = "document-1.pdf"
url = "https://eservices.tamin.ir/api/announcement/share/0073076724/2902511567302/pdf"

headers = {
    "accept": "application/json, text/plain, */*",
    "accept-language": "en-US,en;q=0.9,fa;q=0.8",
    "priority": "u=1, i",
    "referer": "https://eservices.tamin.ir/view/",
    "sec-ch-ua": '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-origin",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
}

cookies = {
    "__arcsjs": "2976fe2f5ab274ff149c0d475acd72cd",
    "__arcsjsc": "arcookie-1763821985-0cad8df0920a7474e3e76879b2bd8920",
    "TS01ff69d8": "0121c0fa4704723373785139e5107ccf63c657fa1256d7e14cda9fa4a9ad54c1e9e026e8e1cc4042fa71827b181754a4a4fdc823fa",
    "TS01d071a3": "01b72cee7e4eb0dcd754f6d027b1fe5957081eeb1b5e77b0197f72a661cd8925d0fe4e76603a6ce21af2af79998b680df3cfb1899d",
    "ADRUM_BTa": "R:32|g:b27129da-7b03-4faf-b1cd-d029ed5d28d6|n:customer1_1fce2bb3-1d54-48de-942d-90e3357770b0",
    "ADRUM_BT1": "R:32|d:40",
    "SameSite": "None",
    "MY_SESSION": "!BeSTKVITQZ7i7CuPjwFc6Z1bFJu9claXEwwlSaIWCyJ1u8tvrMATIkJO9V6uPB4aQHJgy+oDhwF5hg==",
}

# Make request
resp = requests.get(url, headers=headers, cookies=cookies)
data = resp.json()

# If API returns {"pdf": "..."} use this:
if int( data.get("total", 0)) == 0:
    print("could not find any record")
    exit()
pdf_b64 = data.get("list")[0].get("pdf")

# If API returns {"list":[{"pdf": "..."}]} use this instead:
# pdf_b64 = data["list"][0]["pdf"]

# Decode Base64 → save PDF
pdf_bytes = base64.b64decode(pdf_b64)

with open(pdf_path, "wb") as f:
    f.write(pdf_bytes)

print(f"Saved PDF → {pdf_path}")

try:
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
    with open(pdf_path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        last_page = len(reader.pages)

    # خواندن فقط صفحه آخر
    tables = camelot.read_pdf(pdf_path, pages=str(last_page), flavor="lattice")

    # فرض می‌کنیم جدول درست استخراج شده:
    df = tables[0].df
    date_ym = []
    result = {}
    map_size = len(month_map.keys())
    for _, row in df.iterrows():
        year = row[13]   # column 13 = year
        if year == 'ﻝﺎﺳ':
            continue
        tm_date_ym = []
        for col_index, month_name in month_map.items():
            try:
                days = int(row[col_index])
            except:
                days = 0
            

            # Numeric month (01-12)
            month_num = list(month_map.keys()).index(col_index) + 1
            if days != 0:
                tm_date_ym.append(f"{year}-{month_num:02d}")
            result[f"{year}-{month_num:02d}"] = days
        tm_date_ym = tm_date_ym[::-1]
        date_ym.extend(tm_date_ym)

                
            





    print(result)


    salaries = []

    # الگوی عدد با جداکننده کاما
    number_pattern = re.compile(r"\d{1,3}(?:,\d{3})+")

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text:
                continue

            # پیدا کردن همه عددها
            nums = number_pattern.findall(text)

            # تبدیل به عدد صحیح
            for n in nums:
                value = int(n.replace(",", ""))
                if value != 0:
                    salaries.append(value)

    # گرفتن سه مورد آخر
    # last_12 = salaries[-12:]
    # salaries = salaries[::-1]

    for i, s in enumerate(salaries, 1):
        # print(f"{i}: {s:,}")
        pass
    salary_per_date = {}
    i = 0
    print(date_ym)
    print(len(date_ym))
    for salary in salaries:
        salary_per_date[date_ym[i]] = salary
        #266
        i+=1
except Exception as e:
    print(e)


print(salary_per_date)

