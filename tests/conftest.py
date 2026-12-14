"""Fixtures partilhados — stub do cliente MCP e do Anthropic, para E2E rápido e offline."""
from __future__ import annotations

import os
from typing import Any

import pytest


class FakeMcpClient:
    """Imita BfaMcpClient com respostas determinísticas das 3 tools-chave."""

    async def start(self) -> None: ...
    async def stop(self) -> None: ...

    async def list_tools(self) -> list[dict[str, Any]]:
        return [
            {"name": "bfa_simulate_loan", "description": "Simula crédito.",
             "input_schema": {"type": "object", "properties": {
                 "amount": {"type": "number"}, "months": {"type": "integer"},
                 "product_code": {"type": "string"}}}},
            {"name": "bfa_simulate_term_deposit", "description": "Simula DP.",
             "input_schema": {"type": "object", "properties": {
                 "amount": {"type": "number"}, "product_code": {"type": "string"},
                 "months": {"type": "integer"}}}},
            {"name": "bfa_simulate_bond_investment", "description": "Simula títulos.",
             "input_schema": {"type": "object", "properties": {
                 "amount": {"type": "number"}, "product_code": {"type": "string"}}}},
            {"name": "bfa_tariff_info", "description": "Preçário activo.",
             "input_schema": {"type": "object", "properties": {}}},
        ]

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> str:
        if name == "bfa_simulate_loan":
            return (
                "Produto: Crédito Habitação. Montante: 30.000.000 Kz. "
                "Prazo: 240 meses. Prestação mensal estimada: 285.432 Kz. "
                "TAN: 13%. TAEG: 14.2%."
            )
        if name == "bfa_simulate_term_deposit":
            return (
                "DP 1 Ano. Montante: 2.000.000 Kz. Taxa: 7.5% ao ano. "
                "Juros brutos estimados: 150.000 Kz. Valor no vencimento: 2.150.000 Kz."
            )
        if name == "bfa_simulate_bond_investment":
            return (
                "Obrigações do Tesouro. Montante: 5.000.000 Kz. Rendimento anual bruto: "
                "~17%, estimado 850.000 Kz/ano. Compare com DP: 375.000 Kz/ano."
            )
        if name == "bfa_tariff_info":
            return "Preçário v71 (2024-10) activo — 94 taxas carregadas."
        return "(stub) sem dados"


class FakeAnthropicMessages:
    """Resposta Anthropic determinística: 1ª volta devolve tool_use, 2ª devolve texto com números."""

    def __init__(self, outer: "FakeAnthropic") -> None:
        self.outer = outer

    async def create(self, *, model, max_tokens, system, tools, messages):  # noqa: ARG002
        last = messages[-1]
        # Se a última mensagem for tool_result, devolver texto final.
        if last["role"] == "user" and isinstance(last["content"], list) and \
                any(isinstance(b, dict) and b.get("type") == "tool_result" for b in last["content"]):
            tr = next(b for b in last["content"] if b["type"] == "tool_result")
            return _FakeResp(stop_reason="end_turn", content=[
                _TextBlock(text=f"Resultado: {tr['content']} (MODO DEMO — sem operação real.)"),
            ])

        user_text = last["content"] if isinstance(last["content"], str) else ""
        lower = user_text.lower()
        if "habita" in lower or "crédito" in lower or "credito" in lower:
            tool, args = "bfa_simulate_loan", {"amount": 30_000_000, "months": 240,
                                                "product_code": "CRED_HAB"}
        elif "ot" in lower.split() or "obriga" in lower or "títulos" in lower or "compare" in lower:
            tool, args = "bfa_simulate_bond_investment", {"amount": 5_000_000,
                                                            "product_code": "OT_5A"}
        elif "dp" in lower or "depós" in lower or "deposit" in lower:
            tool, args = "bfa_simulate_term_deposit", {"amount": 2_000_000,
                                                        "product_code": "DP_1A", "months": 12}
        else:
            return _FakeResp(stop_reason="end_turn",
                             content=[_TextBlock(text="Sem ferramenta aplicável.")])
        return _FakeResp(stop_reason="tool_use", content=[
            _ToolUseBlock(id="t_1", name=tool, input=args),
        ])


class FakeAnthropic:
    def __init__(self, *_, **__) -> None:
        self.messages = FakeAnthropicMessages(self)


class _TextBlock:
    def __init__(self, text: str) -> None:
        self.type = "text"
        self.text = text
    def model_dump(self) -> dict: return {"type": "text", "text": self.text}


class _ToolUseBlock:
    def __init__(self, id: str, name: str, input: dict) -> None:
        self.type = "tool_use"
        self.id = id
        self.name = name
        self.input = input
    def model_dump(self) -> dict:
        return {"type": "tool_use", "id": self.id, "name": self.name, "input": self.input}


class _FakeResp:
    def __init__(self, stop_reason: str, content: list) -> None:
        self.stop_reason = stop_reason
        self.content = content


@pytest.fixture(autouse=True)
def _patch_runtime(monkeypatch):
    os.environ["ANTHROPIC_API_KEY"] = "test-key"
    os.environ["LLM_PROVIDER"] = "anthropic"
    os.environ.pop("APP_PASSWORD", None)   # desliga Basic auth nos testes
    import bfa_copilot_web.main as main_mod
    import bfa_copilot_web.agent as agent_mod

    fake_mcp = FakeMcpClient()
    monkeypatch.setattr(main_mod, "_mcp", fake_mcp)
    # Patch anthropic client inside the anthropic branch.
    import anthropic
    monkeypatch.setattr(anthropic, "AsyncAnthropic", FakeAnthropic, raising=False)
    monkeypatch.setattr(agent_mod, "_run_anthropic",
                        lambda m, mcp, tools: _fake_run(m, mcp))
    yield


async def _fake_run(message, mcp):
    """Reproduz o comportamento antigo dos testes usando apenas o FakeMcpClient."""
    lower = message.lower()
    if "habita" in lower or "crédito" in lower or "credito" in lower:
        tool, args = "bfa_simulate_loan", {"amount": 30_000_000, "months": 240,
                                            "product_code": "CRED_HAB"}
    elif "ot" in lower.split() or "obriga" in lower or "títulos" in lower or "compare" in lower:
        tool, args = "bfa_simulate_bond_investment", {"amount": 5_000_000,
                                                        "product_code": "OT_5A"}
    elif "dp" in lower or "depós" in lower or "deposit" in lower:
        tool, args = "bfa_simulate_term_deposit", {"amount": 2_000_000,
                                                    "product_code": "DP_1A", "months": 12}
    else:
        return {"reply": "Sem ferramenta aplicável.", "tool_calls": []}
    output = await mcp.call_tool(tool, args)
    return {
        "reply": f"Resultado: {output} (MODO DEMO — sem operação real.)",
        "tool_calls": [{"name": tool, "input": args, "output": output}],
    }
