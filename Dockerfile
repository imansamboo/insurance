FROM python:3.11-slim

WORKDIR /api

# Upgrade build tools first (CRITICAL)
RUN pip install --upgrade pip setuptools wheel

COPY requirements.txt /api/

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

COPY . /api/

RUN pip install "uvicorn[standard]"

EXPOSE 80

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "80"]
