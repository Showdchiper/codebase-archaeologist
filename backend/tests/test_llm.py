import httpx
from app.llm.providers import HTTPProvider, summarize


def test_fallback(monkeypatch):
    def fail(self, prompt):
        raise ValueError("provider unavailable")

    monkeypatch.setattr(HTTPProvider, "generate", fail)
    text, provider, model = summarize(
        {
            "modules": 1,
            "functions": 2,
            "classes": 0,
            "dependencies": 1,
            "top_modules": ["a.py"],
        }
    )
    assert provider == "rule-based" and model == "structural-v1" and "a.py" in text


def test_retry_429(monkeypatch):
    calls = []

    def retry(self, prompt):
        calls.append(prompt)
        if len(calls) == 1:
            req = httpx.Request("POST", "https://example.com")
            raise httpx.HTTPStatusError(
                "429",
                request=req,
                response=httpx.Response(429, headers={"Retry-After": "0"}),
            )
        return "Summary"

    monkeypatch.setattr(HTTPProvider, "generate", retry)
    assert (
        summarize(
            {
                "modules": 0,
                "functions": 0,
                "classes": 0,
                "dependencies": 0,
                "top_modules": [],
            }
        )[0]
        == "Summary"
    )
    assert len(calls) == 2
