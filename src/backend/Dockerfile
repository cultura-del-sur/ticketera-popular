FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_PROJECT_ENVIRONMENT=/opt/ticketera-venv \
    UV_LINK_MODE=copy \
    PATH="/opt/ticketera-venv/bin:${PATH}"

WORKDIR /app/backend
RUN python -m pip install --no-cache-dir uv==0.12.23
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY . .
RUN DJANGO_DEBUG=1 DJANGO_SECRET_KEY=build-only-static-asset-key python manage.py collectstatic --noinput
RUN useradd --system --uid 10001 --home-dir /nonexistent ticketera
USER ticketera

EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--error-logfile", "-"]
