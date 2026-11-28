FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY pyproject.toml alembic.ini requirements.loc[k] ./
COPY app ./app
COPY alembic ./alembic
COPY tests ./tests
# Com requirements.lock (versões travadas, inclusive as transitivas) a instalação é reproduzível.
RUN if [ -f requirements.lock ]; then \
      pip install --no-cache-dir -c requirements.lock -e ".[dev]"; \
    else \
      pip install --no-cache-dir -e ".[dev]"; \
    fi
RUN useradd --create-home appuser && chown -R appuser /srv
USER appuser
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
