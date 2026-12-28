FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN groupadd --system quantumx && useradd --system --gid quantumx --home-dir /app quantumx
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=quantumx:quantumx app ./app
USER quantumx
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
