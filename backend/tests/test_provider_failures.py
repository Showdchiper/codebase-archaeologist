import json

import httpx
import pytest

from app.llm import providers

EVIDENCE = {
    "modules": 1,
    "functions": 2,
    "classes": 0,
    "dependencies": 1,
    "top_modules": ["a.py"],
    "symbols": ["run"],
}


@pytest.mark.parametrize(
    "provider,response",
    [
        ("ollama", {"response": "Local summary"}),
        ("groq", {"choices": [{"message": {"content": "Cloud summary"}}]}),
        (
            "gemini",
            {"candidates": [{"content": {"parts": [{"text": "Cloud summary"}]}}]},
        ),
    ],
)
def test_provider_payload_and_response_contract(monkeypatch, provider, response):
    requests = []
    real_client = httpx.Client

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json=response)

    monkeypatch.setattr(
        providers.httpx,
        "Client",
        lambda **kwargs: real_client(transport=httpx.MockTransport(handler), **kwargs),
    )
    monkeypatch.setattr(providers.settings, "groq_api_key", "fixture-key")
    monkeypatch.setattr(providers.settings, "gemini_api_key", "fixture-key")
    result = providers.HTTPProvider(provider, "fixture-model").generate(
        "bounded evidence"
    )
    assert result.endswith("summary")
    payload = json.loads(requests[0].content)
    if provider == "ollama":
        assert payload["stream"] is False
        assert payload["options"]["num_predict"] == 400
    elif provider == "groq":
        assert requests[0].headers["Authorization"] == "Bearer fixture-key"
        assert payload["max_tokens"] == 400
    else:
        assert requests[0].headers["x-goog-api-key"] == "fixture-key"
        assert payload["generationConfig"]["maxOutputTokens"] == 600


@pytest.mark.parametrize("provider", ["groq", "gemini", "unknown"])
def test_missing_credentials_and_unknown_provider(monkeypatch, provider):
    monkeypatch.setattr(providers.settings, "groq_api_key", "")
    monkeypatch.setattr(providers.settings, "gemini_api_key", "")
    with pytest.raises(ValueError):
        providers.HTTPProvider(provider, "fixture").generate("evidence")


@pytest.mark.parametrize("status,attempts", [(401, 1), (429, 3), (500, 3)])
def test_http_failure_retry_budget(monkeypatch, status, attempts):
    calls, delays = [], []

    def fail(self, prompt):
        calls.append(prompt)
        response = httpx.Response(
            status,
            request=httpx.Request("POST", "https://example.com"),
            headers={"Retry-After": "invalid"},
        )
        raise httpx.HTTPStatusError(
            "fixture", request=response.request, response=response
        )

    monkeypatch.setattr(providers.HTTPProvider, "generate", fail)
    monkeypatch.setattr(providers.time, "sleep", delays.append)
    text, provider, _ = providers.summarize(EVIDENCE)
    assert provider == "rule-based"
    assert "a.py" in text
    assert len(calls) == attempts
    assert delays == ([1, 2] if attempts == 3 else [])


def test_timeout_falls_back_after_bounded_retries(monkeypatch):
    attempts = []

    def fail(self, prompt):
        attempts.append(prompt)
        raise httpx.ReadTimeout("fixture")

    monkeypatch.setattr(providers.HTTPProvider, "generate", fail)
    monkeypatch.setattr(providers.time, "sleep", lambda _: None)
    assert providers.summarize(EVIDENCE)[1] == "rule-based"
    assert len(attempts) == 3


@pytest.mark.parametrize(
    "failure",
    [
        ValueError("malformed JSON"),
        KeyError("missing field"),
        IndexError("empty response"),
        TypeError("bad shape"),
    ],
)
def test_malformed_provider_responses_fall_back(monkeypatch, failure):
    def fail(self, prompt):
        raise failure

    monkeypatch.setattr(providers.HTTPProvider, "generate", fail)
    assert providers.summarize(EVIDENCE)[1] == "rule-based"
