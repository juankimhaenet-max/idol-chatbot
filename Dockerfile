FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /usr/local/bin/uv
WORKDIR /srv/app
ENV UV_PYTHON_DOWNLOADS=never \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/srv/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock .python-version README.md ./
RUN uv sync --locked --no-dev --no-install-project --no-cache \
    && useradd --uid 10001 --create-home chatbot \
    && install -d -o chatbot -g chatbot /srv/storage /srv/storage/photos

COPY app/ ./app/
COPY data/ ./data/
ENV IDOL_STORAGE_DIR=/srv/storage IDOL_PHOTOS_ENABLED=0
USER chatbot
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
