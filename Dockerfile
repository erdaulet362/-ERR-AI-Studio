FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN mkdir -p data && useradd -r -u 10001 -m -d /home/studio studio && chown -R studio:studio /app
ENV HOME=/home/studio ERR_HEAVY_LOCK=/app/data/heavy.lock
USER studio
EXPOSE 3000
CMD ["python", "server.py"]

