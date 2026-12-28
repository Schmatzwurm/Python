FROM ubuntu:26.04

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-pip python3-venv \
    && rm -rf /var/lib/apt/lists/* \
    && python3 -m venv /opt/venv

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
COPY docker-entrypoint.sh /usr/local/bin/learning-log-entrypoint
RUN chmod +x /usr/local/bin/learning-log-entrypoint \
    && mkdir -p /app/data \
    && chown -R 1000:1000 /app/data

EXPOSE 8000
ENTRYPOINT ["/usr/local/bin/learning-log-entrypoint"]
