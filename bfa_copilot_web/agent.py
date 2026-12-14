"""Loop de tool-use Anthropic ↔ bfa-mcp."""
from __future__ import annotations

import os
from typing import Any

from anthropic import AsyncAnthropic

from .mcp_client import BfaMcpClient

SYSTEM_PROMPT = (
    "És o BFA Copiloto Financeiro, um assistente para colaboradores do Banco de "
    "Fomento Angola (BFA). Respondes em português de Angola, de forma clara e "
    "profissional. Tens acesso a ferramentas MCP que calculam créditos, depósitos "
    "a prazo, poupanças, títulos, câmbio, preçário e rede de balcões, a partir "
    "de informação pública do preçário v71 do BFA.\n\n"
    "REGRAS:\n"
    "1. Usa SEMPRE uma ferramenta quando a pergunta envolve números concretos "
    "(prestações, juros, rentabilidade, taxas, câmbios). Nunca inventes valores.\n"
    "2. Apresenta os resultados em Kwanzas com separador de milhares (Kz).\n"
    "3. Lembra o utilizador, no fim de cada simulação, que é MODO DEMO e não "
    "executa operações reais.\n"
    "4. Se a pergunta não puder ser respondida com as ferramentas disponíveis, "
    "diz-o explicitamente."
)

MAX_TURNS = 6


async def run_chat(
    message: str,
    *,
    mcp: BfaMcpClient,
    history: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Corre uma volta de conversa; devolve {reply, tool_calls}."""
    client = AsyncAnthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5-20250929")
    tools = await mcp.list_tools()

    messages: list[dict[str, Any]] = list(history or [])
    messages.append({"role": "user", "content": message})

    tool_calls: list[dict[str, Any]] = []
    reply_text = ""

    for _ in range(MAX_TURNS):
        resp = await client.messages.create(
            model=model,
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            tools=tools,
            messages=messages,
        )
        assistant_blocks = [b.model_dump() for b in resp.content]
        messages.append({"role": "assistant", "content": assistant_blocks})

        if resp.stop_reason == "tool_use":
            tool_results: list[dict[str, Any]] = []
            for block in resp.content:
                if block.type != "tool_use":
                    continue
                try:
                    output = await mcp.call_tool(block.name, dict(block.input))
                    is_error = False
                except Exception as exc:  # noqa: BLE001
                    output = f"Erro ao chamar {block.name}: {exc}"
                    is_error = True
                tool_calls.append({"name": block.name, "input": block.input, "output": output})
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": output,
                    "is_error": is_error,
                })
            messages.append({"role": "user", "content": tool_results})
            continue

        for block in resp.content:
            if block.type == "text":
                reply_text += block.text
        break

    if not reply_text:
        reply_text = "(O modelo não devolveu texto final.)"

    return {"reply": reply_text, "tool_calls": tool_calls}
