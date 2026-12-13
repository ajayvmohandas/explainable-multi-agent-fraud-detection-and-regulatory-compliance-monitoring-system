from dataclasses import asdict, dataclass
from typing import Literal

from .data import AMOUNT, TIME

Mode = Literal["adaptive", "always-run"]
POLICY = {
    "version": "simulation-1", "reference": "Experimental policy, Project_Requirement.md §2",
    "risk_weights": {"fraud_probability": .65, "anomaly_percentile": .25, "business_signal": .10},
    "bands": {"medium": 30, "high": 65}, "disagreement": .25, "medium_review": True,
    "business_amount": 450, "velocity_window_seconds": 900, "velocity_limit": 4,
    "rules": [
        {"id": "INPUT_EVIDENCE", "category": "mandatory", "field": "core_evidence", "comparator": "==",
         "threshold": True, "unit": "boolean", "severity": "high", "action": "review",
         "description": "Required transaction and scoring evidence is present"},
        {"id": "HIGH_AMOUNT", "category": "mandatory", "field": AMOUNT, "comparator": ">=",
         "threshold": 1000, "unit": "dataset amount", "severity": "high", "action": "review",
         "description": "The amount reaches the experimental review limit"},
        {"id": "RAPID_REPEAT", "category": "enhanced", "field": "velocity", "comparator": ">=",
         "threshold": 4, "unit": "preceding events in 900 seconds", "severity": "medium", "action": "review",
         "description": "The card and address proxy has several preceding payments"},
        {"id": "UNUSUAL_PATTERN", "category": "enhanced", "field": "anomaly_percentile", "comparator": ">=",
         "threshold": .90, "unit": "reference percentile [0,1]", "severity": "medium", "action": "review",
         "description": "The pattern is unusual relative to the calibration cohort"},
        {"id": "SIMULATED_MATCH", "category": "enhanced", "field": "synthetic_watchlist_match", "comparator": "==",
         "threshold": True, "unit": "synthetic boolean", "severity": "critical", "action": "block",
         "description": "An explicitly synthetic fixture contains a positive match"},
    ],
}


def validate_policy(policy):
    if not isinstance(policy.get("version"), str) or not policy.get("reference"):
        raise ValueError("Missing policy metadata")
    weights = policy["risk_weights"]
    if set(weights) != {"fraud_probability", "anomaly_percentile", "business_signal"} or any(not 0 <= x <= 1 for x in weights.values()) or abs(sum(weights.values())-1) > 1e-8:
        raise ValueError("Invalid risk weights")
    if not 0 < policy["bands"]["medium"] < policy["bands"]["high"] < 100:
        raise ValueError("Invalid risk bands")
    rules = policy["rules"]
    if len({rule["id"] for rule in rules}) != len(rules):
        raise ValueError("Duplicate policy rule")
    for rule in rules:
        if rule["field"] not in {"core_evidence", AMOUNT, "velocity", "anomaly_percentile", "synthetic_watchlist_match"}:
            raise ValueError("Unsupported policy field")
        if rule["category"] not in {"mandatory", "enhanced"} or rule["comparator"] not in {"==", ">="} or rule["action"] not in {"review", "block"}:
            raise ValueError("Invalid policy rule")


@dataclass(frozen=True)
class FraudSignal:
    probability: float
    threshold: float
    disagreement: float
    components: dict

    @property
    def flag(self):
        return self.probability >= self.threshold


@dataclass(frozen=True)
class AnomalySignal:
    raw: float
    percentile: float
    threshold: float

    @property
    def flag(self):
        return self.percentile >= self.threshold


@dataclass(frozen=True)
class RiskAssessment:
    score: float | None
    band: str
    factors: dict


def assess_risk(transaction, fraud, anomaly, velocity, policy):
    amount_high = transaction[AMOUNT] >= policy["business_amount"]
    rapid = velocity is not None and velocity >= policy["velocity_limit"]
    business = .75 * amount_high + .25 * rapid
    values = {"fraud_probability": fraud.probability if fraud else None,
              "anomaly_percentile": anomaly.percentile if anomaly else None, "business_signal": business}
    factors = {name: {"value": value, "weight": policy["risk_weights"][name],
                      "points": None if value is None else 100 * value * policy["risk_weights"][name]}
               for name, value in values.items()}
    factors["business_signal"].update(
        amount={"value": transaction[AMOUNT], "comparator": ">=", "cutoff": policy["business_amount"], "weight": .75, "matched": amount_high},
        velocity={"value": velocity, "comparator": ">=", "cutoff": policy["velocity_limit"], "weight": .25,
                  "matched": rapid if velocity is not None else None, "unknown_behavior": "zero_optional_points"})
    if fraud is None or anomaly is None:
        return RiskAssessment(None, "incomplete", factors)
    score = sum(factor["points"] for factor in factors.values())
    band = "high" if score >= policy["bands"]["high"] else "medium" if score >= policy["bands"]["medium"] else "low"
    return RiskAssessment(score, band, factors)


def evaluate_rules(transaction, fraud, anomaly, risk, velocity, mode: Mode, policy):
    result = []
    override = []
    core = fraud is not None and anomaly is not None and risk.score is not None
    if not core:
        override.append("incomplete_scoring")
    if fraud is not None and fraud.flag:
        override.append("fraud_threshold")
    if fraud is not None and fraud.disagreement >= policy["disagreement"]:
        override.append("model_disagreement")
    if anomaly is not None and anomaly.flag:
        override.append("anomaly_threshold")
    proxy_available = "card1" in transaction and "addr1" in transaction
    if proxy_available and velocity is None:
        override.append("unknown_proxy_history")
    evidence = {"core_evidence": core, AMOUNT: transaction[AMOUNT], "velocity": velocity,
                "anomaly_percentile": anomaly.percentile if anomaly else None,
                "synthetic_watchlist_match": transaction.get("synthetic_watchlist_match")}
    def findings(rule, skipped):
        value = evidence[rule["field"]]
        applies = True
        if rule["field"] == "velocity":
            applies = proxy_available
        if rule["field"] == "synthetic_watchlist_match":
            applies = transaction.get("synthetic", False)
        if not applies:
            status, reason = "NOT_APPLICABLE", "rule_context_absent"
        elif value is None:
            status, reason = "UNKNOWN", "required_evidence_unavailable"
        elif skipped:
            status, reason = "SKIPPED_BY_POLICY", "eligible_low_risk"
        elif rule["id"] == "INPUT_EVIDENCE" and value is False:
            status, reason = "UNKNOWN", "incomplete_scoring"
        else:
            matched = value == rule["threshold"] if rule["comparator"] == "==" else value >= rule["threshold"]
            if rule["id"] == "INPUT_EVIDENCE":
                matched = not matched
            status = ("FAIL" if rule["action"] == "block" else "WARN") if matched else "PASS"
            reason = "triggered" if matched else "clear"
        return {**rule, "version": policy["version"], "reference": policy["reference"],
                "applicable": applies, "value": value, "status": status, "reason": reason}
    mandatory = [rule for rule in policy["rules"] if rule["category"] == "mandatory"]
    enhanced = [rule for rule in policy["rules"] if rule["category"] == "enhanced"]
    result.extend(findings(rule, False) for rule in mandatory)
    if any(rule["status"] in {"WARN", "FAIL", "UNKNOWN", "ERROR"} for rule in result):
        override.append("mandatory_finding")
    if transaction.get("synthetic"):
        override.append("synthetic_fixture")
    skip = mode == "adaptive" and risk.band == "low" and not override
    result.extend(findings(rule, skip) for rule in enhanced)
    reasons = override + [rule["id"] for rule in result if rule["status"] in {"WARN", "FAIL", "UNKNOWN", "ERROR"}]
    if risk.band == "high" or (risk.band == "medium" and policy["medium_review"]):
        reasons.append(f"{risk.band}_risk")
    if any(rule["status"] == "FAIL" and rule["action"] == "block" for rule in result):
        recommendation, matched = "RECOMMEND_BLOCK", "confirmed_experimental_block_rule"
    elif reasons:
        recommendation, matched = "REVIEW", "case_requires_review"
    else:
        recommendation, matched = "APPROVE_SIMULATED", "eligible_simulated_approval"
    return {"rules": result, "routing": "reduced" if skip else "full", "overrides": override,
            "recommendation": recommendation, "decision_rule": matched,
            "review_required": recommendation != "APPROVE_SIMULATED",
            "reasons": reasons or ["cleared_applicable_checks"]}


def signal_from_scores(model, values, probability, raw, percentile):
    return FraudSignal(float(probability), model.scoring["fraud_threshold"], float(max(values.values())-min(values.values())),
                       {name: {"probability": float(value), "weight": model.scoring["weights"][name],
                               "weighted_probability": float(value * model.scoring["weights"][name]),
                               "threshold": model.scoring["component_thresholds"][name],
                               "predicted_class": int(value >= model.scoring["component_thresholds"][name])}
                        for name, value in values.items()}), AnomalySignal(float(raw), float(percentile), model.scoring["anomaly_threshold"])


def serialise_fraud(fraud):
    return {**asdict(fraud), "flag": fraud.flag, "predicted_class": int(fraud.flag)} if fraud else None


def serialise_anomaly(anomaly):
    return {**asdict(anomaly), "flag": anomaly.flag, "direction": "larger negative raw magnitude is more unusual",
            "direction_normalised": -anomaly.raw} if anomaly else None


def proxy(transaction):
    if "card1" in transaction and "addr1" in transaction:
        return int(transaction["card1"]), int(transaction["addr1"])
    return None


def historical_velocity(transaction, history, policy):
    key = proxy(transaction)
    if key is None:
        return None
    earlier = history.setdefault(key, [])
    time = transaction[TIME]
    earlier[:] = [value for value in earlier if value >= time-policy["velocity_window_seconds"]]
    count = sum(value < time for value in earlier)
    earlier.append(time)
    return count
