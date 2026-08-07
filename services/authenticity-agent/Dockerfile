FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Create package structure for absolute imports
RUN mkdir -p /app/services/authenticity_agent
COPY . /app/services/authenticity_agent/

ENV PYTHONPATH=/app

CMD ["uvicorn", "services.authenticity_agent.main:app", "--host", "0.0.0.0", "--port", "8002"]
