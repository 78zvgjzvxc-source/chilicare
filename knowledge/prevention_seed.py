"""
Seed the Prevention (Mode A) knowledge base for ChiliCare.

Mode A is a *pre-planting / in-season risk assessment*: the grower answers
questions about their site, soil/water, crop practices and field history, and a
forward-chaining rule engine derives the disease risks and the cultural
preventive actions to take. The concepts are adapted to chili (capsicum) from
classic plant-disease IPM practice.

Inputs (questions) assert fact codes; rules chain over those facts to produce
risk facts (RISK_*) and then recommendation facts (REC_*).
"""
import json

from core import db

# ── Questions / inputs (grouped into wizard pages via `step`) ──────────────────
# Each option asserts a fact code (empty string = asserts nothing).
PREVENTION_QUESTIONS = [
    # Page 1 — Site & climate
    ("PQ1", 1, "Expected weather this growing season?",
     "Sets the broad climate context for fungal vs. heat risks.", "single", "",
     [{"value": "wet", "label": "Wet & rainy", "emoji": "🌧️", "fact": "PWET"},
      {"value": "hot", "label": "Hot & dry", "emoji": "☀️", "fact": "PHOT"},
      {"value": "mild", "label": "Mild / balanced", "emoji": "⛅", "fact": "PMILD"}]),
    ("PQ14", 1, "Which season are you planting in?",
     "Rainy seasons favour fungal/bacterial disease; dry seasons favour pests and sunscald.", "single", "",
     [{"value": "rainy", "label": "Rainy / monsoon season", "emoji": "🌧️", "fact": "PSEASON_RAINY"},
      {"value": "dry", "label": "Dry season", "emoji": "🌵", "fact": "PSEASON_DRY"},
      {"value": "inter", "label": "Inter-monsoon / transition", "emoji": "🌤️", "fact": "PSEASON_INTER"}]),
    ("PQ2", 1, "Typical humidity in your area?",
     "High humidity drives most chili fungal diseases.", "single", "",
     [{"value": "high", "label": "High (above ~80%)", "emoji": "💧", "fact": "PHUMID_HIGH"},
      {"value": "mod", "label": "Moderate", "emoji": "🌤️", "fact": "PHUMID_MOD"},
      {"value": "low", "label": "Low / dry", "emoji": "🏜️", "fact": "PHUMID_LOW"}]),
    ("PQ3", 1, "Is air circulation around the plants poor?",
     "Crowding, walls or heavy shade trap moisture on leaves.", "boolean", "",
     [{"value": "yes", "label": "Yes, poor airflow", "emoji": "🌫️", "fact": "PAIRFLOW_POOR"},
      {"value": "no", "label": "No, good airflow", "emoji": "🍃", "fact": ""}]),

    # Page 2 — Soil & water
    ("PQ4", 2, "How is the field drainage?",
     "Waterlogging drives root rot and bacterial wilt.", "single", "",
     [{"value": "poor", "label": "Poor / waterlogs easily", "emoji": "🪣", "fact": "PDRAIN_POOR"},
      {"value": "good", "label": "Good / drains well", "emoji": "✅", "fact": "PDRAIN_GOOD"}]),
    ("PQ15", 2, "What is your soil type?",
     "Soil texture affects drainage, drought stress and which diseases dominate.", "single", "",
     [{"value": "clay", "label": "Clay (heavy, holds water)", "emoji": "🟫", "fact": "PSOIL_CLAY"},
      {"value": "loam", "label": "Loam (ideal for chili)", "emoji": "🟤", "fact": "PSOIL_LOAM"},
      {"value": "sandy", "label": "Sandy (drains fast, dries out)", "emoji": "🏖️", "fact": "PSOIL_SANDY"},
      {"value": "peat", "label": "Peat / organic", "emoji": "🪵", "fact": "PSOIL_PEAT"}]),
    ("PQ16", 2, "What is your soil pH / acidity?",
     "Chili grows best at pH 5.5–6.8; acidic soils stress the crop and worsen disease.", "single", "",
     [{"value": "acidic", "label": "Acidic (below 5.5)", "emoji": "🧪", "fact": "PSOIL_ACIDIC"},
      {"value": "optimal", "label": "Optimal (5.5–6.8)", "emoji": "✅", "fact": "PSOIL_OPTIMAL"},
      {"value": "alkaline", "label": "Alkaline (above 7.0)", "emoji": "⚗️", "fact": "PSOIL_ALKALINE"}]),
    ("PQ5", 2, "Main irrigation method?",
     "Wetting the foliage/fruit spreads fungal spores.", "single", "",
     [{"value": "overhead", "label": "Overhead / sprinkler", "emoji": "🚿", "fact": "POVERHEAD"},
      {"value": "drip", "label": "Drip / furrow (keeps foliage dry)", "emoji": "💧", "fact": "PDRIP"}]),
    ("PQ6", 2, "Does the soil stay wet/moist for long periods?",
     "", "boolean", "",
     [{"value": "yes", "label": "Yes", "emoji": "🌊", "fact": "PSOIL_WET"},
      {"value": "no", "label": "No", "emoji": "🌱", "fact": ""}]),

    # Page 3 — Crop & practices
    ("PQ7", 3, "Planting density / spacing?",
     "Dense canopies stay humid and disease-prone.", "single", "",
     [{"value": "dense", "label": "Dense / close together", "emoji": "🌿", "fact": "PDENSE"},
      {"value": "spaced", "label": "Adequate spacing", "emoji": "↔️", "fact": "PSPACED"}]),
    ("PQ8", 3, "Nitrogen fertiliser plan?",
     "Excess nitrogen makes soft, disease-prone growth.", "single", "",
     [{"value": "high", "label": "High nitrogen", "emoji": "🧪", "fact": "PN_HIGH"},
      {"value": "balanced", "label": "Balanced NPK", "emoji": "⚖️", "fact": "PN_BAL"}]),
    ("PQ9", 3, "Using certified disease-free seed/seedlings?",
     "", "boolean", "",
     [{"value": "yes", "label": "Yes, certified", "emoji": "📜", "fact": "PSEED_CERT"},
      {"value": "no", "label": "No / saved / unknown", "emoji": "❓", "fact": "PSEED_UNCERT"}]),
    ("PQ10", 3, "Do you rotate crops (not chili/tomato/eggplant every season)?",
     "", "boolean", "",
     [{"value": "yes", "label": "Yes, I rotate", "emoji": "🔄", "fact": "PROTATE"},
      {"value": "no", "label": "No, same crop", "emoji": "♻️", "fact": "PMONOCROP"}]),

    # Page 4 — Field history & sanitation
    ("PQ11", 4, "Any previous chili disease on this plot?",
     "Carryover inoculum raises the risk of a repeat.", "boolean", "",
     [{"value": "yes", "label": "Yes", "emoji": "🦠", "fact": "PPREV_DISEASE"},
      {"value": "no", "label": "No", "emoji": "🆗", "fact": ""}]),
    ("PQ12", 4, "Is old/infected plant debris removed each season?",
     "Good sanitation breaks the disease cycle.", "boolean", "",
     [{"value": "yes", "label": "Yes, removed", "emoji": "🧹", "fact": "PSANIT_GOOD"},
      {"value": "no", "label": "No, left in field", "emoji": "🍂", "fact": "PSANIT_POOR"}]),
    ("PQ13", 4, "Are sap-sucking pests (aphids, thrips, whiteflies) common here?",
     "These insects spread chili viruses.", "boolean", "",
     [{"value": "yes", "label": "Yes, common", "emoji": "🐛", "fact": "PVECTORS"},
      {"value": "no", "label": "No / rare", "emoji": "🚫", "fact": ""}]),
]

# ── Rules: condition (nested AND/OR over fact codes) -> produces a fact ─────────
# kind: 'risk' (contributes risk_level) or 'recommendation' (cultural advice).
def _and(*f):
    return {"op": "AND", "facts": list(f)}


def _or(*f):
    return {"op": "OR", "facts": list(f)}


# (code, label, kind, produces, risk_level, message, condition)
PREVENTION_RULES = [
    # Risk rules
    ("PR1", "Powdery mildew pressure", "risk", "RISK_PM", "HIGH",
     "High powdery mildew risk — humid air with poor circulation favours fungal growth on leaves.",
     _and("PHUMID_HIGH", "PAIRFLOW_POOR")),
    ("PR2", "Anthracnose pressure (wet + overhead)", "risk", "RISK_ANTH", "HIGH",
     "High anthracnose (fruit rot) risk — wet conditions plus overhead irrigation keep fruit surfaces wet.",
     {"op": "AND", "parts": [_or("PWET", "PSOIL_WET"), _and("POVERHEAD")]}),
    ("PR3", "Anthracnose pressure (humidity + rain)", "risk", "RISK_ANTH", "HIGH",
     "High anthracnose risk — prolonged humidity and rain spread fungal spores onto fruit.",
     _and("PHUMID_HIGH", "PWET")),
    ("PR4", "Damping-off / root rot", "risk", "RISK_DAMP", "HIGH",
     "High damping-off / root-rot risk — poor drainage and waterlogged soil rot seedling stems and roots.",
     _and("PDRAIN_POOR", "PSOIL_WET")),
    ("PR5", "Bacterial wilt build-up", "risk", "RISK_BWILT", "VERY HIGH",
     "Very high bacterial wilt risk — poor drainage with disease history or monocropping lets soil bacteria build up.",
     {"op": "AND", "parts": [_and("PDRAIN_POOR"), _or("PPREV_DISEASE", "PMONOCROP")]}),
    ("PR6", "Viral disease (leaf curl / mosaic)", "risk", "RISK_VIRUS", "HIGH",
     "High viral risk (leaf curl / mosaic) — insect vectors plus leftover infected plants spread viruses.",
     {"op": "AND", "parts": [_and("PVECTORS"), _or("PPREV_DISEASE", "PSANIT_POOR")]}),
    ("PR7", "Humid canopy microclimate", "risk", "RISK_CANOPY", "MODERATE",
     "Moderate fungal risk — a dense canopy with high nitrogen creates a humid microclimate.",
     _and("PDENSE", "PN_HIGH")),
    ("PR8", "Sunscald exposure", "risk", "RISK_SUNSCALD", "MODERATE",
     "Moderate sunscald risk — hot, intense sun can bleach exposed fruit.",
     _and("PHOT")),
    # ── Soil-, season- & weather-driven risk rules ──────────────────────────────
    ("PR9", "Rainy-season blight pressure", "risk", "RISK_PHYTO", "VERY HIGH",
     "Very high Phytophthora-blight risk — a rainy season on poorly drained soil floods the root zone.",
     {"op": "AND", "parts": [_and("PSEASON_RAINY"), _or("PDRAIN_POOR", "PSOIL_CLAY")]}),
    ("PR10", "Waterlogged clay soil", "risk", "RISK_BWILT", "HIGH",
     "High soil-borne wilt / root-rot risk — heavy clay soil with poor drainage stays waterlogged.",
     _and("PSOIL_CLAY", "PDRAIN_POOR")),
    ("PR11", "Sandy soil drought stress", "risk", "RISK_DROUGHT", "MODERATE",
     "Moderate drought-stress risk — sandy soil in a hot/dry season dries out fast and weakens the crop.",
     {"op": "AND", "parts": [_and("PSOIL_SANDY"), _or("PHOT", "PSEASON_DRY")]}),
    ("PR12", "Acidic soil stress", "risk", "RISK_SOILACID", "MODERATE",
     "Moderate risk — acidic or peat soil (low pH) stresses chili roots and worsens disease susceptibility.",
     _or("PSOIL_ACIDIC", "PSOIL_PEAT")),
    ("PR13", "Rainy season fungal pressure", "risk", "RISK_ANTH", "HIGH",
     "High anthracnose / leaf-spot risk — the rainy season keeps foliage and fruit wet.",
     _and("PSEASON_RAINY", "PHUMID_HIGH")),
    ("PR14", "Dry-season pest pressure", "risk", "RISK_VIRUS", "HIGH",
     "High pest / virus risk — thrips and mites thrive in the dry season and spread chili viruses.",
     _and("PSEASON_DRY", "PVECTORS")),
    ("PR15", "Bacterial spot weather", "risk", "RISK_BSPOT", "HIGH",
     "High bacterial-spot risk — warm wet weather with overhead/splashing irrigation spreads the bacteria.",
     {"op": "AND", "parts": [_or("PWET", "PSEASON_RAINY"), _and("POVERHEAD")]}),
    ("PR16", "Fusarium warm-soil risk", "risk", "RISK_FUSARIUM", "HIGH",
     "High Fusarium-wilt risk — warm-season planting on a plot with a disease history carries the soil-borne fungus.",
     {"op": "AND", "parts": [_and("PMONOCROP"), _or("PPREV_DISEASE")]}),

    # Recommendation rules (chain off the risk facts or raw inputs)
    ("PC1", "Recommend drip irrigation", "recommendation", "REC_DRIP", "",
     "Switch to drip or furrow irrigation and avoid wetting the fruit; apply a preventive protectant fungicide during wet spells.",
     _or("RISK_ANTH")),
    ("PC2", "Recommend spacing & airflow", "recommendation", "REC_SPACING", "",
     "Widen plant spacing and prune for airflow; scout leaves weekly for early powdery mildew.",
     _or("RISK_PM", "RISK_CANOPY")),
    ("PC3", "Recommend drainage", "recommendation", "REC_DRAINAGE", "",
     "Raise beds and improve drainage; use sterile, well-draining media for seedlings and avoid overwatering.",
     _or("RISK_DAMP")),
    ("PC4", "Recommend rotation (wilt)", "recommendation", "REC_ROTATION", "",
     "Rotate away from chili/tomato/eggplant for 3–4 years, use raised beds, and remove and destroy wilted plants (do not compost).",
     _or("RISK_BWILT")),
    ("PC5", "Recommend vector control", "recommendation", "REC_VECTOR", "",
     "Control aphids, thrips and whiteflies, use reflective mulch, and rogue out infected plants promptly.",
     _or("RISK_VIRUS")),
    ("PC6", "Recommend certified seed", "recommendation", "REC_SEED", "",
     "Use certified disease-free seed or seedlings to avoid introducing pathogens.",
     _or("PSEED_UNCERT")),
    ("PC7", "Recommend crop rotation", "recommendation", "REC_ROTATE2", "",
     "Introduce crop rotation to break soil-borne disease cycles.",
     _or("PMONOCROP")),
    ("PC8", "Recommend sanitation", "recommendation", "REC_SANIT", "",
     "Improve field sanitation — clear crop debris and infected plants at the end of the season.",
     _or("PSANIT_POOR")),
    ("PC9", "Recommend balanced nutrition", "recommendation", "REC_NITRO", "",
     "Use balanced NPK instead of excess nitrogen; soft, lush growth is more disease-prone.",
     _or("PN_HIGH")),
    ("PC10", "Recommend shade for fruit", "recommendation", "REC_SHADE", "",
     "Keep adequate leaf cover or use shade netting during peak heat to protect fruit from sunscald.",
     _or("RISK_SUNSCALD")),
    # ── Soil-, season- & blight-specific recommendations ────────────────────────
    ("PC11", "Recommend raised beds (blight)", "recommendation", "REC_RAISEDBED", "",
     "Plant on high raised beds with plastic mulch and drip irrigation, and never let water pool — this is the key defence against Phytophthora blight in the rainy season.",
     _or("RISK_PHYTO")),
    ("PC12", "Recommend liming", "recommendation", "REC_LIME", "",
     "Apply agricultural lime or dolomite before planting to raise the pH to 5.5–6.8; chili grows poorly and gets more disease in acidic soil.",
     _or("RISK_SOILACID")),
    ("PC13", "Recommend mulch & steady watering", "recommendation", "REC_MULCH", "",
     "Mulch the beds and irrigate consistently (drip) to stop sandy soil drying out and stressing the plants in the dry season.",
     _or("RISK_DROUGHT")),
    ("PC14", "Recommend rainy-season protection", "recommendation", "REC_RAINPROT", "",
     "In the rainy/monsoon season use raised beds, plastic mulch and a rain shelter, and scout for fungal disease weekly.",
     _or("PSEASON_RAINY")),
    ("PC15", "Recommend dry-season pest watch", "recommendation", "REC_DRYWATCH", "",
     "In the dry season keep irrigation steady and monitor closely for thrips, mites and sunscald.",
     _or("PSEASON_DRY")),
    ("PC16", "Recommend copper for bacterial spot", "recommendation", "REC_COPPER", "",
     "Switch to drip irrigation, avoid working with wet plants, and apply a preventive copper spray to control bacterial spot.",
     _or("RISK_BSPOT")),
    ("PC17", "Recommend Fusarium management", "recommendation", "REC_FUSARIUM", "",
     "Use Fusarium-resistant varieties and certified seed, rotate with non-solanaceous crops, and solarise the soil before replanting.",
     _or("RISK_FUSARIUM")),
]


def seed_prevention():
    db.execute("DELETE FROM prevention_rules")
    db.execute("DELETE FROM prevention_questions")

    db.executemany(
        "INSERT INTO prevention_questions "
        "(code, step, title, subtitle, qtype, help, options_json, sort_order) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
        [(code, step, title, sub, qt, help, json.dumps(opts), i)
         for i, (code, step, title, sub, qt, help, opts) in enumerate(PREVENTION_QUESTIONS)],
    )

    db.executemany(
        "INSERT INTO prevention_rules "
        "(code, label, kind, produces, risk_level, message, condition_json, sort_order) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
        [(code, label, kind, produces, lvl, msg, json.dumps(cond), i)
         for i, (code, label, kind, produces, lvl, msg, cond) in enumerate(PREVENTION_RULES)],
    )


def seed_prevention_if_empty():
    row = db.query_one("SELECT COUNT(*) AS n FROM prevention_questions")
    if not row or row["n"] == 0:
        seed_prevention()
