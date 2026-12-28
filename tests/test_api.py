from fastapi.testclient import TestClient

import api
from app.rag import build_prompt

client = TestClient(api.app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ask_returns_answer(monkeypatch):
    def fake_answer(question):
        return "Fake answer [remote_work_policy.md]"

    monkeypatch.setattr(api, "answer_question", fake_answer)

    response = client.post("/ask", json={"question": "How many days can I work from home?"})
    assert response.status_code == 200
    assert response.json()["answer"] == "Fake answer [remote_work_policy.md]"


def test_ask_without_question_is_rejected():
    response = client.post("/ask", json={})
    assert response.status_code == 422


def test_build_prompt_contains_chunks_and_question():
    top_results = [
        {"source": "vacation_policy.md", "text": "You get 25 days.", "score": 0.9},
    ]
    prompt = build_prompt("How many vacation days?", top_results)
    assert "[vacation_policy.md] You get 25 days." in prompt
    assert "How many vacation days?" in prompt