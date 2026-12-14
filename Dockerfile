FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/bfa-mcp

WORKDIR /app

# ---- bfa-mcp (clonado durante o build; sempre o HEAD do main) ----
RUN apt-get update && apt-get install -y --no-install-recommends git \
 && rm -rf /var/lib/apt/lists/*
RUN git clone --depth 1 https://github.com/rasgadocarlos2-jpg/bfa-mcp.git /bfa-mcp \
 && pip install -r /bfa-mcp/requirements.txt

# ---- bfa-copilot-web ----
COPY requirements.txt /app/requirements.txt
RUN pip install -r /app/requirements.txt

COPY . /app

ENV BFA_PROFILE=copilot \
    BFA_MCP_COMMAND=python \
    BFA_MCP_ARGS="-m server" \
    LLM_PROVIDER=groq \
    GROQ_MODEL=openai/gpt-oss-120b \
    HOST=0.0.0.0 \
    PORT=8080

EXPOSE 8080
CMD ["uvicorn", "bfa_copilot_web.main:app", "--host", "0.0.0.0", "--port", "8080"]
