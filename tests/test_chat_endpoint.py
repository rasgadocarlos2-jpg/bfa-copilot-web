"""E2E mínimo: POST /api/chat responde a 3 perguntas-tipo com números."""
from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from bfa_copilot_web.main import app


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


NUM_RE = re.compile(r"\d[\d.,]*")


@pytest.mark.parametrize("message, keyword", [
    ("Simule um crédito habitação de 30M Kz a 20 anos.", "prestação"),
    ("Quanto rende 2 milhões num DP de 1 ano?", "juros"),
    ("Compare DP vs OT para 5M Kz.", "obrigações"),
])
def test_chat_returns_numbers(client, message, keyword):
    r = client.post("/api/chat", json={"message": message})
    assert r.status_code == 200, r.text
    body = r.json()
    assert "reply" in body and body["reply"]
    assert NUM_RE.search(body["reply"]), f"sem números na resposta: {body['reply']}"
    assert keyword.lower() in body["reply"].lower()
    assert len(body["tool_calls"]) >= 1


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_tariff(client):
    r = client.get("/api/tariff")
    assert r.status_code == 200
    assert "v71" in r.json()["info"]
