FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    cron \
    nano \
    procps \
    curl \
    unzip \
    libjpeg-dev \
    libfreetype6-dev \
    zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p data/raw/leyes logs

RUN echo "0 */6 * * * /usr/local/bin/python3 /app/src/scraping/downloader.py >> /app/logs/cron.log 2>&1" >> /etc/cron.d/informator && \
    echo "0 4 * * * /usr/local/bin/python3 /app/src/nlp/summarizer.py >> /app/logs/cron.log 2>&1" >> /etc/cron.d/informator && \
    echo "0 12 * * * /usr/local/bin/python3 /app/src/bot/x_bot.py >> /app/logs/cron.log 2>&1" >> /etc/cron.d/informator && \
    echo "0 9 * * 1 /usr/local/bin/python3 /app/src/bot/newsletter.py >> /app/logs/cron.log 2>&1" >> /etc/cron.d/informator && \
    echo "0 3 * * 0 /usr/local/bin/python3 /app/src/scraping/legisladores_scraper.py >> /app/logs/cron.log 2>&1" >> /etc/cron.d/informator && \
    echo "0 */6 * * * /usr/local/bin/python3 /app/src/scraping/proyectos_scraper.py >> /app/logs/cron.log 2>&1" >> /etc/cron.d/informator && \
    echo "0 6 * * * /usr/local/bin/python3 /app/src/scraping/noticias_scraper.py >> /app/logs/cron.log 2>&1" >> /etc/cron.d/informator && \
    echo "5 11 * * * /usr/local/bin/python3 /app/src/bot/image_selector.py >> /app/logs/cron.log 2>&1" >> /etc/cron.d/informator && \
    echo "10 11 * * * /usr/local/bin/python3 /app/src/bot/image_generator.py >> /app/logs/cron.log 2>&1" >> /etc/cron.d/informator && \
    echo "0 2 1 * * /usr/local/bin/python3 /app/src/scraping/rupe_scraper.py >> /app/logs/cron.log 2>&1" >> /etc/cron.d/informator && \
    echo "0 3 1 * * /usr/local/bin/python3 /app/src/scraping/compras_scraper.py >> /app/logs/cron.log 2>&1" >> /etc/cron.d/informator && \
    echo "0 4 1 */3 * /usr/local/bin/python3 /app/src/scraping/intendencias_scraper.py >> /app/logs/cron.log 2>&1" >> /etc/cron.d/informator && \
    echo "0 5 1 1,8 * /usr/local/bin/python3 /app/src/scraping/gasto_scraper.py >> /app/logs/cron.log 2>&1" >> /etc/cron.d/informator && \
    chmod 0644 /etc/cron.d/informator && \
    crontab /etc/cron.d/informator

CMD ["sh", "-c", "printenv > /etc/environment && cron -f"]
