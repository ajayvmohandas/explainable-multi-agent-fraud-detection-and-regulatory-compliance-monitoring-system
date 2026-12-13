import json
import os
from urllib.parse import urlsplit

import httpx

from ..data import content_hash


PROMPT_VERSION = "evidence-selection-1"


def packet_for(case, run, timeline, reviews):
    assessment = run["assessment"]
    facts = {}
    for event in timeline:
        if event["stage"] in {"COMPLETED", "SKIPPED", "FAILED"}:
            facts[event["event_id"]] = {"agent": event["agent"], "reason": event["reason_code"], "value": event["output"]}
    return {"case_id": case["id"], "case_version": case["version"], "run_id": run["id"],
            "bundle": run["bundle"], "policy_version": assessment["policy_version"], "recommendation": assessment["recommendation"],
            "review_required": assessment["review_required"], "assessment": assessment,
            "human_reviews": reviews, "event_ids": list(facts), "facts": facts}


def template(packet):
    assessment = packet["assessment"]
    fraud, anomaly = assessment["fraud"], assessment["anomaly"]
    risk = assessment["risk"]
    sections = [
        {"title": "Decision", "text": f"{assessment['recommendation']} ({assessment['routing']} workflow). "
         + ", ".join(assessment["reasons"]) + ".", "evidence_ids": _agent_ids(packet, "coordinator")},
        {"title": "Model and risk evidence",
         "text": (f"Fraud probability {fraud['probability']:.6f} (threshold {fraud['threshold']:.6f}). " if fraud else "Fraud probability unavailable. ")
         + (f"Anomaly percentile {anomaly['percentile']:.6f}. " if anomaly else "Anomaly evidence unavailable. ")
         + (f"Business risk {risk['score']:.2f}/100, {risk['band']} band." if risk["score"] is not None else "Business risk incomplete."),
         "evidence_ids": _agent_ids(packet, "fraud_detection", "anomaly_detection", "risk_assessment")},
        {"title": "Experimental policy findings",
         "text": " ".join(f"{rule['id']}: {rule['status']} ({rule['reason']})." for rule in assessment["rules"]),
         "evidence_ids": _agent_ids(packet, "compliance")},
        {"title": "Human review",
         "text": " ".join(f"{item['actor']} recorded {item['action']}"
                          f"{' ' + item['disposition'] if item['disposition'] else ''}." for item in packet["human_reviews"])
                 or "No reviewer action was recorded in this report snapshot.",
         "evidence_ids": _agent_ids(packet, "human_review")},
    ]
    return {"mode": "template", "sections": sections, "packet_sha256": content_hash(packet)}


def _agent_ids(packet, *agents):
    return [key for key, fact in packet["facts"].items() if fact["agent"] in agents]


def validate_draft(candidate, evidence):
    if not isinstance(candidate, dict) or set(candidate) != {"sections"} or not isinstance(candidate["sections"], list):
        raise ValueError("Draft requires an ordered list of verified sections")
    canonical = {section["title"]: section for section in evidence["sections"]}
    validated = []
    for entry in candidate["sections"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("title"), str):
            raise ValueError("Invalid report section")
        section = canonical.pop(entry["title"], None)
        if section is None or entry != section:
            raise ValueError("Unsupported claim, evidence reference or section")
        validated.append(section)
    if canonical:
        raise ValueError("Report draft omitted required evidence")
    return validated


def generate(packet):
    evidence = template(packet)
    url = os.environ.get("FRAUD_LOCAL_GENERATOR_URL")
    model = os.environ.get("FRAUD_LOCAL_GENERATOR_MODEL")
    if not url or not model:
        return evidence, {"status": "FALLBACK", "reason": "GENERATOR_DISABLED"}
    parsed = urlsplit(url)
    if parsed.hostname not in {"localhost", "127.0.0.1", "::1"} or parsed.scheme not in {"http", "https"} or parsed.username:
        return evidence, {"status": "FALLBACK", "reason": "GENERATOR_URL_NOT_LOCAL"}
    try:
        prompt = ("Arrange these verified report sections for an investigator. Return a JSON object with a sections array. "
                  "Preserve each title, text and evidence_ids exactly and include every section once.\n"
                  + json.dumps(evidence["sections"]))
        with httpx.Client(timeout=25.0, trust_env=False) as client:
            response = client.post(url, json={"model": model, "prompt": prompt, "format": "json", "stream": False,
                                              "options": {"temperature": 0}})
            response.raise_for_status()
        candidate = json.loads(response.json()["response"])
        sections = validate_draft(candidate, evidence)
    except (httpx.HTTPError, ValueError, TypeError, KeyError):
        return evidence, {"status": "FALLBACK", "reason": "UNVERIFIED_OR_UNAVAILABLE_DRAFT",
                          "provider": "local", "model": model, "prompt_version": PROMPT_VERSION}
    return {**evidence, "mode": "generative", "sections": sections}, {
        "status": "VALIDATED", "provider": "local", "model": model, "prompt_version": PROMPT_VERSION}
