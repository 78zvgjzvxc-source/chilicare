"""
Prevention (Mode A) forward-chaining engine.

Given the facts the grower asserted (from their answers), it chains the
prevention rules to derive risk facts (RISK_*) and recommendation facts (REC_*),
then reports the overall risk level, the individual risks, the recommended
actions, the derived facts, and the rules that fired (for the live engine panel).

`compute()` is pure (testable without a DB); `run()` loads rules from MySQL.
"""
from datetime import datetime

from core import db, serializers

RISK_ORDER = {"LOW": 0, "MODERATE": 1, "HIGH": 2, "VERY HIGH": 3}
RISK_FROM_ORDER = {v: k for k, v in RISK_ORDER.items()}


def _eval(condition, mem):
    if not condition:
        return False
    op = condition.get("op")
    facts = condition.get("facts")
    parts = condition.get("parts")
    if op == "AND":
        if parts:
            return all(_eval(p, mem) for p in parts)
        if facts:
            return all(f in mem for f in facts)
    elif op == "OR":
        if parts:
            return any(_eval(p, mem) for p in parts)
        if facts:
            return any(f in mem for f in facts)
    return False


def _rule_text(rule):
    """Human-readable IF/THEN line for the 'rules fired' panel."""
    cond = rule.get("condition", {})

    def render(node):
        if not node:
            return "?"
        op = node.get("op")
        if node.get("parts"):
            joiner = " AND " if op == "AND" else " OR "
            return "(" + joiner.join(render(p) for p in node["parts"]) + ")"
        joiner = " AND " if op == "AND" else " OR "
        return joiner.join(node.get("facts", []))

    return f"IF {render(cond)} THEN {rule['produces']}"


def compute(selected_facts, rules):
    mem = set(f for f in selected_facts if f)
    fired = []
    produced = []

    # Forward-chain until no new fact is produced (recommendations chain off risks).
    changed = True
    while changed:
        changed = False
        for rule in rules:
            if rule["code"] in [f["code"] for f in fired]:
                continue
            if _eval(rule["condition"], mem):
                if rule["produces"] not in mem:
                    mem.add(rule["produces"])
                    produced.append(rule["produces"])
                    changed = True
                fired.append({
                    "code": rule["code"],
                    "text": _rule_text(rule),
                    "kind": rule["kind"],
                    "produces": rule["produces"],
                    "risk_level": rule["risk_level"],
                    "message": rule["message"],
                })

    # Overall risk = highest risk level among fired risk rules.
    risk_score = 0
    risks = []
    recommendations = []
    seen_rec = set()
    for f in fired:
        if f["kind"] == "risk":
            risk_score = max(risk_score, RISK_ORDER.get(f["risk_level"], 0))
            risks.append({"ruleId": f["code"], "label": f["message"],
                          "level": f["risk_level"], "produces": f["produces"]})
        elif f["kind"] == "recommendation":
            if f["message"] not in seen_rec:
                seen_rec.add(f["message"])
                recommendations.append({"ruleId": f["code"], "text": f["message"]})

    overall = RISK_FROM_ORDER[risk_score]
    if not risks:
        overall = "LOW"

    return {
        "mode": "prevention",
        "riskLevel": overall,
        "risks": risks,
        "recommendations": recommendations,
        "factsProduced": produced,
        "selectedFacts": [f for f in selected_facts if f],
        "firedRules": [{"code": f["code"], "text": f["text"]} for f in fired],
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }


def run(selected_facts):
    rules = [
        serializers.prevention_rule(r)
        for r in db.query("SELECT * FROM prevention_rules ORDER BY sort_order, id")
    ]
    return compute(selected_facts, rules)
