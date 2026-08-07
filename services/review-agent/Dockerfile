FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Create package structure for absolute imports
RUN mkdir -p /app/services/review_agent
COPY . /app/services/review_agent/

ENV PYTHONPATH=/app

CMD ["uvicorn", "services.review_agent.main:app", "--host", "0.0.0.0", "--port", "8003"]
