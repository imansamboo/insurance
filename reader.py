import pdfplumber
import re

FILE = "sabeghe_1404_06_11.pdf"

# الگو برای تشخیص شروع هر لیست (مثال: لیست81399)
list_pattern = re.compile(r"لیست\s*\d+\s*(\d{4})")

# الگو برای پیدا کردن مبالغ حقوق (اعداد با جداکننده کاما)
salary_pattern = re.compile(r"[\d,]{3,}")

def extract_number(num):
    """تبدیل رشته عددی با کاما به عدد صحیح"""
    return int(num.replace(",", ""))

lists = {}  # year → list of salaries

with pdfplumber.open(FILE) as pdf:
    print("start")
    current_year = None

    for page in pdf.pages:
        text = page.extract_text()
        # print(text)
        # print("end")
        if not text:
            continue

        # پیدا کردن لیست/سال جدید
        for line in text.split("\n"):
            print(20*"*")
            print(line)
            match = list_pattern.search(line)
            if match:
                current_year = match.group(1)
                if current_year not in lists:
                    lists[current_year] = []
                continue

            # اگر داخل یک لیست هستیم، حقوق‌ها را پیدا کن
            if current_year:
                salaries = salary_pattern.findall(line)
                for s in salaries:
                    # صفرهای کامل (مثل 000000) را هم سطرهای غیرحقوق فیلتر می‌کنیم
                    if len(s.replace(",", "")) >= 3:
                        lists[current_year].append(extract_number(s))

# پردازش نهایی
result = {}
for year, values in lists.items():
    non_zero = [v for v in values if v != 0]
    result[year] = {
        "count_non_zero_months": len(non_zero),
        "last_non_zero_salary": non_zero[-1] if non_zero else 0
    }

# چاپ خروجی
for year, info in result.items():
    print("سال:", year)
    print("  تعداد ماه‌های غیرصفر:", info["count_non_zero_months"])
    print("  آخرین دستمزد:", info["last_non_zero_salary"])
    print("-" * 40)
