# CrawlMeme for a private machine (Phase 16): standard library only, unprivileged user, writable data on a volume.
# Build from the repository root:   docker build -f deploy/private/Dockerfile -t crawlmeme .
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000 \
    LOCAL_DB_PATH=/data/crawl.db \
    OPMEM_DB_PATH=/data/memory.db

RUN useradd --system --uid 10001 --home-dir /app --shell /usr/sbin/nologin crawl \
 && mkdir -p /data && chown crawl /data

WORKDIR /app
COPY --chown=root:root api ./api
COPY --chown=root:root bot ./bot
COPY --chown=root:root crawler ./crawler
COPY --chown=root:root data/timeline.json ./data/timeline.json
COPY --chown=root:root scripts ./scripts

USER crawl
EXPOSE 8000
VOLUME ["/data"]
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4).status == 200 else 1)"
CMD ["python", "-m", "crawler.server"]
