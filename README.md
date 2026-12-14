# BFA Copiloto Web

## 🌐 Demo ao vivo

**https://bfa-copiloto.fly.dev**

Protegida por utilizador e palavra-passe para evitar abuso do LLM.
Para testar, contacte **rasgadocarlos2@gmail.com** com uma linha a dizer
quem é e que quer experimentar — envio as credenciais por email no mesmo dia.

Primeira resposta demora alguns segundos (a máquina adormece quando
ninguém usa; acorda ao primeiro pedido).

---

**Camada de produto open-source sobre o servidor MCP [`bfa-mcp`](https://github.com/rasgadocarlos2-jpg/bfa-mcp).**

Uma página web de chat onde um gestor de balcão, colaborador do call center ou
decisor da área de Inovação do Banco de Fomento Angola pode perguntar, em
português:

> "Quanto rende 2 milhões num DP de 1 ano?"
>
> "Simule um crédito habitação de 30M Kz a 20 anos."
>
> "Compare rentabilidade de um DP vs Obrigações do Tesouro para 5M Kz."

…e recebe a resposta formatada, calculada por 19 ferramentas MCP (perfil
`copilot`) que lêem o preçário público v71 do BFA. **Sem instalar Python, sem
editar `claude_desktop_config.json`, sem tocar em sistemas reais.**

![Demo](https://img.shields.io/badge/modo-demo-orange) ![Licença](https://img.shields.io/badge/licença-MIT-blue) ![Base](https://img.shields.io/badge/base-bfa--mcp-informational)

---

## Para quem é

| Camada                       | Repositório                    | Finalidade                                                                 |
| ---------------------------- | ------------------------------ | -------------------------------------------------------------------------- |
| Núcleo MCP (open-source)     | `rasgadocarlos2-jpg/bfa-mcp`   | 19 tools, preçário externalizado, 94 testes. Usável directo em Claude Desktop. |
| **Camada web (este repo)**   | `bfa-copilot-web`              | UI de demo para decisores não-técnicos. `docker-compose up` e já está.     |
| Implementação empresarial    | *(fase 2, piloto BFA)*         | White-label, IP allow-list, SLA, integração com sistemas reais. Pago.      |

---

## Arranque rápido (local, sem Docker)

```bash
git clone https://github.com/rasgadocarlos2-jpg/bfa-copilot-web
cd bfa-copilot-web

python -m venv .venv
.venv/Scripts/activate      # Windows
# source .venv/bin/activate # macOS/Linux

pip install -e ../bfa-mcp   # clonar `bfa-mcp` ao lado desta pasta primeiro
pip install -r requirements.txt

cp .env.example .env
# editar .env:  ANTHROPIC_API_KEY=sk-ant-...

uvicorn bfa_copilot_web.main:app --reload --port 8080
```

Abrir <http://localhost:8080>.

## Docker Compose

```bash
cp -R ../bfa-mcp ./bfa-mcp-src
cp .env.example .env         # preencher ANTHROPIC_API_KEY
docker compose up --build
```

Ver [`DEPLOYMENT.md`](./DEPLOYMENT.md) para fly.io / Railway / Render.

---

## Arquitectura

```
┌────────────┐   HTTP    ┌────────────────┐   stdio   ┌──────────┐
│ Browser    │ ────────▶ │ FastAPI        │ ────────▶ │ bfa-mcp  │
│ (Alpine.js)│           │ /api/chat      │           │ (python) │
└────────────┘           │                │           └──────────┘
                         │ Anthropic      │
                         │ tool-use loop  │
                         └────────────────┘
```

* O FastAPI arranca `bfa-mcp` como subprocesso stdio (perfil `copilot` por
  default — só ferramentas de simulação, preçário, câmbio, rede e
  aconselhamento; nunca core banking).
* O endpoint `POST /api/chat` corre um loop Anthropic Messages API com
  tool-use sobre as 19 tools do perfil. Máximo 6 voltas por mensagem.
* O frontend é uma página estática (HTML + Alpine.js) servida pelo próprio
  FastAPI.

---

## Testes

```bash
.venv/Scripts/python.exe -m pytest
```

Cobre `POST /api/chat` com três perguntas-tipo (crédito habitação, DP 1 ano,
DP vs OT), `/api/health` e `/api/tariff`. Usa stubs do `BfaMcpClient` e do
cliente Anthropic — zero chamadas externas, offline.

---

## Diferença vs demo técnica em Claude Desktop

| Dimensão                     | Claude Desktop + `bfa-mcp`                 | `bfa-copilot-web`                            |
| ---------------------------- | ------------------------------------------ | -------------------------------------------- |
| Instalação do utilizador     | Python, `pip`, editar JSON de config       | nenhuma — abrir URL                          |
| Branding                     | logo da Anthropic                          | "BFA Copiloto Financeiro"                    |
| Partilha                     | 1 utilizador por máquina                   | partilhável por URL / intranet               |
| Deploy corporativo           | impossível                                 | Docker, fly.io, Railway, on-prem             |
| Modelos                      | fixo no cliente                            | Claude Sonnet 4.5+ via API                   |

---

## Fase 2 — "Implementação Empresarial"

A camada deste repositório é o *demonstrador* da oferta comercial descrita no
[README do bfa-mcp](https://github.com/rasgadocarlos2-jpg/bfa-copilot-web/..).
Pilotos de 2,5–4,5M Kz incluem:

* branding BFA white-label
* IP allow-list / SSO corporativo
* integração com preçário vivo + feeds internos
* SLA, logging estruturado, Sentry
* manutenção mensal 200–300K Kz

Contacto: **rasgadocarlos2@gmail.com**

---

## Aviso

**Modo demo.** Nenhuma operação bancária real é executada. Todos os cálculos
usam o preçário v71 público do BFA. Este projecto não é afiliado nem
endossado pelo Banco de Fomento Angola. Licença MIT.
