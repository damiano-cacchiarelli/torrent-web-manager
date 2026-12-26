FROM --platform=$BUILDPLATFORM node:22-bookworm-slim AS frontend
WORKDIR /ui
COPY src/web-ui/package*.json ./
RUN npm ci
COPY src/web-ui/ ./
RUN npm run build

FROM python:3.14-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 TWM_TASK_DB=/data/media-tasks.sqlite3
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && mkdir /data /logs && chown 10001:10001 /data /logs
COPY src/*.py src/
COPY src/api/ src/api/
COPY src/clients/ src/clients/
COPY src/services/ src/services/
COPY --from=frontend /ui/dist/ src/web-ui/dist/
ARG APP_VERSION=dev
ARG REVISION=unknown
RUN printf '%s\n' "$APP_VERSION" > src/VERSION
LABEL org.opencontainers.image.version="$APP_VERSION" \
      org.opencontainers.image.revision="$REVISION"
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
