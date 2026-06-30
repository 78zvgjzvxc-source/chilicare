"""
Forward-chaining inference engine (reads its rules from MySQL).

The pure logic lives in ``compute()`` so it can be unit-tested without a database;
``run()`` fetches the rule base from MySQL and delegates to it.
"""
from datetime import datetime

from core import db, serializers


def _eval(condition, mem):
    """Recursively evaluate a nested AND/OR condition against the fact set."""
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


def compute(selected_facts, diagnosis_rules, treatment_rules, risk_rules,
            diseases_by_code, leaf_codes):
    """Pure inference logic. All inputs are plain Python structures."""
    mem = set(selected_facts)
    fired = []
    diagnosed = []

    # Phase 1 — forward-chain diagnosis rules until no new disease appears.
    changed = True
    while changed:
        changed = False
        for rule in diagnosis_rules:
            if rule["code"] in fired:
                continue
            if _eval(rule["condition"], mem):
                if rule["conclusion"] not in diagnosed:
                    diagnosed.append(rule["conclusion"])
                    changed = True
                fired.append(rule["code"])

    # Phase 2 — gather treatments for the diagnosed diseases.
    treatments_map = {}
    for rule in treatment_rules:
        if rule["disease_code"] in diagnosed:
            bucket = treatments_map.setdefault(rule["disease_code"], [])
            for t in rule["treatments"]:
                if t not in bucket:
                    bucket.append(t)
            fired.append(rule["code"])

    # Phase 3 — environmental risk assessment.
    risks = []
    for rule in risk_rules:
        if _eval(rule["condition"], mem):
            risks.append({
                "ruleId": rule["code"],
                "label": rule["label"],
                "disease": rule["disease_code"],
                "level": rule["level"],
            })
            fired.append(rule["code"])

    # Phase 4 — severity heuristic from leaf-symptom count.
    leaf_yes = sum(1 for f in selected_facts if f in leaf_codes)
    if leaf_yes > 7:
        severity = {"level": "HIGH", "label": "More than 50% of leaves infected", "color": "danger"}
    elif leaf_yes >= 3:
        severity = {"level": "MODERATE", "label": "20–50% of leaves infected", "color": "warning"}
    else:
        severity = {"level": "LOW", "label": "Less than 20% of leaves infected", "color": "success"}

    # Build disease detail list (preserve diagnosis order).
    disease_list = []
    for code in diagnosed:
        d = diseases_by_code.get(code)
        if not d:
            continue
        detail = dict(d)
        detail["treatments"] = treatments_map.get(code, [])
        disease_list.append(detail)

    # De-duplicate fired rules, preserve order.
    seen = set()
    fired_unique = [r for r in fired if not (r in seen or seen.add(r))]

    return {
        "diseases": disease_list,
        "risks": risks,
        "severity": severity,
        "firedRules": fired_unique,
        "selectedFacts": list(selected_facts),
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }


def run(selected_facts):
    """Load the rule base from MySQL and run the inference."""
    diagnosis_rules = [
        serializers.diagnosis_rule(r)
        for r in db.query("SELECT * FROM diagnosis_rules ORDER BY id")
    ]
    treatment_rules = [
        serializers.treatment_rule(r)
        for r in db.query("SELECT * FROM treatment_rules ORDER BY id")
    ]
    risk_rules = [
        serializers.risk_rule(r)
        for r in db.query("SELECT * FROM risk_rules ORDER BY id")
    ]
    diseases_by_code = {
        r["code"]: serializers.disease(r)
        for r in db.query("SELECT * FROM diseases ORDER BY id")
    }
    leaf_codes = {
        r["code"]
        for r in db.query("SELECT code FROM facts WHERE category_key = 'leaf'")
    }
    return compute(
        selected_facts, diagnosis_rules, treatment_rules,
        risk_rules, diseases_by_code, leaf_codes,
    )
