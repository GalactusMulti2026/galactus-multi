FROM node:22-alpine AS frontend
WORKDIR /build
COPY package.json ./
RUN npm install --no-audit --no-fund
COPY app/static ./app/static
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN groupadd --system quantumx && useradd --system --gid quantumx --home-dir /app quantumx
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=quantumx:quantumx app ./app
COPY --from=frontend --chown=quantumx:quantumx /build/app/static/auth-app.bundle.js ./app/static/auth-app.bundle.js
USER quantumx
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
