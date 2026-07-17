# syntax=docker/dockerfile:1
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MOOD_BOT_DATA_DIR=/data

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir --requirement requirements.txt

COPY mood_bot.py ./

RUN useradd --create-home --uid 10001 moodbot \
    && mkdir --parents /data \
    && chown moodbot:moodbot /data

USER moodbot
VOLUME ["/data"]

CMD ["python", "mood_bot.py"]
