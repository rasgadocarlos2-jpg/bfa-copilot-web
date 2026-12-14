# Deployment — BFA Copiloto Web

## Local (docker-compose)

```bash
# 1. Copiar o código do bfa-mcp para junto do contexto de build
cp -R ../bfa-mcp ./bfa-mcp-src

# 2. .env
cp .env.example .env
# editar ANTHROPIC_API_KEY=...

# 3. Up
docker compose build
docker compose up -d
# http://localhost:8080
```

## Local sem Docker

```bash
python -m venv .venv && source .venv/bin/activate   # (Windows: .venv\Scripts\activate)
pip install -e ../bfa-mcp
pip install -r requirements.txt
cp .env.example .env   # preencher ANTHROPIC_API_KEY
uvicorn bfa_copilot_web.main:app --reload --port 8080
```

## fly.io

```bash
fly launch --no-deploy --copy-config --name bfa-copilot-web
fly secrets set ANTHROPIC_API_KEY=sk-ant-...
fly deploy
```

`fly.toml` (sugestão):

```toml
app = "bfa-copilot-web"
primary_region = "lhr"
[build]
  dockerfile = "Dockerfile"
[http_service]
  internal_port = 8080
  force_https = true
  auto_stop_machines = true
  auto_start_machines = true
  min_machines_running = 0
```

## Railway / Render

* Build: `Dockerfile` (root).
* Porta exposta: `8080`.
* Variáveis: `ANTHROPIC_API_KEY`, opcionalmente `ANTHROPIC_MODEL`.
* Copiar `bfa-mcp` para `./bfa-mcp-src` antes de push (ou tornar o `bfa-mcp`
  num submódulo git; ver Fase 2).

## Fase 2 — pilotos reais

* IP allow-list ou basic-auth atrás do CDN (Cloudflare Access, fly-proxy auth).
* Logging estruturado para tráfego + anonimização de PII.
* Observabilidade: Sentry (já suportado pela stack).
* Branding white-label por tenant.
