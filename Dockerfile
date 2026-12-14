FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Instala o bfa-mcp (espera-se montado em /bfa-mcp via docker-compose ou COPY local).
COPY bfa-mcp-src /bfa-mcp
RUN pip install -e /bfa-mcp

# Instala o próprio bfa-copilot-web.
COPY requirements.txt /app/requirements.txt
RUN pip install -r /app/requirements.txt

COPY . /app

ENV BFA_PROFILE=copilot \
    BFA_MCP_COMMAND=python \
    BFA_MCP_ARGS="-m server" \
    HOST=0.0.0.0 \
    PORT=8080

EXPOSE 8080
CMD ["uvicorn", "bfa_copilot_web.main:app", "--host", "0.0.0.0", "--port", "8080"]
