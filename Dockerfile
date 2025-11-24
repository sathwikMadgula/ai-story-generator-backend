# Use official Python 3.13 image
FROM python:3.13-slim

# Install curl (needed to install uv)
RUN apt-get update && apt-get install -y curl && apt-get clean

# Install uv (the Python package manager)
RUN curl -LsSf https://astral.sh/uv/install.sh | sh

# uv installs binaries to /root/.local/bin
ENV PATH="/root/.local/bin:${PATH}"

# Work directory inside container
WORKDIR /app

# Copy only dependency files first (for caching)
COPY pyproject.toml uv.lock ./

# Install dependencies using uv
RUN uv sync --frozen

# Copy the rest of the project (excluding .env, venv, .venv)
COPY . .

# Expose FastAPI/Uvicorn port
EXPOSE 8000

# Run FastAPI via uvicorn (installed via uv)
CMD ["uv", "run", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
