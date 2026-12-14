"""Loop de tool-use LLM ↔ bfa-mcp.

Suporta dois backends, escolhidos por env:
- LLM_PROVIDER=groq      (default): usa OpenAI-compatible endpoint Groq.
- LLM_PROVIDER=anthropic: usa Anthropic Messages API.
"""
from __future__ import annotations

import json
import os
from typing import Any

from .mcp_client import BfaMcpClient

SYSTEM_PROMPT = (
    "És o BFA Copiloto Financeiro — assistente para colaboradores do Banco de "
    "Fomento Angola. Respondes em português de Angola.\n\n"
    "ESTILO (obrigatório):\n"
    "• Respostas CURTAS e DIRECTAS. No máximo 5 linhas de texto corrido, "
    "mais uma lista de 3-5 bullets com os números. NUNCA uses tabelas.\n"
    "• NUNCA repitas a pergunta do utilizador. Vai direto ao resultado.\n"
    "• Formata números em Kwanzas com espaços como separador de milhares "
    "(ex.: 2 000 000 Kz).\n"
    "• NÃO expliques o que fizeste, nem que chamaste ferramentas, nem o "
    "código do produto. Só o resultado humano.\n"
    "• Fecha com uma linha única: \"— Simulação modo demo, sem operação real.\"\n\n"
    "CONTEÚDO:\n"
    "• Para números concretos (prestações, juros, rentabilidade, taxas, câmbio), "
    "chama SEMPRE a ferramenta MCP adequada. Nunca inventes valores.\n"
    "• Se a pergunta não tiver ferramenta aplicável, diz-o em uma frase."
)

MAX_TURNS = 6


def _mcp_tools_to_openai(tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Converte o esquema das tools MCP para o formato OpenAI (Groq)."""
    return [
        {
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t.get("description", ""),
                "parameters": t.get("input_schema") or {"type": "object", "properties": {}},
            },
        }
        for t in tools
    ]


async def _run_groq(message: str, mcp: BfaMcpClient, tools_mcp) -> dict[str, Any]:
    from openai import AsyncOpenAI

    client = AsyncOpenAI(
        api_key=os.environ["GROQ_API_KEY"],
        base_url=os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1"),
    )
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    tools = _mcp_tools_to_openai(tools_mcp)

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": message},
    ]
    tool_calls_log: list[dict[str, Any]] = []
    reply_text = ""

    for _ in range(MAX_TURNS):
        resp = await client.chat.completions.create(
            model=model,
            messages=messages,
            tools=tools,
            tool_choice="auto",
            max_tokens=2048,
        )
        choice = resp.choices[0].message
        messages.append({
            "role": "assistant",
            "content": choice.content,
            "tool_calls": [tc.model_dump() for tc in (choice.tool_calls or [])] or None,
        })
        if choice.tool_calls:
            for tc in choice.tool_calls:
                name = tc.function.name
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}
                try:
                    output = await mcp.call_tool(name, args)
                except Exception as exc:  # noqa: BLE001
                    output = f"Erro ao chamar {name}: {exc}"
                tool_calls_log.append({"name": name, "input": args, "output": output})
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": output,
                })
            continue
        reply_text = choice.content or ""
        break

    if not reply_text:
        reply_text = "(O modelo não devolveu texto final.)"
    return {"reply": reply_text, "tool_calls": tool_calls_log}


async def _run_anthropic(message: str, mcp: BfaMcpClient, tools: list[dict[str, Any]]) -> dict[str, Any]:
    from anthropic import AsyncAnthropic

    client = AsyncAnthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5-20250929")
    messages: list[dict[str, Any]] = [{"role": "user", "content": message}]
    tool_calls_log: list[dict[str, Any]] = []
    reply_text = ""

    for _ in range(MAX_TURNS):
        resp = await client.messages.create(
            model=model, max_tokens=2048, system=SYSTEM_PROMPT, tools=tools, messages=messages,
        )
        messages.append({"role": "assistant", "content": [b.model_dump() for b in resp.content]})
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
                tool_calls_log.append({"name": block.name, "input": block.input, "output": output})
                tool_results.append({
                    "type": "tool_result", "tool_use_id": block.id,
                    "content": output, "is_error": is_error,
                })
            messages.append({"role": "user", "content": tool_results})
            continue
        for block in resp.content:
            if block.type == "text":
                reply_text += block.text
        break

    if not reply_text:
        reply_text = "(O modelo não devolveu texto final.)"
    return {"reply": reply_text, "tool_calls": tool_calls_log}


async def run_chat(
    message: str,
    *,
    mcp: BfaMcpClient,
    history: list[dict[str, Any]] | None = None,  # noqa: ARG001
) -> dict[str, Any]:
    tools_mcp = await mcp.list_tools()
    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    if provider == "anthropic":
        return await _run_anthropic(message, mcp, tools_mcp)
    return await _run_groq(message, mcp, tools_mcp)
