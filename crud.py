import asyncio
import functools
import requests

from fastapi import HTTPException
from fastapi import status
from constants import *
import camelot
import PyPDF2
import pdfplumber
import re
import requests
import base64
from logger import Logger
logger = Logger().getLogger()



async def get_insurance_data(national_id:str,secret:str):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, functools.partial(main_get_insurance_data, national_id, secret))

async def main_get_insurance_data(national_id:str,secret:str):
    url = f"https://eservices.tamin.ir/api/announcement/share/{national_id}/{secret}/pdf"
    resp = requests.get(url, headers=headers, cookies=cookies)
    data = resp.json()
    total_days = 0
    salary_per_date = {}
    working_day_map = {}
    last_salary = 0
    last_salary_date = ""
    last_year = 0
    if int( data.get("total", 0)) == 0:
       raise HTTPException(status.HTTP_404_NOT_FOUND, "no document found")
    pdf_b64 = data.get("list")[0].get("pdf")

    pdf_bytes = base64.b64decode(pdf_b64)

    with open(pdf_path, "wb") as f:
        f.write(pdf_bytes)

    logger.info(f"Saved PDF → {pdf_path}")

    try:
        with open(pdf_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            last_page = len(reader.pages)
        tables = camelot.read_pdf(pdf_path, pages=str(last_page), flavor="lattice")
        df = tables[0].df
        date_ym = []
        
        
        for _, row in df.iterrows():
            year = row[13]   # column 13 = year
            if year == 'ﻝﺎﺳ':
                continue
            tm_date_ym = []
            last_year = str(year)
            for col_index, month_name in month_map.items():
                try:
                    days = int(row[col_index])
                except:
                    days = 0
                month_num = list(month_map.keys()).index(col_index) + 1
                if days != 0:
                    total_days += int(days)
                    tm_date_ym.append(f"{year}-{month_num:02d}")
                working_day_map[f"{year}-{month_num:02d}"] = days
            tm_date_ym = tm_date_ym[::-1]
            date_ym.extend(tm_date_ym)
        logger.info(working_day_map)
        salaries = []
        number_pattern = re.compile(r"\d{1,3}(?:,\d{3})+")
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if not text:
                    continue
                nums = number_pattern.findall(text)
                for n in nums:
                    value = int(n.replace(",", ""))
                    if value != 0:
                        salaries.append(value)
        for i, s in enumerate(salaries, 1):
            pass
        
        i = 0
        logger.info(date_ym)
        logger.info(len(date_ym))
        stop_finding_year = False
        for salary in salaries:
            salary_per_date[date_ym[i]] = salary
            print(i)
            print(len(date_ym))
            if date_ym[i].startswith(last_year) and not stop_finding_year:
                stop_finding_year = True
                last_salary_date = date_ym[i]
                print(100*"*")
                print(last_salary_date)
                last_salary = salary
                #0073076724
                #2919446755590
            i+=1
    except Exception as e:
        logger.exception(e)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "some thing bad happened")
    logger.info(salary_per_date)
    return {
        "salary" :salary_per_date, 
        "working_day": working_day_map, 
        "total_working_days": total_days, 
        "last_salary": last_salary,
        "last_salary_date": last_salary_date
    }
