FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_DEBUG=false \
    AUTO_SEED=true \
    PORT=7860

WORKDIR /app

COPY src/requirements.txt ./src/requirements.txt
RUN pip install --no-cache-dir -r src/requirements.txt

COPY src ./src

RUN mkdir -p /app/src/app/static/uploads/orders

EXPOSE 7860

CMD ["sh", "-c", "gunicorn --chdir src --preload --bind 0.0.0.0:${PORT:-7860} --workers 2 --threads 4 wsgi:app"]
