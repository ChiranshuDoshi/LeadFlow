FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY leadflow ./leadflow
RUN python -m leadflow.scoring.train
CMD ["uvicorn", "leadflow.api:app", "--host", "0.0.0.0", "--port", "8000"]
