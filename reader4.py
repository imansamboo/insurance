import pdfplumber
import re

pdf_path = "document-1.pdf"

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
last_12 = salaries
last_12 = last_12[::-1]

for i, s in enumerate(last_12, 1):
    print(f"{i}: {s:,}")
