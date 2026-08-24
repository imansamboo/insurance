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
from typing import Tuple
import os
from defs import fetch_pdf_response_map


logger = Logger().getLogger()




async def get_insurance_data(national_id:str,secret:str, status: bool):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, functools.partial(main_get_insurance_data, national_id, secret, status))

def extract_salaries(pdf_path: str):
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

    return salaries

def map_salary_to_dates(salaries, date_ym, last_year):
    salary_per_date = {}
    last_salary = 0
    last_salary_date = ""

    stop_finding_year = False

    for i, salary in enumerate(salaries):
        salary_per_date[date_ym[i]] = salary

        if date_ym[i].startswith(last_year) and not stop_finding_year:
            stop_finding_year = True
            last_salary_date = date_ym[i]
            last_salary = salary

    return salary_per_date, last_salary, last_salary_date

def save_pdf(pdf_bytes: bytes, pdf_path: str):
    with open(pdf_path, "wb") as f:
        f.write(pdf_bytes)
    logger.info(f"Saved PDF → {pdf_path}")


def fetch_insurance_pdf(national_id: str, secret: str, headers, cookies) -> Tuple[bytes, int] :
    empty_bytes = base64.b64decode("")
    API_GW_URL = os.environ.get("API_GW_URL", "http://192.168.144.162/TaminIR/Api/Announcement/Share")

    url = f"{API_GW_URL}/{national_id}/{secret}"

    headers = {
        "APIkey": os.environ.get("API_GW_API_KEY", "RUClHn1reV6aT5xmWbtqMg9L2K8iSFouYIfp")
    }

    cookies = {
        "cookiesession1": "678B28740DEBFD2BD1DDD95333CB9700"
    }

    resp = requests.get(
        url,
        headers=headers,
        cookies=cookies
    )

    if resp.status_code == 401:
        logger.info("Invalid API key:", resp.json())
        return empty_bytes, 411
    elif resp.status_code == 200:
        data = resp.json()

        if data.get("total", 0) > 0:
            item = data["list"][0]

            pdf_base64 = item.get("pdf")
            has_pdf = item.get("hasPDF")
            if not has_pdf:
                return pdf_base64, 404
            logger.info("Has PDF:", has_pdf)
            logger.info("PDF:", pdf_base64)
            return base64.b64decode(pdf_base64), 200
        else:
            logger.info("no doicument found ")
            return empty_bytes, 404
    else:
        logger.info("Request failed:", resp.status_code, resp.text)
        return empty_bytes, 500




    url = f"https://eservices.tamin.ir/api/announcement/share/{national_id}/{secret}/pdf"
    resp = requests.get(url, headers=headers, cookies=cookies)
    data = resp.json()

    if int(data.get("total", 0)) == 0:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no document found")

    pdf_b64 = data.get("list")[0].get("pdf")
    return base64.b64decode(pdf_b64)

def extract_retired_person_data(pdf_path:str):
    text_all = ""
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                text_all += "\n" + t
    gross_pattern = re.compile(
        r"(\d{1,3}(?:,\d{3})+)[^\d]+:ﯽﺘﺧﺍﺩﺮﭘ ﺺﻟﺎﺧﺎﻧ ﻎﻠﺒﻣ ﻉﻮﻤﺠﻣ"
    )

    gross_match = gross_pattern.search(text_all)

    gross_amount = None
    if gross_match:
        gross_amount = int(gross_match.group(1).replace(",", ""))
    record_pattern = re.compile(
        r"ﺯﻭﺭ\s*(\d{1,2})\s*ﻩﺎﻣ\s*(\d{1,2})\s*ﻝﺎﺳ\s*(\d{1,2})\s*:ﯽﻠﺻﺍ\s*ﻪﻘﺑﺎﺳ"
    )

    record_match = record_pattern.search(text_all)

    years = months = days = None
    if record_match:
        years = int(record_match.group(3))
        months = int(record_match.group(2))
        days = int(record_match.group(1))
    return {
        "gross_amount": gross_amount,
        "insurance_record": {
            "years": years,
            "months": months,
            "days": days
        }
    }
def extract_working_days(pdf_path: str, month_map: dict):
    total_days = 0
    working_day_map = {}
    date_ym = []
    last_year = ""

    with open(pdf_path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        last_page = len(reader.pages)
    try:

        tables = camelot.read_pdf(pdf_path, pages=str(last_page), flavor="lattice")
        logger.error(tables)
        df = tables[0].df
    except Exception as e:
        tables = camelot.read_pdf(pdf_path, pages=str(last_page - 1), flavor="lattice")
        logger.error(tables)
        df = tables[0].df

    for _, row in df.iterrows():
        year = row[13]  # year column
        if year == 'ﻝﺎﺳ':
            continue

        last_year = str(year)
        tm_date_ym = []

        for col_index, month_name in month_map.items():
            try:
                days = int(row[col_index])
            except:
                days = 0

            month_num = list(month_map.keys()).index(col_index) + 1

            if days != 0:
                total_days += days
                tm_date_ym.append(f"{year}-{month_num:02d}")

            working_day_map[f"{year}-{month_num:02d}"] = days

        tm_date_ym.reverse()
        date_ym.extend(tm_date_ym)

    return total_days, working_day_map, date_ym, last_year

async def main_get_insurance_data(national_id: str, secret: str, is_retired: bool):
    pdf_path = f"data/document-{national_id}-{secret}.pdf"
    error_code = ""
    error_message = ""
    if not os.path.exists(pdf_path):
        pdf_bytes, code = fetch_insurance_pdf(national_id, secret, headers, cookies)
        http_status_code = fetch_pdf_response_map.get(code, {}).get("http_code", status.HTTP_500_INTERNAL_SERVER_ERROR)
        error_message = fetch_pdf_response_map.get(code, {}).get("error_message", "some thing bad happened")
        error_code = fetch_pdf_response_map.get(code, {}).get("error_code", "")
        if code == 200 :
            save_pdf(pdf_bytes, pdf_path)
        elif code in (500, 411):
            raise HTTPException(
                status_code=http_status_code,
                detail={
                    "data": {},
                    "error_code": error_code,
                    "error_message": error_message,
                },
            )
        else:
            return {"data":{}, "error_code": error_code, "error_message": error_message}
    
    if is_retired == True:
        result = extract_retired_person_data(pdf_path)
    else:
        result = extract_active_person_data(pdf_path)
    return {"data":result, "error_code": error_code, "error_message": error_message}

def extract_active_person_data(pdf_path:str):
    total_days, working_day_map, date_ym, last_year = extract_working_days(
        pdf_path, month_map
    )

    logger.info(working_day_map)
    logger.info(date_ym)
    logger.info(len(date_ym))

    salaries = extract_salaries(pdf_path)

    salary_per_date, last_salary, last_salary_date = map_salary_to_dates(
        salaries, date_ym, last_year
    )
    if last_salary > int(os.environ.get("MAX_SALARY")):
        last_salary = int(os.environ.get("MAX_SALARY"))

    return {
        "salary": salary_per_date,
        "working_day": working_day_map,
        "total_working_days": total_days,
        "last_salary": last_salary,
        "last_salary_date": last_salary_date,
    }


#sample national code0073076724 #2919446755590 #0520936401 #2910286077184 #0066678811 #2934679010533