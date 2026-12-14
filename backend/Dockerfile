FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY backend/requirements.txt backend/
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/ backend/
COPY site/ site/
COPY cbu.json .
USER 10001:10001
CMD ["uvicorn","backend.api:app","--host","0.0.0.0","--port","8080"]
