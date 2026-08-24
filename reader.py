import pdfplumber
import re

FILE = "sabeghe_1404_06_11.pdf"

list_pattern = re.compile(r"لیست\s*\d+\s*(\d{4})")

salary_pattern = re.compile(r"[\d,]{3,}")

def extract_number(num):
    """تبدیل رشته عددی با کاما به عدد صحیح"""
    return int(num.replace(",", ""))

lists = {}

with pdfplumber.open(FILE) as pdf:
    print("start")
    current_year = None

    for page in pdf.pages:
        text = page.extract_text()
        if not text:
            continue
        for line in text.split("\n"):
            match = list_pattern.search(line)
            if match:
                current_year = match.group(1)
                if current_year not in lists:
                    lists[current_year] = []
                continue
            if current_year:
                salaries = salary_pattern.findall(line)
                for s in salaries:
                    if len(s.replace(",", "")) >= 3:
                        lists[current_year].append(extract_number(s))

result = {}
for year, values in lists.items():
    non_zero = [v for v in values if v != 0]
    result[year] = {
        "count_non_zero_months": len(non_zero),
        "last_non_zero_salary": non_zero[-1] if non_zero else 0
    }

for year, info in result.items():
    print("سال:", year)
    print("  تعداد ماه‌های غیرصفر:", info["count_non_zero_months"])
    print("  آخرین دستمزد:", info["last_non_zero_salary"])
    print("-" * 40)
