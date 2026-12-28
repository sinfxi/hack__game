# Cyber Arena — container image for Cloudflare Containers
# Runs the Telegram bot (long polling) + FastAPI panel + APScheduler in one process.

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HOST=0.0.0.0 \
    PORT=8000 \
    TZ=Asia/Tehran

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# Run as an unprivileged user (the default scheduling policy enforces permissions).
RUN useradd --create-home --uid 10001 arena \
    && mkdir -p /data \
    && chown -R arena:arena /app /data
USER arena

EXPOSE 8000

CMD ["python", "-m", "app.main"]
