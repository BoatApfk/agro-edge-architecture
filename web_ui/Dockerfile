FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

COPY pyproject.toml ./
RUN uv sync --no-install-project --no-dev

COPY app.py ./

EXPOSE 7071

CMD ["uv", "run", "--no-project", "streamlit", "run", "app.py", "--server.port=7071", "--server.address=0.0.0.0"]
