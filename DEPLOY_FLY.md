# Deploy no fly.io — passo a passo

Objectivo: publicar a demo em `https://bfa-copiloto.fly.dev` (ou outro nome),
protegida por HTTP Basic auth. Custo esperado: **0 Kz/mês** no free tier
(máquina adormece quando sem tráfego, Groq cobra por pedido).

## 0. Instalar o flyctl (uma vez)

No **PowerShell** (como administrador):

```powershell
iwr https://fly.io/install.ps1 -useb | iex
```

Depois reabre o PowerShell e verifica:

```powershell
fly version
```

## 1. Criar conta e login

```powershell
fly auth signup      # abre browser; grátis, sem cartão
# ou se já tens:
fly auth login
```

## 2. Launch (apenas da primeira vez)

Na pasta do projecto:

```powershell
cd C:\Users\Carlos Rasgado\Desktop\bfa-copilot-web
fly launch --no-deploy --copy-config --name bfa-copiloto
```

Responde:
- *Would you like to set up a Postgresql / Redis?* → **No**
- *Would you like to deploy now?* → **No** (ainda faltam secrets).

Se o nome `bfa-copiloto` estiver tomado, escolhe outro (`bfa-copiloto-demo`
por exemplo) e actualiza o `app = ` em `fly.toml`.

## 3. Definir os segredos

A chave Groq e a palavra-passe NUNCA vão para o git. Ficam no armazém
de segredos do fly.io:

```powershell
fly secrets set `
  GROQ_API_KEY=gsk_a_tua_chave_groq `
  APP_PASSWORD=uma-pass-forte-para-partilhar
```

## 4. Deploy

```powershell
fly deploy
```

Primeira vez demora ~2-3 min (build do Docker, instalação). Depois é rápido.

## 5. Abrir

```powershell
fly open
```

Browser vai pedir `Utilizador` e `Palavra-passe`:
- **Utilizador**: `bfa` (ou o que puseste em `APP_USER` na `fly.toml`).
- **Palavra-passe**: o que definiste em `APP_PASSWORD` no passo 3.

URL fica algo como `https://bfa-copiloto.fly.dev`. Esse é o link que mandas
ao Pedro Mendes / Benur Cardoso.

## Operações comuns

```powershell
fly logs                          # ver o que acontece em tempo real
fly status                        # estado das máquinas
fly secrets list                  # segredos (sem revelar valores)
fly secrets unset APP_PASSWORD    # tirar protecção
fly scale count 1                 # manter 1 máquina sempre acordada
fly scale memory 1024             # subir RAM
fly apps destroy bfa-copiloto     # eliminar tudo
```

## Trocar a palavra-passe

```powershell
fly secrets set APP_PASSWORD=nova-pass-forte
```

O deploy é reiniciado automaticamente. Os utilizadores vão ter de fechar e
reabrir o browser para o Basic auth re-perguntar.

## Trocar modelo / provider

```powershell
# mudar para Claude (mais caro, melhor qualidade)
fly secrets set ANTHROPIC_API_KEY=sk-ant-xxx
fly secrets set LLM_PROVIDER=anthropic
fly deploy   # apenas se mudares env que não seja secret
```

## Domínio próprio (opcional)

```powershell
fly certs create copiloto.seu-dominio.com
# depois adicionar CNAME no DNS a apontar para bfa-copiloto.fly.dev
```

## Custo

- **Idle**: a máquina adormece após ~5min sem pedidos → **0 Kz**.
- **Acordar**: primeiro pedido demora +2-5s a ligar a máquina.
- **Groq**: cobra por token. Com free tier, demos típicas cabem sem pagar.
- **Hobby plan do fly.io** (gratuito): 3 máquinas 256-512 MB, 160 GB
  transferência/mês. Mais que suficiente.
