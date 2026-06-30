"""
Seed the MySQL database with the ChiliCare knowledge base.

This migrates everything that used to live in the old ``js/knowledge-base.js``
into MySQL tables, so the rules can be edited from the admin panel instead of by
editing source code. Run ``python seed.py`` to re-seed manually, or let the app
seed automatically on first start.
"""
import json

from core import db

# ── Categories + gateway questions ─────────────────────────────────────────────
CATEGORIES = [
    ("fruit", "Fruits", "🌶", "fa-pepper-hot", "#D32F2F", "#FFEBEE", 0,
     "Do you notice any changes or problems on the fruits?",
     "Look at fruit colour, surface texture, and whether any spots, lesions, or discolouration are present"),
    ("leaf", "Leaves", "🍃", "fa-leaf", "#2E7D32", "#E8F5E9", 1,
     "Do you notice any changes or problems on the leaves?",
     "Look at leaf colour, shape, surface texture, and whether any leaves have fallen"),
    ("stem", "Stem", "🌱", "fa-seedling", "#5D4037", "#EFEBE9", 2,
     "Do you notice any changes or problems on the stem or overall plant structure?",
     "Check for sudden wilting, stem discolouration at soil level, and overall plant height"),
    ("env", "Roots & Soil", "🌿", "fa-cloud-sun", "#1565C0", "#E3F2FD", 3,
     "Are there any notable environmental conditions or pest-related issues?",
     "Consider recent weather, soil moisture, drainage, and presence of insects like thrips or mites"),
]

# code, category, description, question_text, hint
FACTS = [
    ("F1", "fruit", "Fruit has sunken circular lesions",
     "Does the fruit have sunken, circular dark lesions on its surface?",
     "Lesions are typically 2–5 mm, dark brown to black, and feel slightly sunken when touched"),
    ("F2", "fruit", "Fruit has water-soaked spots",
     "Do you see water-soaked or wet-looking spots on the fruit?",
     "Spots appear translucent or darker than the surrounding fruit, as if soaked in water"),
    ("F3", "fruit", "Fruit has dark concentric rings",
     "Are there dark rings arranged in concentric circles on the fruit?", ""),
    ("F4", "fruit", "Fruit has pinkish fungal spores",
     "Can you see pinkish or salmon-colored spores on the fruit?",
     "The spores look like a powdery or slimy pink mass, often in the center of a lesion"),
    ("F5", "fruit", "Fruit turns white",
     "Has the fruit turned white or become bleached in color?",
     "The bleaching is usually on the side of the fruit facing direct sunlight"),
    ("F6", "fruit", "Fruit becomes papery",
     "Has the fruit become dry, soft, and papery in texture?",
     "Affected areas collapse and become thin — the fruit can be easily crushed"),
    ("F7", "fruit", "Fruit is exposed to direct sunlight",
     "Is the fruit directly exposed to intense or prolonged sunlight?",
     "Fruits without leaf cover or on the sun-facing side of the plant are most at risk"),
    ("F8", "leaf", "Leaf has small circular spots",
     "Do the leaves have small circular spots scattered on them?",
     "Spots are typically 2–4 mm in diameter and scattered across the leaf surface"),
    ("F9", "leaf", "Leaf has light grey centers",
     "Do those spots have a light grey or whitish center?",
     "The center fades to grey/white while the border remains dark — this is characteristic"),
    ("F10", "leaf", "Leaf has reddish-brown edges",
     "Do the leaf spots have reddish-brown borders or edges?", ""),
    ("F11", "leaf", "Leaf is covered with white powder",
     "Are the leaves coated with a white powdery substance?",
     "The coating wipes off easily and looks like talcum powder or flour"),
    ("F12", "leaf", "Leaf has flour-like appearance",
     "Does the coating look like flour dusted over the leaves?", ""),
    ("F13", "leaf", "Leaf is deformed",
     "Are any leaves visibly deformed, twisted, or misshapen?",
     "New growth is often the most affected — look for curling edges or abnormal shapes"),
    ("F14", "leaf", "Leaf drops prematurely",
     "Are leaves falling off the plant earlier than expected?",
     "Leaves drop when touched or after mild wind — before they naturally yellow and fall"),
    ("F15", "leaf", "Leaves curl upward",
     "Are the leaves curling or rolling upward (edges turning up)?",
     "The leaf margin curls upward toward the leaf underside, making the leaf cup-shaped"),
    ("F16", "leaf", "Leaves curl downward",
     "Are the leaves curling or rolling downward (edges turning down)?",
     "The leaf margin rolls toward the lower surface — common with mite infestations"),
    ("F17", "leaf", "Leaves become thickened",
     "Have affected leaves become noticeably thicker or more leathery?",
     "Leaves feel stiffer and heavier than healthy leaves — difficult to bend"),
    ("F18", "leaf", "Plant is stunted",
     "Does the plant look shorter or more stunted than expected for its age?",
     "Compare to healthy plants of the same age — stunted plants are visibly smaller"),
    ("F19", "leaf", "Leaf shows mosaic pattern",
     "Do the leaves show a mosaic or mottled discoloration pattern?",
     "A random patchwork of different green shades — like a mosaic tile — across the leaf"),
    ("F20", "leaf", "Leaf has dark green patches",
     "Are there unusually dark green patches on the leaves?",
     "The dark patches appear alongside lighter areas — part of the mosaic effect"),
    ("F21", "leaf", "Leaf has light green patches",
     "Are there lighter green or yellowish patches on the leaves?", ""),
    ("F22", "stem", "Plant suddenly wilts",
     "Has the plant suddenly started to droop or wilt overall?",
     "The wilting is rapid and widespread — the whole plant collapses, not just one branch"),
    ("F23", "stem", "Leaves remain green",
     "Despite wilting, do the leaves still look green (not yellowing)?",
     "This is key — bacterial wilt causes collapse while leaves stay green, unlike other issues"),
    ("F24", "stem", "Plant dies within few days",
     "Is the plant declining very rapidly — potentially dying within days?",
     "The plant goes from healthy to dead in 3–5 days — no gradual decline"),
    ("F25", "stem", "Seedling stem rots at soil line",
     "Is the base of the seedling stem darkened or rotting at soil level?",
     "The stem turns brown or black right at the soil line, then becomes soft and waterlogged"),
    ("F26", "stem", "Seedling tips over",
     "Has the seedling fallen over or tipped to one side?",
     "The rotted stem can no longer support the plant — it collapses sideways"),
    ("F27", "stem", "Young seedling dies",
     "Has the young seedling died or collapsed completely?", ""),
    ("F28", "env", "Weather is humid",
     "Has the weather been humid or rainy in the past few days?", ""),
    ("F29", "env", "Weather is dry",
     "Has the weather been dry with low humidity recently?", ""),
    ("F30", "env", "Thrips are present",
     "Have you noticed tiny thrips insects on the plant?",
     "Thrips are tiny (1–2 mm), slender insects — look for silver streaks or tiny black dots on leaves"),
    ("F31", "env", "Mites are present",
     "Have you spotted spider mites or other mites on the plant?",
     "Look for fine webbing under leaves and tiny moving dots — shake leaf over white paper to check"),
    ("F32", "env", "Plant growth is reduced",
     "Is the plant growing noticeably slower or showing reduced growth?", ""),
    ("F33", "env", "Soil is wet",
     "Is the soil currently wet or staying moist for unusually long periods?", ""),
    ("F34", "env", "Soil is waterlogged",
     "Does water pool in the soil or drain very slowly?",
     "After watering, water should drain within 30–60 minutes. If it stays, drainage is poor"),
    ("F35", "env", "Leaves have dropped prematurely",
     "Have leaves been dropping off the plant prematurely?", ""),
    ("F36", "env", "Humidity is high",
     "Is the overall humidity in the growing area consistently high?",
     "High humidity means above ~80% RH — common in enclosed spaces or during rainy season"),
    ("F37", "env", "Air circulation is poor",
     "Is there poor air circulation around the plants?",
     "Crowded planting, walls, or enclosed structures reduce airflow — leaves may stay wet longer"),
    ("F38", "env", "Soil drainage is poor",
     "Does the soil drain poorly or become waterlogged easily?", ""),
    ("F39", "env", "Weather is hot",
     "Has the weather been particularly hot or the sun very intense?",
     "Temperatures above 35°C combined with direct sun increase sunscald risk significantly"),
    ("F40", "env", "Infected plants are not removed",
     "Are there infected or sick plants still growing near healthy ones?",
     "Diseased plants should be removed — leaving them increases spread risk for viral diseases"),
    # ── Stem / root symptoms for Phytophthora, Fusarium & Root Rot ──────────────
    ("F41", "stem", "Dark water-soaked lesion at stem base or crown",
     "Is there a dark, water-soaked lesion at the base of the stem or crown?",
     "Phytophthora crown rot girdles the stem near the soil line and the plant collapses"),
    ("F42", "stem", "White cottony mould on lower stem or collar",
     "Do you see white cottony mould on the lower stem or collar?", ""),
    ("F43", "stem", "Lower leaves yellow first, then the plant wilts",
     "Did the lower/older leaves turn yellow first, followed by general wilting?",
     "Typical of Fusarium wilt — yellowing climbs up from the bottom of the plant"),
    ("F44", "stem", "Brown streaks inside the stem when cut",
     "When you cut the stem lengthwise, are the inner tissues streaked brown?",
     "Vascular (water-vessel) browning is a hallmark of Fusarium wilt"),
    ("F45", "stem", "Wilting on only one side of the plant",
     "Is the wilting or yellowing limited to one side or half of the plant?", ""),
    ("F46", "stem", "Roots are brown/black and soft or rotten",
     "When you pull a plant up, are the roots brown/black, soft or rotten?",
     "Healthy chili roots are firm and whitish; rotten roots are dark and mushy"),
    ("F47", "stem", "Plant wilts although the soil is moist",
     "Does the plant wilt even though the soil is moist or wet?",
     "Rotten roots cannot take up water, so the plant wilts despite wet soil"),
    ("F48", "stem", "Stunted plant with few, sparse roots",
     "Is the plant stunted with a small, sparse root system?", ""),
    # ── Leaf symptoms for Bacterial Spot ────────────────────────────────────────
    ("F49", "leaf", "Small water-soaked leaf spots with a yellow halo",
     "Do the leaves have small water-soaked spots surrounded by a yellow halo?",
     "Bacterial spot lesions look greasy/water-soaked when they first appear"),
    ("F50", "leaf", "Leaf spots turn brown, scabby and angular",
     "Do the leaf spots become brown, scabby and angular (limited by the veins)?", ""),
    ("F51", "leaf", "Severe leaf drop / heavy defoliation",
     "Is the plant losing a lot of leaves (heavy defoliation)?", ""),
    # ── Fruit symptoms for Bacterial Spot & Phytophthora ────────────────────────
    ("F52", "fruit", "Raised scabby, rough spots on the fruit",
     "Are there raised, scabby, rough (corky) spots on the fruit?",
     "Bacterial spot makes wart-like scabs on the fruit surface"),
    ("F53", "fruit", "Soft dark fruit rot, spreading fast with white mould",
     "Does the fruit have a soft dark rot that spreads quickly, sometimes with white mould?",
     "Phytophthora fruit rot is rapid and often covered in white sporulation"),
    # ── Environmental drivers for the new diseases ──────────────────────────────
    ("F54", "env", "Field flooded or waterlogged after heavy rain",
     "Has the field been flooded or waterlogged after heavy rain?",
     "Standing water spreads Phytophthora swimming spores between plants"),
    ("F55", "env", "Soil is warm (warm-season planting)",
     "Is the soil warm, or are you planting in the warm season?",
     "Warm soil favours Fusarium wilt and root-rot fungi"),
    ("F56", "env", "Same plot had a wilt / soil-borne disease before",
     "Has this plot had a wilt or other soil-borne disease in a previous season?",
     "Fusarium and bacterial wilt can survive in the soil for several years"),
    ("F57", "env", "Splashing rain or overhead watering wets the foliage",
     "Does splashing rain or overhead watering frequently wet the foliage?",
     "Splashing water spreads bacterial spot from plant to plant"),
    ("F58", "env", "Transplants from an unknown / uncertified source",
     "Were the seedlings or transplants from an unknown or uncertified source?",
     "Infected transplants are a common way to introduce Fusarium and bacterial diseases"),
]

# code, name, short_name, icon, color, severity, display_category, description
DISEASES = [
    ("D1", "Anthracnose", "Anthracnose (Fruit Rot)", "fa-circle-dot", "#8B4513",
     "High", "Fruits",
     "A fungal disease (Colletotrichum) that causes sunken, dark, circular lesions "
     "on ripening fruit, often with pink spore masses. It thrives in warm, humid, "
     "rainy conditions and can destroy a large share of the harvest."),
    ("D2", "Sunscald", "Sunscald", "fa-sun", "#E65100", "Medium", "Fruits",
     "A physiological disorder, not an infection: fruit tissue exposed to intense "
     "direct sun bleaches white, then turns soft and papery. Adequate leaf cover "
     "and shade prevent it."),
    ("D3", "Cercospora Leaf Spot", "Cercospora Leaf Spot", "fa-leaf", "#5D4037",
     "Medium", "Leaves",
     "A fungal leaf spot (Cercospora) producing small circular spots with light grey "
     "centres and reddish-brown borders ('frog-eye'). Heavy infection causes early "
     "leaf drop and weakens the plant."),
    ("D4", "Powdery Mildew", "Powdery Mildew", "fa-snowflake", "#546E7A",
     "Medium", "Leaves",
     "A fungal disease leaving a white, flour-like powder on leaves. It favours dry "
     "weather with high humidity and poor airflow, and can deform leaves and cause "
     "premature defoliation."),
    ("D5", "Chili Leaf Curl (Murda Complex)", "Chili Leaf Curl Virus (ChiLCV)",
     "fa-arrows-rotate", "#6A1B9A", "High", "Leaves",
     "A viral disease spread by thrips and whiteflies, causing leaves to curl, "
     "thicken and the plant to become stunted. There is no cure — control the insect "
     "vectors and remove infected plants."),
    ("D6", "Mosaic Virus", "Mosaic Virus", "fa-virus", "#2E7D32", "High", "Leaves",
     "A viral disease giving leaves a mottled mosaic of light and dark green patches, "
     "reducing growth and yield. Spread by aphids and contaminated tools; infected "
     "plants must be removed."),
    ("D7", "Bacterial Wilt", "Bacterial Wilt", "fa-bacterium", "#B71C1C",
     "Critical", "Stem & Root",
     "A soil-borne bacterial disease (Ralstonia) that causes sudden, total wilting "
     "while leaves stay green, killing the plant within days. It survives in soil — "
     "destroy infected plants and rotate crops."),
    ("D8", "Damping Off", "Damping Off", "fa-seedling", "#4E342E", "High", "Stem & Root",
     "A fungal disease of seedlings: the stem rots at the soil line, the seedling "
     "topples and dies. Caused by overwatering and poor drainage; use clean seed and "
     "well-draining media."),
    ("D9", "Phytophthora Blight", "Phytophthora Blight", "fa-cloud-showers-heavy",
     "#00695C", "Critical", "Stem & Root",
     "An aggressive water-mould disease (Phytophthora capsici) causing crown and stem "
     "rot, sudden wilting and soft fruit rot covered in white mould. It explodes in "
     "waterlogged soil and warm, wet weather and can destroy a field within days."),
    ("D10", "Fusarium Wilt", "Fusarium Wilt", "fa-disease", "#AD1457", "High", "Stem & Root",
     "A soil-borne fungal disease (Fusarium oxysporum) that blocks the plant's water "
     "vessels. Lower leaves yellow, one side wilts, and a cut stem shows brown vascular "
     "streaks. The fungus persists in the soil for years, so rotation is essential."),
    ("D11", "Bacterial Spot", "Bacterial Spot", "fa-bacteria", "#33691E", "Medium", "Leaves",
     "A bacterial disease (Xanthomonas) producing water-soaked leaf spots with yellow "
     "halos that turn brown and scabby, heavy leaf drop, and rough scabby spots on the "
     "fruit. It spreads rapidly in warm, wet, splashing conditions."),
    ("D12", "Root Rot", "Root Rot", "fa-droplet", "#4527A0", "High", "Stem & Root",
     "Root rot (Pythium / Rhizoctonia) rots the root system so the plant wilts even in "
     "moist soil, grows poorly and has brown, soft roots. It is driven by overwatering, "
     "compacted soil and poor drainage."),
]

# code, label, conclusion, condition(dict)
DIAGNOSIS_RULES = [
    ("R1", "Rule 1", "D1", {"op": "OR", "facts": ["F1", "F2", "F3", "F4"]}),
    ("R2", "Rule 2", "D2", {"op": "AND", "parts": [
        {"op": "OR", "facts": ["F5", "F6"]}, {"op": "AND", "facts": ["F7"]}]}),
    ("R3", "Rule 3", "D3", {"op": "AND", "facts": ["F8", "F9", "F10"]}),
    ("R4", "Rule 4", "D4", {"op": "OR", "facts": ["F11", "F12", "F13", "F14"]}),
    ("R5", "Rule 5", "D5", {"op": "AND", "parts": [
        {"op": "OR", "facts": ["F15", "F16"]}, {"op": "AND", "facts": ["F17", "F18"]}]}),
    ("R6", "Rule 6", "D6", {"op": "OR", "parts": [
        {"op": "AND", "facts": ["F19"]}, {"op": "AND", "facts": ["F20", "F21"]}]}),
    ("R7", "Rule 7", "D7", {"op": "AND", "facts": ["F22", "F23", "F24"]}),
    ("R8", "Rule 8", "D8", {"op": "AND", "facts": ["F25", "F26", "F27"]}),
    ("R9", "Rule 9", "D1", {"op": "AND", "facts": ["F1", "F28"]}),
    ("R10", "Rule 10", "D2", {"op": "AND", "facts": ["F7", "F35"]}),
    ("R11", "Rule 11", "D3", {"op": "AND", "facts": ["F8", "F14"]}),
    ("R12", "Rule 12", "D4", {"op": "AND", "facts": ["F11", "F29"]}),
    ("R13", "Rule 13", "D5", {"op": "AND", "facts": ["F15", "F30"]}),
    ("R14", "Rule 14", "D5", {"op": "AND", "facts": ["F16", "F31"]}),
    ("R15", "Rule 15", "D6", {"op": "AND", "facts": ["F19", "F32"]}),
    ("R16", "Rule 16", "D7", {"op": "AND", "facts": ["F22", "F33"]}),
    ("R17", "Rule 17", "D8", {"op": "AND", "facts": ["F25", "F34"]}),
    # ── Phytophthora Blight (D9) ────────────────────────────────────────────────
    ("R38", "Rule 38", "D9", {"op": "OR", "facts": ["F53", "F42"]}),
    ("R39", "Rule 39", "D9", {"op": "AND", "facts": ["F41", "F54"]}),
    ("R40", "Rule 40", "D9", {"op": "AND", "facts": ["F22", "F54"]}),
    # ── Fusarium Wilt (D10) ─────────────────────────────────────────────────────
    ("R41", "Rule 41", "D10", {"op": "AND", "facts": ["F43", "F44"]}),
    ("R42", "Rule 42", "D10", {"op": "AND", "facts": ["F45", "F44"]}),
    ("R43", "Rule 43", "D10", {"op": "AND", "facts": ["F43", "F56"]}),
    # ── Bacterial Spot (D11) ────────────────────────────────────────────────────
    ("R44", "Rule 44", "D11", {"op": "AND", "facts": ["F49", "F50"]}),
    ("R45", "Rule 45", "D11", {"op": "AND", "facts": ["F52", "F57"]}),
    ("R46", "Rule 46", "D11", {"op": "AND", "facts": ["F49", "F51"]}),
    # ── Root Rot (D12) ──────────────────────────────────────────────────────────
    ("R47", "Rule 47", "D12", {"op": "AND", "facts": ["F46", "F47"]}),
    ("R48", "Rule 48", "D12", {"op": "AND", "facts": ["F47", "F48"]}),
    ("R49", "Rule 49", "D12", {"op": "AND", "facts": ["F46", "F33"]}),
]

# code, disease, treatments(list)
TREATMENT_RULES = [
    ("R18", "D1", ["Remove and destroy all infected fruits",
                   "Apply fungicide (Mancozeb or Chlorothalonil)"]),
    ("R19", "D2", ["Provide shade cloth for affected plants",
                   "Reduce direct sun exposure during peak hours"]),
    ("R20", "D3", ["Remove and destroy infected leaves",
                   "Apply fungicide (Mancozeb or Copper-based)"]),
    ("R21", "D4", ["Improve air circulation around plants",
                   "Apply appropriate fungicide (Sulfur-based or Potassium bicarbonate)"]),
    ("R22", "D5", ["Control thrips population with insecticide",
                   "Control mites with miticide or acaricide"]),
    ("R23", "D6", ["Remove and destroy infected plants immediately",
                   "Prevent spread — isolate healthy plants"]),
    ("R24", "D7", ["Destroy infected plants (do not compost)",
                   "Avoid working in or near contaminated soil"]),
    ("R25", "D8", ["Improve soil drainage immediately",
                   "Avoid overwatering seedlings"]),
    ("R26", "D1", ["Practice thorough field sanitation",
                   "Avoid overhead irrigation to keep fruit dry"]),
    ("R27", "D2", ["Maintain adequate leaf cover to shade fruits"]),
    ("R28", "D3", ["Avoid excessive leaf wetness — use drip irrigation"]),
    ("R29", "D4", ["Maintain proper plant spacing for airflow"]),
    ("R30", "D6", ["Control aphid vectors with appropriate insecticide",
                   "Disinfect all cutting tools with bleach solution"]),
    ("R31", "D7", ["Practice crop rotation (3–4 year cycle)"]),
    ("R32", "D8", ["Use only certified disease-free seeds"]),
    ("R50", "D9", ["Improve drainage immediately; never let water pool around plants",
                   "Apply a Phytophthora-specific fungicide (mefenoxam/metalaxyl or copper)"]),
    ("R51", "D9", ["Plant on raised beds and switch to drip irrigation",
                   "Remove and destroy infected plants; avoid replanting in wet low spots"]),
    ("R52", "D10", ["Remove and destroy infected plants — the fungus is soil-borne",
                    "Plant Fusarium-resistant varieties and use certified disease-free seed"]),
    ("R53", "D10", ["Rotate with non-solanaceous crops for 3–4 years",
                    "Keep soil pH balanced and avoid injuring the roots"]),
    ("R54", "D11", ["Apply a copper-based bactericide preventively",
                    "Do not handle, prune or harvest plants while they are wet"]),
    ("R55", "D11", ["Use certified, hot-water-treated seed",
                    "Switch to drip irrigation and remove infected plant debris"]),
    ("R56", "D12", ["Improve drainage and stop overwatering",
                    "Use sterile, well-draining media for raising seedlings"]),
    ("R57", "D12", ["Apply a biocontrol agent (Trichoderma) to the root zone",
                    "Remove severely affected plants and avoid compacted, waterlogged soil"]),
]

# code, condition(dict), disease, label, level
RISK_RULES = [
    ("R33", {"op": "AND", "facts": ["F39", "F7"]}, "D2", "Risk of Sunscald is HIGH", "HIGH"),
    ("R34", {"op": "AND", "facts": ["F36", "F28"]}, "D1", "Risk of Anthracnose is HIGH", "HIGH"),
    ("R35", {"op": "AND", "facts": ["F37"]}, "D4", "Risk of Powdery Mildew is HIGH", "HIGH"),
    ("R36", {"op": "AND", "facts": ["F38"]}, "D8", "Risk of Damping Off is HIGH", "HIGH"),
    ("R37", {"op": "AND", "facts": ["F40"]}, "D6", "Risk of Mosaic Virus spread is HIGH", "HIGH"),
    ("R58", {"op": "AND", "facts": ["F54", "F33"]}, "D9", "Risk of Phytophthora Blight is HIGH", "HIGH"),
    ("R59", {"op": "AND", "facts": ["F55", "F56"]}, "D10", "Risk of Fusarium Wilt is HIGH", "HIGH"),
    ("R60", {"op": "AND", "facts": ["F57", "F36"]}, "D11", "Risk of Bacterial Spot is HIGH", "HIGH"),
    ("R61", {"op": "AND", "facts": ["F38", "F33"]}, "D12", "Risk of Root Rot is HIGH", "HIGH"),
]


def seed():
    """Wipe the knowledge-base tables and reload the factory data."""
    # Clear KB tables (keep saved diagnoses/history).
    for table in (
        "diagnosis_rules", "treatment_rules", "risk_rules",
        "facts", "diseases", "categories",
    ):
        db.execute(f"DELETE FROM {table}")

    db.executemany(
        "INSERT INTO categories "
        "(ckey,label,emoji,icon,color,bg,sort_order,gateway_text,gateway_hint) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        CATEGORIES,
    )

    db.executemany(
        "INSERT INTO facts (code,category_key,description,question_text,hint,sort_order) "
        "VALUES (%s,%s,%s,%s,%s,%s)",
        [(c, cat, desc, q, hint, i) for i, (c, cat, desc, q, hint) in enumerate(FACTS)],
    )

    db.executemany(
        "INSERT INTO diseases "
        "(code,name,short_name,icon,color,severity,display_category,description) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
        DISEASES,
    )

    db.executemany(
        "INSERT INTO diagnosis_rules (code,label,conclusion,condition_json) "
        "VALUES (%s,%s,%s,%s)",
        [(c, lbl, concl, json.dumps(cond)) for (c, lbl, concl, cond) in DIAGNOSIS_RULES],
    )

    db.executemany(
        "INSERT INTO treatment_rules (code,disease_code,treatments_json) VALUES (%s,%s,%s)",
        [(c, dis, json.dumps(tr)) for (c, dis, tr) in TREATMENT_RULES],
    )

    db.executemany(
        "INSERT INTO risk_rules (code,condition_json,disease_code,label,level) "
        "VALUES (%s,%s,%s,%s,%s)",
        [(c, json.dumps(cond), dis, lbl, lvl) for (c, cond, dis, lbl, lvl) in RISK_RULES],
    )


def seed_if_empty():
    from knowledge import prevention_seed

    row = db.query_one("SELECT COUNT(*) AS n FROM diseases")
    if not row or row["n"] == 0:
        seed()
    # Seed prevention independently so existing DBs also get Mode A on upgrade.
    prevention_seed.seed_prevention_if_empty()


if __name__ == "__main__":
    from knowledge import prevention_seed

    db.bootstrap()
    seed()
    prevention_seed.seed_prevention()
    print("[OK] MySQL database seeded with the ChiliCare knowledge base (diagnosis + prevention).")
