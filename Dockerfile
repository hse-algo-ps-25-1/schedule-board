FROM python:3.14-slim-bookworm

WORKDIR /app

ENV UV_PYTHON_DOWNLOADS=never

RUN pip install --no-cache-dir uv==0.12.23

COPY pyproject.toml uv.lock ./
COPY src ./src
RUN uv sync --frozen --no-dev --no-editable

COPY implementations ./implementations

ENV SCHEDULE_BOARD_IMPLEMENTATIONS=/app/implementations
ENV PATH="/app/.venv/bin:$PATH"

EXPOSE 8000

CMD ["uvicorn", "schedule_board.controller.app:app", "--host", "0.0.0.0", "--port", "8000"]
