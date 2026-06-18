FROM python:3.11-slim

WORKDIR /app

RUN apt-get update -qq && apt-get install -y -qq \
    libgl1-mesa-glx libglib2.0-0 libsm6 libxext6 libxrender-dev libgomp1 \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

COPY . .

RUN mkdir -p /app/data/sqlite /app/data/chromadb /app/data/uploads /app/data/models

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD python3 -c "import urllib.request; urllib.request.urlopen('http://localhost:8878/health')"

EXPOSE 8878

CMD ["python3", "main.py"]
