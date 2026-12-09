# KohaRoute: one container. Stage 1 builds the React app, stage 2 runs FastAPI and serves it.

# ---- 1) frontend build ----
FROM node:20-alpine AS frontend
WORKDIR /app/frontend
# Empty = call /api on the same address (FastAPI serves the page and the API together).
ENV VITE_API_BASE_URL=""
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---- 2) backend + built frontend ----
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    KOHA_ENV=production \
    PHOTO_STORAGE_DIR=/tmp/koharoute/photos \
    DATABASE_URL=sqlite:////tmp/koharoute/koharoute.db \
    PORT=10000
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/app backend/app
COPY deploy/serve.py deploy/serve.py
COPY --from=frontend /app/frontend/dist frontend/dist
# Run as a normal user, not root.
RUN useradd --create-home koha && mkdir -p /tmp/koharoute && chown koha /tmp/koharoute
USER koha
EXPOSE 10000
CMD ["python", "deploy/serve.py"]
