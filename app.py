"""
ChiliCare — single Flask server.

Serves the plain HTML/CSS/JS front-end *and* the JSON API, backed by MySQL.
Run it with:

    python app.py

then open http://127.0.0.1:5000 in a browser. No Node, no build step.
On first run it creates the database, tables and seeds the knowledge base
automatically (a running MySQL server is the only prerequisite).
"""
import json

import mysql.connector
from flask import Flask, jsonify, render_template, request

from core import db, engine, engine_prevent, serializers
from core.auth import make_token, require_admin
from core.config import Config

app = Flask(__name__, template_folder="templates", static_folder="static")
app.config.from_object(Config)

# ── Bootstrap the database (friendly message if MySQL is unreachable) ───────────
try:
    db.bootstrap()
    print(f"[OK] Connected to MySQL and ready (database: {Config.MYSQL_DB})")
except mysql.connector.Error as exc:
    print("\n" + "=" * 70)
    print("[!] Could not connect to MySQL.")
    print(f"    {exc}")
    print("    • Start MySQL (e.g. open XAMPP and click Start on MySQL)")
    print("    • Check the credentials in your .env file")
    print("    The web page will still load, but data calls will fail until")
    print("    MySQL is running. Restart this server once it is up.")
    print("=" * 70 + "\n")


# ════════════════════════════════════════════════════════════════════════════
#  Front-end
# ════════════════════════════════════════════════════════════════════════════
@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "service": "ChiliCare API"})


# ════════════════════════════════════════════════════════════════════════════
#  Knowledge base (public, read-only)
# ════════════════════════════════════════════════════════════════════════════
@app.get("/api/knowledge")
def knowledge():
    categories = [serializers.category(r) for r in
                  db.query("SELECT * FROM categories ORDER BY sort_order")]
    facts = [serializers.fact(r) for r in
             db.query("SELECT * FROM facts ORDER BY sort_order, id")]
    diseases = [serializers.disease(r) for r in
                db.query("SELECT * FROM diseases ORDER BY id")]
    # Rules are exposed so the front-end can show the live inference panel.
    diagnosis_rules = [serializers.diagnosis_rule(r) for r in
                       db.query("SELECT * FROM diagnosis_rules ORDER BY id")]
    treatment_rules = [serializers.treatment_rule(r) for r in
                       db.query("SELECT * FROM treatment_rules ORDER BY id")]
    risk_rules = [serializers.risk_rule(r) for r in
                  db.query("SELECT * FROM risk_rules ORDER BY id")]
    return jsonify({
        "categories": categories,
        "facts": facts,
        "diseases": diseases,
        "diagnosisRules": diagnosis_rules,
        "treatmentRules": treatment_rules,
        "riskRules": risk_rules,
    })


@app.get("/api/prevention/config")
def prevention_config():
    questions = [serializers.prevention_question(r) for r in
                 db.query("SELECT * FROM prevention_questions ORDER BY step, sort_order, id")]
    rules = [serializers.prevention_rule(r) for r in
             db.query("SELECT * FROM prevention_rules ORDER BY sort_order, id")]
    return jsonify({"questions": questions, "rules": rules})


@app.post("/api/prevention/assess")
def prevention_assess():
    payload = request.get_json(silent=True) or {}
    selected = payload.get("selectedFacts") or []
    if not isinstance(selected, list):
        return jsonify({"error": "selectedFacts must be a list"}), 400
    user_name = payload.get("userName") or ""

    result = engine_prevent.run(selected)

    new_id = db.execute(
        "INSERT INTO diagnoses "
        "(user_name, mode, severity_level, selected_facts_json, result_json) "
        "VALUES (%s,%s,%s,%s,%s)",
        (user_name, "prevention", result["riskLevel"],
         json.dumps(selected), json.dumps(result, ensure_ascii=False)),
    )
    result["id"] = new_id
    return jsonify(result)


@app.get("/api/diseases/<code>")
def disease_detail(code):
    row = db.query_one("SELECT * FROM diseases WHERE code = %s", (code,))
    if not row:
        return jsonify({"error": "Disease not found"}), 404
    data = serializers.disease(row)
    data["rules"] = [serializers.diagnosis_rule(r) for r in
                     db.query("SELECT * FROM diagnosis_rules WHERE conclusion = %s", (code,))]
    treatments = []
    for r in db.query("SELECT * FROM treatment_rules WHERE disease_code = %s", (code,)):
        for t in serializers.treatment_rule(r)["treatments"]:
            if t not in treatments:
                treatments.append(t)
    data["treatments"] = treatments
    data["risks"] = [serializers.risk_rule(r) for r in
                     db.query("SELECT * FROM risk_rules WHERE disease_code = %s", (code,))]
    return jsonify(data)


# ════════════════════════════════════════════════════════════════════════════
#  Diagnosis + history
# ════════════════════════════════════════════════════════════════════════════
@app.post("/api/diagnose")
def diagnose():
    payload = request.get_json(silent=True) or {}
    selected = payload.get("selectedFacts") or payload.get("facts") or []
    if not isinstance(selected, list):
        return jsonify({"error": "selectedFacts must be a list"}), 400

    plant_age = payload.get("plantAge") or ""
    user_name = payload.get("userName") or ""

    result = engine.run(selected)
    result["plantAge"] = plant_age or None
    result["mode"] = "diagnosis"

    new_id = db.execute(
        "INSERT INTO diagnoses "
        "(user_name,plant_age,mode,severity_level,selected_facts_json,result_json) "
        "VALUES (%s,%s,%s,%s,%s,%s)",
        (user_name, plant_age, "diagnosis", result["severity"]["level"],
         json.dumps(selected), json.dumps(result, ensure_ascii=False)),
    )
    result["id"] = new_id
    return jsonify(result)


@app.post("/api/assess/full")
def assess_full():
    """Combined assessment: run BOTH the diagnosis and the prevention engines and
    return a single result that shows both. Stored as one history row (mode='full')."""
    payload = request.get_json(silent=True) or {}
    diag_facts = payload.get("diagnosisFacts") or []
    prev_facts = payload.get("preventionFacts") or []
    if not isinstance(diag_facts, list) or not isinstance(prev_facts, list):
        return jsonify({"error": "diagnosisFacts and preventionFacts must be lists"}), 400
    plant_age = payload.get("plantAge") or ""
    user_name = payload.get("userName") or ""

    diagnosis = engine.run(diag_facts)
    diagnosis["plantAge"] = plant_age or None
    prevention = engine_prevent.run(prev_facts)

    result = {
        "mode": "full",
        "diagnosis": diagnosis,
        "prevention": prevention,
        "diagnosisFacts": diag_facts,
        "preventionFacts": prev_facts,
        "plantAge": plant_age or None,
        "timestamp": diagnosis["timestamp"],
    }
    # History badge uses the worse of the two (diagnosis severity / prevention risk).
    badge = diagnosis["severity"]["level"]
    if prevention["riskLevel"] in ("HIGH", "VERY HIGH"):
        badge = "HIGH"

    new_id = db.execute(
        "INSERT INTO diagnoses "
        "(user_name,plant_age,mode,severity_level,selected_facts_json,result_json) "
        "VALUES (%s,%s,%s,%s,%s,%s)",
        (user_name, plant_age, "full", badge,
         json.dumps({"diagnosisFacts": diag_facts, "preventionFacts": prev_facts}),
         json.dumps(result, ensure_ascii=False)),
    )
    result["id"] = new_id
    return jsonify(result)


@app.get("/api/history")
def history():
    rows = db.query(
        "SELECT * FROM diagnoses ORDER BY created_at DESC, id DESC LIMIT 100"
    )
    return jsonify([serializers.diagnosis_history(r) for r in rows])


@app.delete("/api/history/<int:item_id>")
def delete_history(item_id):
    db.execute("DELETE FROM diagnoses WHERE id = %s", (item_id,))
    return jsonify({"ok": True})


@app.delete("/api/history")
def clear_history():
    db.execute("DELETE FROM diagnoses")
    return jsonify({"ok": True})


@app.get("/api/stats")
def stats():
    total = db.query_one("SELECT COUNT(*) AS n FROM diagnoses")["n"]
    month = db.query_one(
        "SELECT COUNT(*) AS n FROM diagnoses "
        "WHERE MONTH(created_at)=MONTH(CURRENT_DATE()) "
        "AND YEAR(created_at)=YEAR(CURRENT_DATE())"
    )["n"]
    high = db.query_one(
        "SELECT COUNT(*) AS n FROM diagnoses WHERE severity_level='HIGH'"
    )["n"]
    return jsonify({"total": total, "thisMonth": month, "highRisk": high})


# ════════════════════════════════════════════════════════════════════════════
#  AI chat assistant (Claude) — optional
# ════════════════════════════════════════════════════════════════════════════
@app.post("/api/chat")
def chat():
    payload = request.get_json(silent=True) or {}
    messages = payload.get("messages", [])
    if not isinstance(messages, list) or not messages:
        return jsonify({"error": "messages must be a non-empty list"}), 400

    api_key = app.config.get("ANTHROPIC_API_KEY")
    if not api_key:
        return jsonify({
            "reply": (
                "The AI assistant is not configured yet. Add an ANTHROPIC_API_KEY "
                "to the .env file to enable it. Diagnosis, history and the disease "
                "library all work without it."
            ),
            "configured": False,
        })

    norm = []
    for m in messages:
        role = m.get("role")
        content = (m.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            norm.append({"role": role, "content": content})
    if not norm or norm[-1]["role"] != "user":
        return jsonify({"error": "Conversation must end with a user message"}), 400

    diseases = db.query("SELECT name, display_category, severity, description FROM diseases ORDER BY id")
    kb = "\n".join(
        f"- {d['name']} ({d['display_category']}, severity {d['severity']}): {d['description']}"
        for d in diseases
    )
    system = (
        "You are ChiliCare Assistant, a friendly expert on chili (capsicum) plant "
        "diseases and care, supporting a rule-based expert system. Answer concisely "
        "and practically; relate symptoms to the diseases below and suggest "
        "organic-first treatments. Redirect off-topic questions gently.\n\n"
        f"KNOWN DISEASES:\n{kb}"
    )

    try:
        import anthropic

        client = anthropic.Anthropic(api_key=api_key)
        response = client.messages.create(
            model=app.config["CHAT_MODEL"],
            max_tokens=1024,
            system=system,
            messages=norm,
        )
        reply = "".join(b.text for b in response.content if b.type == "text")
        return jsonify({"reply": reply, "configured": True})
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": f"AI assistant error: {exc}"}), 502


# ════════════════════════════════════════════════════════════════════════════
#  Admin: login + knowledge-base CRUD
# ════════════════════════════════════════════════════════════════════════════
@app.post("/api/auth/login")
def login():
    payload = request.get_json(silent=True) or {}
    if payload.get("password") and payload["password"] == app.config["ADMIN_PASSWORD"]:
        return jsonify({"token": make_token()})
    return jsonify({"error": "Incorrect password"}), 401


# Resource configuration: (api_field -> db_column), JSON fields, serializer, etc.
RESOURCES = {
    "facts": {
        "table": "facts",
        "order_by": "sort_order, id",
        "cols": [("code", "code"), ("description", "description"),
                 ("category_key", "category_key"), ("question_text", "question_text"),
                 ("hint", "hint"), ("order", "sort_order")],
        "json": [], "serializer": serializers.fact, "required": ["code", "description"],
    },
    "diseases": {
        "table": "diseases", "order_by": "id",
        "cols": [("code", "code"), ("name", "name"), ("short_name", "short_name"),
                 ("icon", "icon"), ("color", "color"), ("severity", "severity"),
                 ("display_category", "display_category"), ("description", "description")],
        "json": [], "serializer": serializers.disease, "required": ["code", "name"],
    },
    "categories": {
        "table": "categories", "order_by": "sort_order",
        "cols": [("key", "ckey"), ("label", "label"), ("emoji", "emoji"),
                 ("icon", "icon"), ("color", "color"), ("bg", "bg"),
                 ("order", "sort_order"), ("gateway_text", "gateway_text"),
                 ("gateway_hint", "gateway_hint")],
        "json": [], "serializer": serializers.category, "required": ["key", "label"],
    },
    "diagnosis-rules": {
        "table": "diagnosis_rules", "order_by": "id",
        "cols": [("code", "code"), ("label", "label"), ("conclusion", "conclusion"),
                 ("condition", "condition_json")],
        "json": ["condition"], "serializer": serializers.diagnosis_rule,
        "required": ["code", "conclusion"],
    },
    "treatment-rules": {
        "table": "treatment_rules", "order_by": "id",
        "cols": [("code", "code"), ("disease_code", "disease_code"),
                 ("treatments", "treatments_json")],
        "json": ["treatments"], "serializer": serializers.treatment_rule,
        "required": ["code", "disease_code"],
    },
    "risk-rules": {
        "table": "risk_rules", "order_by": "id",
        "cols": [("code", "code"), ("condition", "condition_json"),
                 ("disease_code", "disease_code"), ("label", "label"), ("level", "level")],
        "json": ["condition"], "serializer": serializers.risk_rule,
        "required": ["code", "disease_code"],
    },
    "prevention-questions": {
        "table": "prevention_questions", "order_by": "step, sort_order, id",
        "cols": [("code", "code"), ("step", "step"), ("title", "title"),
                 ("subtitle", "subtitle"), ("qtype", "qtype"), ("help", "help"),
                 ("options", "options_json"), ("order", "sort_order")],
        "json": ["options"], "serializer": serializers.prevention_question,
        "required": ["code", "title"],
    },
    "prevention-rules": {
        "table": "prevention_rules", "order_by": "sort_order, id",
        "cols": [("code", "code"), ("label", "label"), ("kind", "kind"),
                 ("produces", "produces"), ("risk_level", "risk_level"),
                 ("message", "message"), ("condition", "condition_json"),
                 ("order", "sort_order")],
        "json": ["condition"], "serializer": serializers.prevention_rule,
        "required": ["code", "produces"],
    },
}


def _to_db_value(cfg, api_field, value):
    return json.dumps(value if value is not None else ({} if api_field == "condition" else []),
                      ensure_ascii=False) if api_field in cfg["json"] else value


@app.get("/api/admin/<resource>")
@require_admin
def admin_list(resource):
    cfg = RESOURCES.get(resource)
    if not cfg:
        return jsonify({"error": "Unknown resource"}), 404
    rows = db.query(f"SELECT * FROM {cfg['table']} ORDER BY {cfg['order_by']}")
    return jsonify([cfg["serializer"](r) for r in rows])


@app.post("/api/admin/<resource>")
@require_admin
def admin_create(resource):
    cfg = RESOURCES.get(resource)
    if not cfg:
        return jsonify({"error": "Unknown resource"}), 404
    body = request.get_json(silent=True) or {}
    for req in cfg["required"]:
        if not body.get(req):
            return jsonify({"error": f"{req} is required"}), 400

    fields = [(api, col) for (api, col) in cfg["cols"] if api in body]
    cols = ", ".join(col for _, col in fields)
    placeholders = ", ".join(["%s"] * len(fields))
    values = [_to_db_value(cfg, api, body[api]) for api, _ in fields]
    try:
        new_id = db.execute(
            f"INSERT INTO {cfg['table']} ({cols}) VALUES ({placeholders})", values
        )
    except mysql.connector.IntegrityError:
        return jsonify({"error": "A record with that code/key already exists"}), 409
    row = db.query_one(f"SELECT * FROM {cfg['table']} WHERE id = %s", (new_id,))
    return jsonify(cfg["serializer"](row)), 201


@app.put("/api/admin/<resource>/<int:item_id>")
@require_admin
def admin_update(resource, item_id):
    cfg = RESOURCES.get(resource)
    if not cfg:
        return jsonify({"error": "Unknown resource"}), 404
    body = request.get_json(silent=True) or {}
    fields = [(api, col) for (api, col) in cfg["cols"] if api in body]
    if not fields:
        return jsonify({"error": "No fields to update"}), 400
    set_clause = ", ".join(f"{col} = %s" for _, col in fields)
    values = [_to_db_value(cfg, api, body[api]) for api, _ in fields]
    values.append(item_id)
    try:
        db.execute(f"UPDATE {cfg['table']} SET {set_clause} WHERE id = %s", values)
    except mysql.connector.IntegrityError:
        return jsonify({"error": "That code/key is already used"}), 409
    row = db.query_one(f"SELECT * FROM {cfg['table']} WHERE id = %s", (item_id,))
    return jsonify(cfg["serializer"](row))


@app.delete("/api/admin/<resource>/<int:item_id>")
@require_admin
def admin_delete(resource, item_id):
    cfg = RESOURCES.get(resource)
    if not cfg:
        return jsonify({"error": "Unknown resource"}), 404
    db.execute(f"DELETE FROM {cfg['table']} WHERE id = %s", (item_id,))
    return jsonify({"ok": True})


@app.post("/api/admin/reset")
@require_admin
def admin_reset():
    from knowledge.seed import seed

    seed()
    return jsonify({"ok": True, "message": "Knowledge base reset to defaults."})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
