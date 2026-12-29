FROM python:3.13-slim
WORKDIR /lab
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY *.py *.sql dashboard.html ./
CMD ["python","-m","uvicorn","app:app","--host","0.0.0.0","--port","8000"]
