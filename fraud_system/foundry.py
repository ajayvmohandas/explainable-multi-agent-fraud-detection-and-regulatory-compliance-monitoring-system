import json
import logging
import os
import re
from dataclasses import dataclass, field

import httpx
from dotenv import dotenv_values

from .config import ROOT


LOG = logging.getLogger("fraud.foundry")
REQUEST_TIMEOUT = 20.0
INSTRUCTIONS = (
    'Select the most informative facts for a short fraud assessment explanation. '
    'Choose facts that explain the policy action and avoid repeating the same point. '
    'Return only JSON of the form {"evidence_ids":["fraud_threshold","action"]}. '
    'Use two or three distinct supplied fact IDs in reading order, including "action" '
    'and a supporting reason beyond "risk" when available.'
)
RECOMMENDATIONS = {
    "APPROVE_SIMULATED": "The policy recommends continued monitoring for this simulated payment.",
    "REVIEW": "The policy recommends manual review.",
    "RECOMMEND_BLOCK": "The policy recommends blocking this simulated payment and reviewing the case.",
}
REVIEW_FINDINGS = {
    "SIMULATED_MATCH": "A simulated policy check matched the experimental block rule.",
    "incomplete_scoring": "Some scoring evidence was unavailable.",
    "HIGH_AMOUNT": "The payment amount met the high-value review rule.",
    "anomaly_threshold": "The pattern met the model's unusual-activity threshold.",
    "model_disagreement": "The classifiers materially disagreed about the fraud probability.",
    "unknown_proxy_history": "Earlier payments for the card and address proxy were unavailable for the repeat-payment check.",
    "synthetic_fixture": "The policy routes manually simulated payments for review.",
}
RISK_FACTORS = {
    "fraud_probability": "The calibrated fraud estimate",
    "anomaly_percentile": "The unusual-pattern percentile",
    "business_signal": "The business rules signal",
}


@dataclass(frozen=True)
class FoundrySettings:
    endpoint: str
    deployment: str
    api_key: str = field(repr=False)


def foundry_settings():
    try:
        file_settings = dotenv_values(ROOT / ".env", interpolate=False)
    except OSError:
        LOG.warning("event=foundry_settings_read_failed")
        file_settings = {}
    endpoint, deployment, api_key = [
        (os.environ.get(name, file_settings.get(name)) or "").strip()
        for name in ("FOUNDRY_ENDPOINT", "FOUNDRY_DEPLOYMENT", "FOUNDRY_API_KEY")
    ]
    if endpoint and deployment and api_key:
        return FoundrySettings(endpoint, deployment, api_key)
    return None


def inference_url(endpoint):
    url = httpx.URL(endpoint)
    if url.scheme != "https" or not url.host or url.userinfo or url.fragment:
        raise ValueError("An HTTPS Foundry endpoint is required")
    path = url.path.rstrip("/")
    if path in {"", "/openai"}:
        path = "/openai/v1"
    elif path.startswith("/api/projects/") and path.count("/") == 3:
        path += "/openai/v1"
    if path.endswith(("/openai/v1", "/models")):
        path += "/chat/completions"
    if not path.endswith(("/chat/completions", "/openai/v1/responses")):
        raise ValueError("A Foundry text inference endpoint is required")
    url = url.copy_with(path=path)
    if path == "/models/chat/completions" and "api-version" not in url.params:
        url = url.copy_merge_params({"api-version": "2024-05-01-preview"})
    return url


def explanation_facts(assessment):
    risk = assessment["risk"]
    score = risk["score"]
    facts = {
        "risk": f"The business risk score was {score:.1f}/100 ({risk['band']} risk)."
        if score is not None else "The business risk score was unavailable because scoring evidence was incomplete.",
        "action": RECOMMENDATIONS[assessment["recommendation"]],
    }
    fraud = assessment.get("fraud")
    if fraud:
        relation = "met or exceeded" if fraud["flag"] else "was below"
        facts["fraud_threshold"] = (
            f"The estimated fraud probability of {fraud['probability']:.2%} "
            f"{relation} the {fraud['threshold']:.2%} model threshold."
        )
    reasons = set(assessment["reasons"])
    for code, sentence in REVIEW_FINDINGS.items():
        if code in reasons:
            facts[code] = sentence
    contributions = [
        (name, value["points"]) for name, value in risk["factors"].items()
        if name in RISK_FACTORS and value["points"] is not None and value["points"] > 0
    ]
    if score is not None and contributions:
        name, points = max(contributions, key=lambda row: row[1])
        facts["largest_risk_factor"] = f"{RISK_FACTORS[name]} contributed {points:.1f} risk points, the largest input to the score."
    return facts


def _summary(facts, selected, status, source="evidence", deployment=None):
    return {
        "status": status,
        "source": source,
        "text": " ".join(facts[key] for key in selected),
        "evidence_ids": selected,
        "deployment": deployment,
    }


def evidence_summary(assessment, status="LOCAL"):
    facts = explanation_facts(assessment)
    reasons = assessment["reasons"]
    preferred = ("SIMULATED_MATCH", "incomplete_scoring", "HIGH_AMOUNT", "fraud_threshold",
                 "anomaly_threshold", "model_disagreement", "unknown_proxy_history", "synthetic_fixture")
    detail = next((key for key in preferred if key in reasons and key in facts), None)
    if detail is None:
        detail = next((key for key in ("fraud_threshold", "largest_risk_factor") if key in facts), None)
    selected = ["risk", detail, "action"] if detail else ["risk", "action"]
    return _summary(facts, selected, status)


def _selected_facts(content, facts):
    if not isinstance(content, str) or len(content) > 1000:
        raise ValueError("Invalid Foundry response length")
    content = content.strip()
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", content, re.IGNORECASE | re.DOTALL)
    selected = json.loads(fenced[1] if fenced else content)["evidence_ids"]
    if not isinstance(selected, list) or len(selected) not in (2, 3):
        raise ValueError("Foundry must select two or three facts")
    if any(not isinstance(key, str) or key not in facts for key in selected):
        raise ValueError("Foundry selected an unknown fact")
    if "action" not in selected or len(set(selected)) != len(selected):
        raise ValueError("Foundry must select distinct facts including the action")
    if facts.keys() - {"risk", "action"} and not set(selected) - {"risk", "action"}:
        raise ValueError("Foundry must select a supporting reason when available")
    return selected


def foundry_summary(assessment, settings):
    if settings is None:
        return evidence_summary(assessment, "FALLBACK")
    facts = explanation_facts(assessment)
    try:
        url = inference_url(settings.endpoint)
        responses_api = url.path.endswith("/responses")
        evidence = json.dumps(facts)
        parameters = {"model": settings.deployment}
        if responses_api:
            parameters.update(instructions=INSTRUCTIONS, input=evidence, store=False)
        else:
            parameters["messages"] = [
                {"role": "system", "content": INSTRUCTIONS},
                {"role": "user", "content": evidence},
            ]
        response = httpx.post(
            url,
            headers={"api-key": settings.api_key},
            json=parameters,
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        result = response.json()
        if responses_api:
            content = "".join(part["text"] for item in result["output"] if item["type"] == "message"
                              for part in item["content"] if part["type"] == "output_text")
        else:
            content = result["choices"][0]["message"]["content"]
        selected = _selected_facts(content, facts)
    except httpx.HTTPStatusError as error:
        LOG.warning("event=foundry_summary_fallback http_status=%s", error.response.status_code)
        return evidence_summary(assessment, "FALLBACK")
    except (httpx.HTTPError, httpx.InvalidURL, IndexError, KeyError, TypeError, ValueError) as error:
        LOG.warning("event=foundry_summary_fallback type=%s", type(error).__name__)
        return evidence_summary(assessment, "FALLBACK")
    return _summary(facts, selected, "READY", "foundry", settings.deployment)
