FROM python:3.11-slim

WORKDIR /app

RUN apt-get update --fix-missing && \
    apt-get install -y --no-install-recommends \
    poppler-utils \
    libgl1 \
    libglib2.0-0 \
    gcc \
    g++ \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip setuptools wheel && \
    pip install --no-cache-dir -r requirements.txt

RUN python -c "import easyocr; easyocr.Reader(['pt', 'en'], gpu=False)"

COPY . .

RUN mkdir -p uploads instance

EXPOSE 5000

CMD ["python", "app.py"]