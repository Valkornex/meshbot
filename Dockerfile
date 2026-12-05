# MeshBot: private live map and bots for a MeshCore group.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    MESHBOT_HOST=0.0.0.0 MESHBOT_PORT=8080 MESHBOT_DATA=/data

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY meshbot ./meshbot

# Runs as an unprivileged user that may open serial ports (group dialout).
RUN useradd --system --uid 1000 --groups dialout meshbot && mkdir -p /data && chown meshbot /data
USER meshbot
VOLUME /data
EXPOSE 8080

HEALTHCHECK --interval=60s --timeout=5s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8080/api/setup/state')"
CMD ["python", "-m", "meshbot"]
