FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    cron \
    nano \
    procps \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p data/raw/leyes logs

RUN echo "0 */6 * * * . /etc/environment; /usr/local/bin/python3 /app/src/scraping/downloader.py >> /app/logs/cron.log 2>&1" >> /etc/cron.d/informator && \
    echo "0 4 * * * . /etc/environment; /usr/local/bin/python3 /app/src/nlp/summarizer.py >> /app/logs/cron.log 2>&1" >> /etc/cron.d/informator && \
    echo "0 12 * * * . /etc/environment; /usr/local/bin/python3 /app/src/bot/x_bot.py >> /app/logs/cron.log 2>&1" >> /etc/cron.d/informator && \
    chmod 0644 /etc/cron.d/informator && \
    crontab /etc/cron.d/informator

CMD printenv > /etc/environment && cron -f