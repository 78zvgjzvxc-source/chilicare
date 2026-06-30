"""Convert MySQL rows into the JSON shapes the front-end expects.

Maps the reserved-word-safe columns (`ckey`, `sort_order`) back to the friendly
names (`key`, `order`) and parses JSON-text columns.
"""
import json


def _loads(value, default):
    if value in (None, ""):
        return default
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return default


def category(row):
    return {
        "id": row["id"],
        "key": row["ckey"],
        "label": row["label"],
        "emoji": row["emoji"],
        "icon": row["icon"],
        "color": row["color"],
        "bg": row["bg"],
        "order": row["sort_order"],
        "gateway_text": row["gateway_text"] or "",
        "gateway_hint": row["gateway_hint"] or "",
    }


def fact(row):
    return {
        "id": row["id"],
        "code": row["code"],
        "description": row["description"],
        "category_key": row["category_key"],
        "question_text": row["question_text"] or "",
        "hint": row["hint"] or "",
        "order": row["sort_order"],
    }


def disease(row):
    return {
        "id": row["id"],
        "code": row["code"],
        "name": row["name"],
        "short_name": row["short_name"] or row["name"],
        "icon": row["icon"],
        "color": row["color"],
        "severity": row["severity"],
        "display_category": row["display_category"],
        "description": row["description"] or "",
    }


def diagnosis_rule(row):
    return {
        "id": row["id"],
        "code": row["code"],
        "label": row["label"] or "",
        "conclusion": row["conclusion"],
        "condition": _loads(row["condition_json"], {}),
    }


def treatment_rule(row):
    return {
        "id": row["id"],
        "code": row["code"],
        "disease_code": row["disease_code"],
        "treatments": _loads(row["treatments_json"], []),
    }


def risk_rule(row):
    return {
        "id": row["id"],
        "code": row["code"],
        "condition": _loads(row["condition_json"], {}),
        "disease_code": row["disease_code"],
        "label": row["label"] or "",
        "level": row["level"],
    }


def prevention_question(row):
    return {
        "id": row["id"],
        "code": row["code"],
        "step": row["step"],
        "title": row["title"],
        "subtitle": row["subtitle"] or "",
        "qtype": row["qtype"],
        "help": row["help"] or "",
        "options": _loads(row["options_json"], []),
        "order": row["sort_order"],
    }


def prevention_rule(row):
    return {
        "id": row["id"],
        "code": row["code"],
        "label": row["label"] or "",
        "kind": row["kind"],
        "produces": row["produces"],
        "risk_level": row["risk_level"] or "",
        "message": row["message"] or "",
        "condition": _loads(row["condition_json"], {}),
        "order": row["sort_order"],
    }


def diagnosis_history(row):
    """A saved diagnosis row -> the result dict the UI renders."""
    data = _loads(row["result_json"], {})
    created = row["created_at"]
    data.update(
        {
            "id": row["id"],
            "timestamp": (created.isoformat() + "Z") if created else "",
            "user_name": row["user_name"] or "",
            "plant_age": row["plant_age"] or None,
        }
    )
    return data
