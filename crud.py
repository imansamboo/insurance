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

def _max_allowed_salary():
    return int(os.environ.get("MAX_SALARY", "1202581450"))


def _pad_truncated_salary(value):
    max_salary = _max_allowed_salary()
    if 100_000_000 <= value < 1_000_000_000 and value * 10 <= max_salary and str(value).startswith("1"):
        return value * 10
    return value


def _split_salary_digits(digit_str, expected_n):
    if expected_n <= 0 or not digit_str:
        return []
    if expected_n == 1:
        return [_pad_truncated_salary(int(digit_str))]
    if len(digit_str) % expected_n == 0:
        width = len(digit_str) // expected_n
        if 7 <= width <= 10:
            return [_pad_truncated_salary(int(digit_str[i:i + width])) for i in range(0, len(digit_str), width)]
    values = []
    rest = digit_str
    while rest and len(values) < expected_n:
        remaining = expected_n - len(values)
        if remaining == 1:
            values.append(_pad_truncated_salary(int(rest)))
            break
        take = 10 if rest.startswith("1") and len(rest) >= 10 + 7 * (remaining - 1) else 9
        take = min(take, len(rest) - 7 * (remaining - 1))
        take = max(7, take)
        values.append(_pad_truncated_salary(int(rest[:take])))
        rest = rest[take:]
    return values[:expected_n]


def _parse_salary_text(text, expected_n):
    digits = re.sub(r"\D", "", text)
    if not digits:
        return []
    if expected_n and expected_n > 1 and len(digits) >= expected_n * 7:
        split_vals = _split_salary_digits(digits, expected_n)
        valid = [v for v in split_vals if 1_000_000 <= v <= _max_allowed_salary()]
        if len(valid) == expected_n:
            return valid
    complete = re.findall(r"\d{1,3}(?:,\d{3}){2,3}(?!,?\d)", text)
    parsed = []
    for token in complete:
        groups = token.split(",")
        value = int(token.replace(",", ""))
        if len(groups[-1]) < 3:
            value = _pad_truncated_salary(value)
        if 1_000_000 <= value <= _max_allowed_salary():
            parsed.append(value)
    if expected_n and len(parsed) == expected_n:
        return parsed
    split_vals = _split_salary_digits(digits, expected_n or max(len(parsed), 1))
    valid = [v for v in split_vals if 1_000_000 <= v <= _max_allowed_salary()]
    return valid if valid else parsed


def _is_days_row(words):
    values = []
    for word in words:
        if word["x0"] > 460:
            continue
        text = word["text"]
        if text.isdigit() and int(text) <= 31:
            values.append((word["x0"], int(text)))
    if len(values) < 10:
        return False
    values.sort(key=lambda item: item[0])
    return True, values


def _month_centers_from_days(day_items):
    xs = [x for x, _ in day_items]
    if len(xs) >= 12:
        return xs[:12]
    if not xs:
        return [33, 68, 105, 143, 180, 218, 258, 296, 332, 367, 402, 436]
    step = (xs[-1] - xs[0]) / 11 if len(xs) > 1 else 35
    start = xs[0]
    return [start + i * step for i in range(12)]


def _assign_salaries_to_months(salary_words, day_items, year):
    day_items = sorted(day_items, key=lambda item: item[0])[:12]
    while len(day_items) < 12:
        day_items.append((day_items[-1][0] + 35, 0))
    centers = [x for x, _ in day_items]
    days = [d for _, d in day_items]
    nonzero_indexes = [i for i, d in enumerate(days) if d > 0]
    salary_by_month = {}
    if not salary_words:
        return salary_by_month

    salary_words = sorted(salary_words, key=lambda w: w["x0"])
    tokens = []
    for word in salary_words:
        text = word["text"]
        if not any(ch.isdigit() for ch in text):
            continue
        if text.isdigit() and int(text) <= 31:
            continue
        digit_len = len(re.sub(r"\D", "", text))
        covered = [
            i for i in nonzero_indexes
            if word["x0"] - 8 <= centers[i] <= word["x1"] + 8
        ]
        if digit_len >= 16:
            expected = max(len(covered), 2)
        else:
            expected = 1
        values = _parse_salary_text(text, expected)
        if not values:
            continue
        tokens.append((word["x0"], word["x1"], values))

    flat = []
    for x0, x1, values in tokens:
        if len(values) == 1:
            flat.append(((x0 + x1) / 2, values[0]))
        else:
            width = max(x1 - x0, 1)
            for i, value in enumerate(values):
                flat.append((x0 + (i + 0.5) * width / len(values), value))

    used_cols = set()
    for x, value in sorted(flat, key=lambda item: item[0]):
        col = min(range(12), key=lambda i: abs(centers[i] - x))
        if days[col] <= 0:
            nearby = [i for i in nonzero_indexes if i not in used_cols]
            if not nearby:
                continue
            col = min(nearby, key=lambda i: abs(centers[i] - x))
        if col in used_cols:
            continue
        if days[col] <= 0:
            continue
        month_num = 12 - col
        salary_by_month[f"{year}-{month_num:02d}"] = value
        used_cols.add(col)
    return salary_by_month


def extract_salaries(pdf_path: str):
    salary_by_date = {}
    records = []

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            if text.count(",") < 8:
                continue
            words = page.extract_words()
            rows = {}
            for word in words:
                rows.setdefault(round(word["top"]), []).append(word)

            ordered_y = sorted(rows)
            days_rows = []
            for y in ordered_y:
                row_words = sorted(rows[y], key=lambda w: w["x0"])
                parsed = _is_days_row(row_words)
                if parsed is False:
                    continue
                _, day_items = parsed
                year = None
                for nearby in range(y - 2, y + 16):
                    for word in rows.get(nearby, []):
                        if word["x0"] < 700:
                            continue
                        match = re.search(r"((?:13|14)\d{2})", word["text"])
                        if match:
                            year = match.group(1)
                if not year:
                    continue
                days_rows.append((y, year, day_items))

            for idx, (y, year, day_items) in enumerate(days_rows):
                next_y = days_rows[idx + 1][0] if idx + 1 < len(days_rows) else y + 30
                salary_words = []
                for other_y, other_words in rows.items():
                    if y < other_y < min(next_y, y + 28):
                        salary_words.extend(other_words)
                record = _assign_salaries_to_months(salary_words, day_items, year)
                if not record:
                    continue
                latest_month = max(int(date[-2:]) for date in record)
                records.append((y, year, latest_month, record))

    records.sort(key=lambda item: item[0])
    for _, _, _, record in records:
        for date, salary in record.items():
            salary_by_date.setdefault(date, salary)

    return salary_by_date


def _date_sort_key(date_str):
    year, month = date_str.split("-")
    return int(year), int(month)


def map_salary_to_dates(salary_by_date, date_ym, last_year):
    salary_per_date = {}
    all_dates = list(dict.fromkeys(list(date_ym) + list(salary_by_date.keys())))
    for date in all_dates:
        salary_per_date[date] = salary_by_date.get(date, 0)

    candidates = [
        (date, salary)
        for date, salary in salary_per_date.items()
        if salary > 0
    ]
    last_salary = 0
    last_salary_date = ""
    if candidates:
        last_salary_date, last_salary = max(candidates, key=lambda item: _date_sort_key(item[0]))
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
    elif resp.status_code == 404:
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
        year = str(row[13]).strip()
        if not (year.isdigit() and len(year) == 4 and year[:2] in {"13", "14"}):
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
        elif code == 404:
            raise HTTPException(
                            status_code=status.HTTP_404_NOT_FOUND,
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

    salary_by_date = extract_salaries(pdf_path)

    salary_per_date, last_salary, last_salary_date = map_salary_to_dates(
        salary_by_date, date_ym, last_year
    )

    return {
        "salary": salary_per_date,
        "working_day": working_day_map,
        "total_working_days": total_days,
        "last_salary": last_salary,
        "last_salary_date": last_salary_date,
    }


#sample national code0073076724 #2919446755590 #0520936401 #2910286077184 #0066678811 #2934679010533