import httpx
import pytest

from fraud_system import foundry


@pytest.fixture
def assessment():
    return {
        "risk": {"score": 42.5, "band": "medium", "factors": {
            "fraud_probability": {"points": 27.5},
            "anomaly_percentile": {"points": 15.0},
        }},
        "fraud": {"probability": .423, "threshold": .10, "flag": True},
        "recommendation": "REVIEW",
        "reasons": ["fraud_threshold"],
        "transaction_id": "private-transaction",
        "monitoring": {"DeviceInfo": "private-device"},
    }


@pytest.mark.parametrize(("endpoint", "expected"), [
    ("https://example.services.ai.azure.com", "https://example.services.ai.azure.com/openai/v1/chat/completions"),
    ("https://example.openai.azure.com/openai/v1/", "https://example.openai.azure.com/openai/v1/chat/completions"),
    ("https://example.services.ai.azure.com/models", "https://example.services.ai.azure.com/models/chat/completions?api-version=2024-05-01-preview"),
    ("https://example.services.ai.azure.com/openai/v1/responses", "https://example.services.ai.azure.com/openai/v1/responses"),
])
def test_foundry_endpoint(endpoint, expected):
    assert str(foundry.inference_url(endpoint)) == expected


def test_foundry_uses_only_approved_assessment_facts(monkeypatch, assessment):
    def reply(url, *, headers, json, timeout):
        assert url.path == "/openai/v1/chat/completions"
        assert headers == {"api-key": "test-key"}
        assert timeout > 0
        assert json["model"] == "sample-deployment"
        evidence = json["messages"][1]["content"]
        assert "42.30%" in evidence and "manual review" in evidence
        assert all(secret not in evidence for secret in ("private-transaction", "private-device", "test-key"))
        return httpx.Response(200, request=httpx.Request("POST", url), json={"choices": [{"message": {
            "content": '{"evidence_ids":["fraud_threshold","action"]}',
        }}]})

    monkeypatch.setattr(foundry.httpx, "post", reply)
    settings = foundry.FoundrySettings("https://example.openai.azure.com/openai/v1", "sample-deployment", "test-key")
    summary = foundry.foundry_summary(assessment, settings)
    assert summary["status"] == "READY"
    assert summary["source"] == "foundry"
    assert summary["evidence_ids"] == ["fraud_threshold", "action"]
    assert summary["text"].endswith("The policy recommends manual review.")


def test_responses_endpoint_extracts_text_without_saving_provider_state(monkeypatch, assessment):
    def reply(url, *, headers, json, timeout):
        assert url.path == "/openai/v1/responses"
        assert headers == {"api-key": "test-key"}
        assert json["model"] == "sample-deployment" and json["store"] is False
        assert "private-transaction" not in json["input"]
        return httpx.Response(200, request=httpx.Request("POST", url), json={"output": [
            {"type": "reasoning"},
            {"type": "message", "content": [
                {"type": "output_text", "text": '{"evidence_ids":["largest_risk_factor","action"]}'},
            ]},
        ]})

    monkeypatch.setattr(foundry.httpx, "post", reply)
    settings = foundry.FoundrySettings("https://example.openai.azure.com/openai/v1/responses", "sample-deployment", "test-key")
    summary = foundry.foundry_summary(assessment, settings)
    assert summary["status"] == "READY" and summary["source"] == "foundry"
    assert summary["text"].startswith("The calibrated fraud estimate contributed 27.5 risk points")


@pytest.mark.parametrize("provider_reply", [
    httpx.ReadTimeout("mock timeout"),
    {"choices": [{"message": {"content": '{"evidence_ids":["risk","invented","action"]}'}}]},
    {"choices": [{"message": {"content": '{"evidence_ids":["risk","risk","action"]}'}}]},
    {"choices": [{"message": {"content": '{"evidence_ids":["risk","action"]}'}}]},
])
def test_invalid_foundry_output_returns_local_evidence(monkeypatch, assessment, provider_reply):
    def reply(url, **_):
        if isinstance(provider_reply, Exception):
            raise provider_reply
        return httpx.Response(200, request=httpx.Request("POST", url), json=provider_reply)

    monkeypatch.setattr(foundry.httpx, "post", reply)
    settings = foundry.FoundrySettings("https://example.openai.azure.com/openai/v1", "sample-deployment", "test-key")
    assert foundry.foundry_summary(assessment, settings) == foundry.evidence_summary(assessment, "FALLBACK")


def test_worker_reads_updated_env_file(monkeypatch, tmp_path):
    monkeypatch.setattr(foundry, "ROOT", tmp_path)
    for name in ("FOUNDRY_ENDPOINT", "FOUNDRY_DEPLOYMENT", "FOUNDRY_API_KEY"):
        monkeypatch.delenv(name, raising=False)

    assert foundry.foundry_settings() is None
    (tmp_path / ".env").write_text(
        "FOUNDRY_ENDPOINT=https://example.openai.azure.com/openai/v1\n"
        "FOUNDRY_DEPLOYMENT=chat-deployment\nFOUNDRY_API_KEY=test-key\n",
        encoding="utf-8",
    )
    settings = foundry.foundry_settings()
    assert settings.deployment == "chat-deployment"
    assert settings.api_key == "test-key"
    monkeypatch.setenv("FOUNDRY_API_KEY", "process-key")
    assert foundry.foundry_settings().api_key == "process-key"
