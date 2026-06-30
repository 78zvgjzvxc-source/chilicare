"""
Generate the ISP543 ChiliCare project report (.docx).

It imports the live knowledge base from the knowledge package so the fact and
rule listings in the report always match the actual system. Structure mirrors the
example Flexpert report. Run from the chilicare folder:

    python -m tools.generate_report
"""
import os
import sys

# Make the chilicare project root importable (so `knowledge` / `core` resolve)
# regardless of where this script is launched from.
CHILICARE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if CHILICARE_ROOT not in sys.path:
    sys.path.insert(0, CHILICARE_ROOT)

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

from knowledge import seed, prevention_seed as pv

# tools/ -> chilicare/ -> "project ISP543/" : write the .docx to the project root.
OUT = os.path.join(CHILICARE_ROOT, "..", "ISP543_ChiliCare_Report.docx")
SEMANTIC_PNG = os.path.join(CHILICARE_ROOT, "docs", "semantic-network.png")

# ── 50 references supplied for the project ─────────────────────────────────────
REFERENCES = [
    "Than, P. P., Jeewon, R., Hyde, K. D., Pongsupasamit, S., Mongkolporn, O., & Taylor, P. W. J. (2008). Characterization and pathogenicity of Colletotrichum species associated with anthracnose on chili (Capsicum spp.) in Thailand. Plant Pathology, 57(3), 562–572. https://pmc.ncbi.nlm.nih.gov/articles/PMC2565739/",
    "Saxena, A., Raghuwanshi, R., Gupta, V. K., & Singh, H. B. (2016). Chilli Anthracnose: The Epidemiology and Management. Frontiers in Microbiology. https://pmc.ncbi.nlm.nih.gov/articles/PMC5044472/",
    "Bayer Crop Science. Pepper Anthracnose Disease Management. https://www.vegetables.bayer.com/us/en-us/resources/growing-tips-and-innovation-articles/agronomic-spotlights/pepper-anthracnose.html",
    "CABI Crop Protection Compendium. Colletotrichum spp. Diseases. https://www.cabi.org",
    "World Vegetable Center (AVRDC). Pepper Disease Management Resources. https://avrdc.org",
    "Pepper Joe. Sunscald on Peppers: Causes, Prevention and Treatment. https://pepperjoe.com/blogs/grow-with-joe/sunscald-on-peppers",
    "University of California Agriculture and Natural Resources. Sunburn and Sunscald in Vegetable Crops. https://ucanr.edu",
    "Texas A&M AgriLife Extension. Sunscald and Heat Injury in Vegetables. https://agrilifeextension.tamu.edu",
    "Plantix. Chilli Cercospora Leaf Spot. https://plantix.net/en/library/plant-diseases/100085/chilli-cercospora-leaf-spot/",
    "University of Florida IFAS Extension. Cercospora Leaf Spot Diseases. https://edis.ifas.ufl.edu",
    "CABI Crop Protection Compendium. Cercospora capsici. https://www.cabi.org",
    "Royal Horticultural Society (RHS). Powdery Mildews. https://www.rhs.org.uk/disease/powdery-mildews",
    "University of California IPM. Powdery Mildew Management Guidelines. https://ipm.ucanr.edu",
    "Penn State Extension. Powdery Mildew on Vegetables. https://extension.psu.edu",
    "Naveed, M., et al. (2022). Chilli Leaf Curl Disease: Symptoms, Epidemiology and Management. https://pmc.ncbi.nlm.nih.gov/articles/PMC9277185/",
    "CABI Crop Protection Compendium. Chilli Leaf Curl Disease. https://www.cabi.org",
    "International Centre for Genetic Engineering and Biotechnology (ICGEB). Begomovirus and Chilli Leaf Curl Disease Studies. https://www.icgeb.org",
    "Planet Natural. Mosaic Virus Disease Guide. https://www.planetnatural.com/pest-problem-solver/plant-disease/mosaic-virus/",
    "University of Minnesota Extension. Plant Virus Diseases. https://extension.umn.edu",
    "USDA Plant Health Resources. Plant Virus Diseases. https://www.usda.gov",
    "American Phytopathological Society (APS). Plant Disease Lessons: Mosaic Viruses. https://www.apsnet.org",
    "Plantix. Bacterial Wilt. https://plantix.net/en/library/plant-diseases/300028/bacterial-wilt/",
    "CABI Crop Protection Compendium. Ralstonia solanacearum. https://www.cabi.org",
    "Ohio State University Extension. Bacterial Wilt Factsheet. https://extension.osu.edu",
    "Tamil Nadu Agricultural University. Chilli Diseases Management Guide. https://agritech.tnau.ac.in/crop_protection/chilli_diseases_1.html",
    "University of Minnesota Extension. Managing Damping-Off in Seedlings. https://extension.umn.edu",
    "Penn State Extension. Damping-Off Diseases of Seedlings. https://extension.psu.edu",
    "University of Massachusetts Amherst Extension. Damping-Off Diseases. https://ag.umass.edu",
    "Plantix. Phytophthora Blight. https://plantix.net/en/library/plant-diseases/100021/phytophthora-blight/",
    "Michigan State University Extension. Phytophthora Can Blight Your Peppers and Your Profits. https://www.canr.msu.edu/news/phytophthora_can_blight_your_peppers_and_your_profits",
    "North Carolina State Extension. Phytophthora Blight of Peppers. https://content.ces.ncsu.edu/phytophthora-blight-of-peppers",
    "University of Tennessee Extension. Phytophthora Blight Management. https://utia.tennessee.edu/publications/wp-content/uploads/sites/269/2023/10/W810.pdf",
    "Plantix. Fusarium Wilt. https://plantix.net/en/library/plant-diseases/500021/fusarium-wilt/",
    "CABI Crop Protection Compendium. Fusarium Wilt. https://www.cabi.org",
    "University of California ANR. Fusarium Wilt Information. https://ucanr.edu",
    "University of Florida IFAS Extension. Bacterial Spot of Pepper. https://edis.ifas.ufl.edu/publication/PP104",
    "Cornell University Plant Disease Diagnostic Clinic. Bacterial Spot of Pepper. https://plantclinic.cornell.edu",
    "University of Minnesota Extension. Root Rots of Garden Plants. https://extension.umn.edu/plant-diseases/root-rots-garden-plants",
    "Plant Health Australia. Root Disease Management Guidelines. https://www.planthealthaustralia.com.au",
    "Cornell University Plant Disease Diagnostic Clinic. Root Rot Diseases. https://plantclinic.cornell.edu",
    "Food and Agriculture Organization (FAO). Integrated Pest Management for Vegetable Crops. https://www.fao.org",
    "University of California Integrated Pest Management Program (UC IPM). https://ipm.ucanr.edu",
    "CABI Crop Protection Compendium. https://www.cabi.org",
    "Plantix Plant Disease Library. https://plantix.net",
    "Royal Horticultural Society (RHS). https://www.rhs.org.uk",
    "University of Minnesota Extension. https://extension.umn.edu",
    "Michigan State University Extension. https://www.canr.msu.edu",
    "North Carolina State Extension. https://content.ces.ncsu.edu",
    "University of Florida IFAS Extension. https://edis.ifas.ufl.edu",
    "Texas A&M AgriLife Extension. https://agrilifeextension.tamu.edu",
]

GREEN = RGBColor(0x2C, 0x5F, 0x3F)


# ── Rendering helpers ──────────────────────────────────────────────────────────
def cond_text(node):
    """Render a nested AND/OR condition dict as readable text."""
    if not node:
        return "?"
    op = node.get("op")
    join = " AND " if op == "AND" else " OR "
    if node.get("parts"):
        return "(" + join.join(cond_text(p) for p in node["parts"]) + ")"
    return join.join(node.get("facts", []))


def fact_desc_map():
    return {code: desc for (code, cat, desc, q, hint) in seed.FACTS}


def disease_name_map():
    return {code: name for (code, name, *_rest) in seed.DISEASES}


def h(doc, text, level=1):
    p = doc.add_heading(text, level=level)
    return p


def body(doc, text):
    return doc.add_paragraph(text)


def bullet(doc, text):
    return doc.add_paragraph(text, style="List Bullet")


def numbered(doc, text):
    return doc.add_paragraph(text, style="List Number")


def grid_table(doc, headers, rows):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    for i, head in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = ""
        run = cell.paragraphs[0].add_run(head)
        run.bold = True
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = str(val)
    return t


# ════════════════════════════════════════════════════════════════════════════
def build():
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    # ── Title page ──────────────────────────────────────────────────────────────
    def centre(text, size=12, bold=True, color=None, space=6):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(text)
        r.bold = bold
        r.font.size = Pt(size)
        if color:
            r.font.color.rgb = color
        p.paragraph_format.space_after = Pt(space)
        return p

    for _ in range(3):
        doc.add_paragraph()
    centre("UNIVERSITI TEKNOLOGI MARA", 14)
    centre("SEMESTER 4 SESSION 20254", 11)
    centre("ISP543 – KNOWLEDGE BASED SYSTEMS", 13, color=GREEN)
    centre("GROUP PROJECT REPORT", 13, color=GREEN)
    doc.add_paragraph()
    centre("🌶 CHILICARE", 26, color=GREEN)
    centre("CHILI PLANT DISEASE DIAGNOSIS & PREVENTION EXPERT SYSTEM", 13)
    doc.add_paragraph()
    centre("PREPARED FOR: [LECTURER NAME]", 11)
    centre("PREPARED BY:", 11)
    grid_table(doc, ["STUDENT NAME", "MATRIC NUMBER"],
               [["[Group Member 1]", "[Matric No.]"],
                ["[Group Member 2]", "[Matric No.]"],
                ["[Group Member 3]", "[Matric No.]"],
                ["[Group Member 4]", "[Matric No.]"],
                ["[Group Member 5]", "[Matric No.]"]])
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("(Replace the placeholders above with your group's details.)").italic = True
    doc.add_page_break()

    # ── 1.0 INTRODUCTION ──────────────────────────────────────────────────────────
    h(doc, "1.0  INTRODUCTION AND PROBLEM ASSESSMENT", 1)
    h(doc, "1.1  Introduction", 2)
    body(doc,
         "Chili (Capsicum spp.) is one of the most important vegetable and cash crops in "
         "Malaysia and the wider South-East Asian region. However, chili is highly vulnerable "
         "to a wide range of fungal, bacterial and viral diseases — from anthracnose fruit rot "
         "to bacterial wilt and Phytophthora blight — that can wipe out a large share of a "
         "farmer's harvest. Many smallholder and beginner growers cannot correctly identify "
         "these diseases early, and professional agronomists are not always available or "
         "affordable, so problems are often noticed only after the crop is badly damaged.")
    body(doc,
         "This project proposes a Knowledge-Based System (KBS), also known as an Expert System "
         "(ES), titled \"ChiliCare\". ChiliCare emulates the reasoning of a plant-pathology "
         "expert using a rule-based forward-chaining inference engine. Unlike a static reference "
         "app, ChiliCare works in three modes:")
    bullet(doc, "Diagnosis (Mode B): the grower answers questions about visible symptoms and the "
                "system identifies the most likely disease(s), explains why, and recommends treatment.")
    bullet(doc, "Prevention (Mode A): before or during planting, the grower answers questions about "
                "their site, soil type, soil pH, planting season, irrigation and field history, and "
                "the system assesses the disease risk and recommends preventive cultural actions.")
    bullet(doc, "Full Assessment (Mode C): a combined consultation that runs the diagnosis interview "
                "and the prevention wizard back-to-back and then presents both results together in one "
                "report - so the grower sees what is wrong now and how to prevent it recurring.")
    body(doc,
         "ChiliCare additionally integrates an AI assistant (Claude) that "
         "explains results in plain language.")

    h(doc, "1.2  Problem Statement", 2)
    body(doc, "Chili growers, particularly beginners and smallholders, face several core challenges:")
    numbered(doc, "Misidentification and late detection. Many chili diseases share similar early "
                  "symptoms (spots, wilting, leaf curl). Growers misdiagnose them and apply the "
                  "wrong treatment, wasting money and allowing the disease to spread.")
    numbered(doc, "Generic advice that ignores local context. Off-the-shelf advice rarely accounts "
                  "for the grower's actual soil type, soil pH and planting season — the "
                  "very factors that decide which diseases will strike.")
    numbered(doc, "Limited access to experts. Hiring an agronomist or sending samples to a lab is "
                  "slow and costly, so most growers have no expert guidance at the moment they need it.")

    h(doc, "1.3  Objectives", 2)
    numbered(doc, "To develop a rule-based expert system that diagnoses chili plant diseases from "
                  "user-reported symptoms and recommends suitable treatments.")
    numbered(doc, "To construct a knowledge base of facts and IF–THEN rules covering the major "
                  "chili diseases, their symptoms, treatments and environmental risk factors.")
    numbered(doc, "To design a forward-chaining inference engine that fires rules from the user's "
                  "answers and chains intermediate conclusions to a final diagnosis or risk level.")
    numbered(doc, "To provide a guided consultation interface with three modes - Diagnosis, "
                  "Prevention, and a combined Full Assessment - that also accounts for soil type, "
                  "soil pH and planting season.")
    numbered(doc, "To make the knowledge base editable at run time (admin panel) and to support "
                  "PDF export, diagnosis history and an AI assistant.")

    h(doc, "1.4  Scope", 2)
    body(doc, "Inclusion:")
    bullet(doc, f"Diagnose {len(seed.DISEASES)} chili diseases using {len(seed.FACTS)} symptom facts "
                "across four categories (fruits, leaves, stem/root and environment).")
    bullet(doc, "Prevention risk assessment driven by soil type, soil pH, planting season, "
                "irrigation, spacing, fertiliser, seed source, rotation, sanitation and pest pressure.")
    bullet(doc, "Forward-chaining inference with treatment recommendations, risk assessment and "
                "cultural prevention advice, with a live inference panel showing facts and fired rules.")
    bullet(doc, "A combined Full Assessment (Mode C) that runs both engines and merges the diagnosis "
                "and prevention outputs into one report.")
    bullet(doc, "AI assistant (Claude), PDF export, diagnosis history, "
                "a searchable disease library, and an admin knowledge-base editor.")
    body(doc, "Exclusion:")
    bullet(doc, "The system does not perform image-based or AI-vision diagnosis from photos.")
    bullet(doc, "The system does not replace laboratory testing for definitive pathogen identification.")
    bullet(doc, "The system gives general treatment guidance, not exact pesticide dosages or a "
                "prescription service.")

    h(doc, "1.5  Literature Review", 2)
    body(doc,
         "Anthracnose, caused by Colletotrichum species, is documented as the most economically "
         "damaging chili disease, thriving in warm, humid and rainy conditions (Than et al., 2008; "
         "Saxena et al., 2016). Bacterial wilt (Ralstonia solanacearum) and Fusarium wilt are "
         "soil-borne diseases that persist in the soil for years, making crop rotation and resistant "
         "varieties essential (CABI; UC ANR). Phytophthora blight (Phytophthora capsici) is an "
         "aggressive water-mould favoured by waterlogged soil and heavy rain, so raised beds and "
         "drainage are the primary defences (Michigan State University Extension; NC State Extension). "
         "Chilli leaf curl and mosaic are viral diseases spread by insect vectors such as whiteflies, "
         "thrips and aphids, and are managed by vector control and sanitation (Naveed et al., 2022; "
         "APS). These authoritative sources show that chili disease management is fundamentally "
         "rule-based — each disease maps to a set of symptoms and a set of environmental conditions — "
         "which makes the domain well suited to an expert system. ChiliCare translates this published "
         "knowledge into machine-executable IF–THEN rules, and extends it with a prevention module "
         "that reasons about soil and season, which most existing tools do not provide.")

    h(doc, "1.6  Project Significance", 2)
    bullet(doc, "Accessibility: free, expert-level chili guidance for growers who cannot reach an agronomist.")
    bullet(doc, "Prevention-first: a dedicated Mode A assesses risk from soil and season before disease strikes.")
    bullet(doc, "Local context: soil type, soil pH and planting season shape every recommendation.")
    bullet(doc, "Cost-effective and transparent: the inference panel shows exactly which rules fired and why.")
    doc.add_page_break()

    # ── 2.0 KNOWLEDGE ACQUISITION ─────────────────────────────────────────────────
    h(doc, "2.0  KNOWLEDGE ACQUISITION AND ANALYSIS", 1)
    h(doc, "2.1  Knowledge Acquisition", 2)
    body(doc,
         "Knowledge for ChiliCare was acquired from authoritative plant-pathology and agricultural "
         "extension sources, including peer-reviewed papers, the CABI Crop Protection Compendium, the "
         "Plantix plant-disease library, the World Vegetable Center (AVRDC), and university extension "
         "services (see Section 8 for the full 50-reference list). For each disease we recorded its "
         "diagnostic symptoms, the environmental conditions that favour it, and the recommended "
         "chemical, biological and cultural controls.")
    body(doc,
         f"This expert knowledge was then formalised into a structured knowledge base of "
         f"{len(seed.FACTS)} symptom facts, {len(seed.DISEASES)} diseases and a set of IF–THEN rules, "
         "stored in a MySQL database rather than hard-coded in the program. Facts are categorised by "
         "the part of the plant they relate to (fruit, leaf, stem/root, environment). The prevention "
         "module adds a further set of input facts about soil, season and farming practice. "
         "Storing the knowledge in the database means it can be reviewed, corrected and extended "
         "through the admin panel without changing any source code.")

    h(doc, "2.2  Knowledge Representation", 2)
    body(doc,
         "ChiliCare represents its knowledge as a semantic network and as production (IF–THEN) rules. "
         "In the semantic network, the main node types are Diseases, Symptoms (facts), Categories, "
         "Treatments, and — for the prevention module — Risk factors and Recommendations. The nodes "
         "are connected by relationships such as has-symptom, is-favoured-by, is-treated-by, "
         "belongs-to-category, leads-to-risk and is-prevented-by. For example, the node "
         "\"Anthracnose\" has-symptom \"sunken circular lesions\", is-favoured-by \"high humidity\", "
         "and is-treated-by \"remove infected fruit + apply fungicide\".")
    body(doc,
         "Figure 2.2.1 below shows the overall semantic network. The central Knowledge Base node links "
         "the four symptom categories (Fruit, Leaf, Stem & Root, and Environment/Soil); each category "
         "has-symptoms that indicate one or more of the 12 diseases; each disease is treated-by a set of "
         "treatment and cultural-control actions; and on the prevention side the planting season, soil "
         "type & pH, drainage and field history raise a "
         "Disease-Risk assessment that predicts the soil-borne diseases and is reduced-by the preventive "
         "recommendations.")
    if os.path.exists(SEMANTIC_PNG):
        img = doc.add_paragraph()
        img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        img.add_run().add_picture(SEMANTIC_PNG, width=Inches(6.3))
    else:
        p = doc.add_paragraph()
        p.add_run("[Semantic-network image not found. Run  python -m tools.make_semantic_network  "
                  "to generate docs/semantic-network.png, then re-run the report generator.]").italic = True
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run("Figure 2.2.1 — ChiliCare Overall Knowledge Representation Semantic Network")
    r.italic = True
    body(doc,
         "In summary, the network's node types are Categories, Symptoms (facts), Diseases, Treatments, "
         "Risk Factors and Recommendations, connected by the relationships has, group, indicate, "
         "treated-by, raise, predicts and reduced-by. This makes the knowledge explicit and easy to "
         "trace: any diagnosis or risk result can be explained by following the rules (edges) from the "
         "grower's facts to the conclusion.")

    h(doc, "2.3  Inference Engine", 2)
    body(doc,
         "ChiliCare uses the forward-chaining inference method — a data-driven approach in which the "
         "known facts (the grower's answers) are matched against the rule base to derive conclusions. "
         "The engine runs on the Python server and reads its rules from MySQL on every run, so any "
         "edit made in the admin panel takes effect immediately.")
    body(doc, "The Diagnosis engine (engine.py) works in four phases:")
    numbered(doc, "Diagnosis: repeatedly evaluate every diagnosis rule against the confirmed symptoms "
                  "until no new disease is added (forward chaining).")
    numbered(doc, "Treatment: collect the recommended treatment actions for each diagnosed disease.")
    numbered(doc, "Risk assessment: fire the environmental risk rules to flag diseases the conditions favour.")
    numbered(doc, "Severity: estimate severity from the number of leaf symptoms reported.")
    body(doc, "The Prevention engine (engine_prevent.py) is a generic forward-chaining engine. It first "
              "fires risk rules that assert RISK_* facts, and those RISK_* facts then trigger "
              "recommendation rules that assert REC_* facts (rule chaining). The overall risk level is the "
              "highest risk produced. Both engines expose a trace of the facts produced and the rules that "
              "fired, which the interface shows live as the user answers.")
    body(doc, "In Full Assessment (Mode C) the server endpoint /api/assess/full invokes both engines in "
              "turn - the diagnosis engine on the reported symptoms and the prevention engine on the "
              "soil/season/practice facts - and returns a single combined result object containing both "
              "the diagnosed diseases with their treatments and the prevention risk level with its "
              "recommended actions, saved as one record in the shared history.")
    doc.add_page_break()

    # ── 3.0 REQUIREMENTS ──────────────────────────────────────────────────────────
    h(doc, "3.0  REQUIREMENT GATHERING AND ANALYSIS", 1)
    h(doc, "3.1  Functional Requirements", 2)
    bullet(doc, "Diagnosis: collect symptom answers and run forward chaining to identify disease(s), "
                "treatments and risks.")
    bullet(doc, "Prevention: collect soil/season/practice answers and assess disease risk + "
                "preventive recommendations.")
    bullet(doc, "Full Assessment: run the diagnosis and prevention engines together and present a single "
                "combined report (diagnosed diseases + treatments, and risk level + preventive actions).")
    bullet(doc, "Results & PDF export: display the diagnosis/prevention plan and allow export to PDF.")
    bullet(doc, "History & dashboard: store every diagnosis and prevention run in MySQL and show statistics.")
    bullet(doc, "Disease library: provide a searchable reference of all diseases.")
    bullet(doc, "Admin knowledge-base editor: add, edit and delete facts, diseases and rules through forms.")
    bullet(doc, "AI assistant: answer follow-up chili-care questions in natural language.")

    h(doc, "3.2  Non-Functional Requirements", 2)
    bullet(doc, "Usability: a clean, guided, step-by-step interface usable by non-technical growers.")
    bullet(doc, "Reliability: the inference engine produces consistent, explainable outcomes from the same inputs.")
    bullet(doc, "Performance: a diagnosis or risk assessment is produced in well under 2 seconds.")
    bullet(doc, "Portability: a single Python server serves both the web pages and the API — no build step.")
    bullet(doc, "Maintainability: rules live in the database and are editable at run time, not hard-coded.")

    h(doc, "3.3  Technical Requirements", 2)
    grid_table(doc, ["Layer", "Technology"], [
        ["Frontend", "HTML5, CSS3, JavaScript (ES6+); Google Fonts (Bebas Neue, Montserrat); "
                     "Font Awesome 6; Animate.css; html2pdf.js"],
        ["Backend", "Python 3 + Flask (one server serves the web pages and the JSON API)"],
        ["Database", "MySQL (via mysql-connector-python)"],
        ["AI integration", "Anthropic Claude API (AI assistant)"],
        ["Architecture", "Three-tier rule-based expert system (UI / inference engine / knowledge base)"],
        ["Tools", "Visual Studio Code, Git, XAMPP (MySQL)"],
    ])
    doc.add_page_break()

    # ── 4.0 DESIGN & IMPLEMENTATION ───────────────────────────────────────────────
    h(doc, "4.0  DESIGN AND IMPLEMENTATION", 1)
    h(doc, "4.1  System Architecture", 2)
    body(doc,
         "ChiliCare is a three-tier rule-based expert system. The presentation tier is a plain "
         "HTML/CSS/JavaScript single-page interface; the logic tier is a Python Flask server that "
         "hosts the forward-chaining inference engines and the REST API; and the data tier is a MySQL "
         "knowledge base. A single Flask process serves both the interface and the API on the same "
         "address, so the whole system runs with one command and no build step.")
    grid_table(doc, ["System Component", "Technology"], [
        ["User Interface (UI)", "HTML5 / CSS3 / JavaScript"],
        ["Inference Engine", "Python (Flask)"],
        ["Knowledge Base", "MySQL (facts, diseases, rules, prevention questions & rules)"],
        ["Integration", "Anthropic Claude AI assistant"],
    ])

    h(doc, "4.2  User Interface (UI) Design", 2)
    body(doc, "The interface follows a warm green chili theme and consists of the following screens:")
    bullet(doc, "Dashboard / mode-select: a single screen with three cards - Diagnose (Mode B), "
                "Prevention (Mode A) and Full Assessment (Mode C) - plus statistics, a disease overview, "
                "and a link to the semantic-network page.")
    bullet(doc, "Diagnosis interview: organised by section (Fruit, Leaf, Stem & Root, Environment); each "
                "section shows its symptoms grouped into related sub-groups with Yes/No radio buttons "
                "(answered together, not one-by-one), a per-section Demo button, and a live "
                "inference-engine panel (facts entered / facts produced / rules fired / risk) that can be "
                "toggled with the 'Facts & Rules' button.")
    bullet(doc, "Prevention wizard: a multi-step form for site, climate, soil type & pH, season, water, "
                "practices and history, with the same live inference panel and a per-step Demo button.")
    bullet(doc, "Full Assessment flow: the diagnosis interview (Step 1 of 2) runs straight into the "
                "prevention wizard (Step 2 of 2), then a single combined results screen shows both a "
                "Diagnosis section and a Prevention section.")
    bullet(doc, "Results: diagnosed diseases/risks, treatments or preventive actions, the inference trace, "
                "and a PDF export button.")
    bullet(doc, "Disease library, Profile and an Admin knowledge-base editor; plus a floating AI assistant.")
    p = doc.add_paragraph()
    p.add_run("[Insert UI screenshots here - dashboard mode-select (three cards), diagnosis interview "
              "with the engine panel, prevention wizard, a results page, and the combined Full "
              "Assessment report.]").italic = True

    h(doc, "4.3  Database Design", 2)
    h(doc, "4.3.1  List of Facts", 3)

    # Categories
    body(doc, "Symptom categories:")
    grid_table(doc, ["Key", "Label"], [[c[0], c[1]] for c in seed.CATEGORIES])

    # Symptom facts grouped by category
    cat_labels = {c[0]: c[1] for c in seed.CATEGORIES}
    for ckey, clabel in [(c[0], c[1]) for c in seed.CATEGORIES]:
        facts = [(code, desc) for (code, cat, desc, q, hint) in seed.FACTS if cat == ckey]
        if not facts:
            continue
        body(doc, f"Facts — {clabel}:")
        grid_table(doc, ["Code", "Fact (symptom)"], facts)

    # Diseases
    body(doc, f"Diseases ({len(seed.DISEASES)}):")
    grid_table(doc, ["Code", "Disease", "Severity", "Category"],
               [[d[0], d[1], d[5], d[6]] for d in seed.DISEASES])

    # Prevention input facts (by question)
    body(doc, "Prevention input facts (Mode A), grouped by question:")
    for (code, step, title, sub, qt, help_, opts) in pv.PREVENTION_QUESTIONS:
        rows = [[o["fact"] or "(none)", o["label"]] for o in opts]
        body(doc, f"{code}. {title}")
        grid_table(doc, ["Asserts fact", "Answer option"], rows)

    h(doc, "4.3.2  Knowledge Base (Rules)", 3)
    dname = disease_name_map()

    body(doc, f"A. Diagnosis rules ({len(seed.DIAGNOSIS_RULES)}) — IF symptoms THEN disease:")
    grid_table(doc, ["Rule", "Condition", "Diagnosis"],
               [[c, "IF " + cond_text(cond), f"{dname.get(concl, concl)} ({concl})"]
                for (c, lbl, concl, cond) in seed.DIAGNOSIS_RULES])

    body(doc, f"B. Treatment rules ({len(seed.TREATMENT_RULES)}) — recommended actions per disease:")
    grid_table(doc, ["Rule", "Disease", "Recommended treatment(s)"],
               [[c, f"{dname.get(dis, dis)} ({dis})", "; ".join(tr)]
                for (c, dis, tr) in seed.TREATMENT_RULES])

    body(doc, f"C. Risk rules ({len(seed.RISK_RULES)}) — environmental risk assessment:")
    grid_table(doc, ["Rule", "Condition", "Risk", "Level"],
               [[c, "IF " + cond_text(cond), lbl, lvl]
                for (c, cond, dis, lbl, lvl) in seed.RISK_RULES])

    risk_rules = [r for r in pv.PREVENTION_RULES if r[2] == "risk"]
    rec_rules = [r for r in pv.PREVENTION_RULES if r[2] == "recommendation"]
    body(doc, f"D. Prevention risk rules ({len(risk_rules)}) — Mode A, IF conditions THEN risk fact:")
    grid_table(doc, ["Rule", "Condition", "Produces", "Level"],
               [[c, "IF " + cond_text(cond), prod, lvl]
                for (c, lbl, kind, prod, lvl, msg, cond) in risk_rules])

    body(doc, f"E. Prevention recommendation rules ({len(rec_rules)}) — IF risk/input THEN advice:")
    grid_table(doc, ["Rule", "Condition", "Recommendation"],
               [[c, "IF " + cond_text(cond), msg]
                for (c, lbl, kind, prod, lvl, msg, cond) in rec_rules])

    # Totals box
    n_rules = (len(seed.DIAGNOSIS_RULES) + len(seed.TREATMENT_RULES) + len(seed.RISK_RULES)
               + len(pv.PREVENTION_RULES))
    prev_input_facts = {o["fact"] for q in pv.PREVENTION_QUESTIONS for o in q[6] if o["fact"]}
    n_facts = len(seed.FACTS) + len(prev_input_facts) + len(seed.DISEASES)
    body(doc, "")
    grid_table(doc, ["Knowledge base size", "Count"], [
        ["Symptom facts (F1–F58)", len(seed.FACTS)],
        ["Diseases (D1–D12)", len(seed.DISEASES)],
        ["Prevention input facts", len(prev_input_facts)],
        ["Diagnosis rules", len(seed.DIAGNOSIS_RULES)],
        ["Treatment rules", len(seed.TREATMENT_RULES)],
        ["Risk rules", len(seed.RISK_RULES)],
        ["Prevention rules (risk + recommendation)", len(pv.PREVENTION_RULES)],
        ["TOTAL facts", n_facts],
        ["TOTAL rules", n_rules],
        ["GRAND TOTAL (facts + rules)", n_facts + n_rules],
    ])
    doc.add_page_break()

    # ── 5.0 DEVELOPMENT ───────────────────────────────────────────────────────────
    h(doc, "5.0  DEVELOPMENT", 1)
    h(doc, "5.1  Set Up Environment", 2)
    body(doc,
         "Development used Visual Studio Code with Git for version control. The frontend is plain "
         "HTML5, CSS3 and JavaScript (no build tools). The backend is Python with the Flask framework, "
         "and the knowledge base is a MySQL database (run locally via XAMPP). A Python virtual "
         "environment holds the dependencies (Flask, flask-cors, mysql-connector-python, "
         "anthropic, python-dotenv). The app is started with a single command, python app.py, which "
         "auto-creates and seeds the database on first run.")

    h(doc, "5.2  Front-end Development", 2)
    body(doc, "The frontend is a single page (templates/index.html) with views toggled by app.js, styled "
              "by static/css/style.css (theme) and app.css (mode cards, engine panel, wizard). Data is "
              "loaded from the API; the live inference panel is driven by a lightweight client mirror "
              "(engine.js). Representative structure:")
    doc.add_paragraph(
        "static/js/api.js          — REST client (fetch wrapper)\n"
        "static/js/engine.js       — client-side mirror of the inference engines (live panel)\n"
        "static/js/app.js          — navigation, dashboard, diagnosis + Full Assessment (Mode C)\n"
        "static/js/prevention.js   — Prevention Mode A wizard\n"
        "static/js/admin.js        — knowledge-base editor\n"
        "static/js/chat.js         — AI assistant widget"
    ).style = doc.styles["Normal"]

    h(doc, "5.3  Back-end Development", 2)
    body(doc, "The backend (app.py) registers the REST API and serves the page; db.py manages the MySQL "
              "connection and bootstraps the schema; engine.py and engine_prevent.py implement forward "
              "chaining; seed.py and prevention_seed.py hold the knowledge base. Core inference logic "
              "(engine.py, evaluation of a nested AND/OR condition):")
    doc.add_paragraph(
        "def _eval(condition, mem):\n"
        "    op = condition.get('op')\n"
        "    facts = condition.get('facts'); parts = condition.get('parts')\n"
        "    if op == 'AND':\n"
        "        if parts: return all(_eval(p, mem) for p in parts)\n"
        "        if facts: return all(f in mem for f in facts)\n"
        "    elif op == 'OR':\n"
        "        if parts: return any(_eval(p, mem) for p in parts)\n"
        "        if facts: return any(f in mem for f in facts)\n"
        "    return False"
    ).style = doc.styles["Normal"]
    body(doc, "The forward-chaining loop fires diagnosis rules until no new disease is added, then "
              "collects treatments and risks. The prevention engine uses the same _eval over the "
              "prevention rules, chaining RISK_* facts into REC_* recommendation facts.")
    doc.add_page_break()

    # ── 6.0 TESTING ───────────────────────────────────────────────────────────────
    h(doc, "6.0  TESTING", 1)

    h(doc, "Scenario 1 — Diagnosis: Anthracnose (Mode B)", 2)
    grid_table(doc, ["Input", "Selected fact"], [
        ["Fruit symptom", "F1: Fruit has sunken circular lesions"],
        ["Environment", "F28: Weather is humid"],
        ["Environment", "F36: Humidity is high"],
    ])
    body(doc, "Inference trace:")
    bullet(doc, "F1 → R1 (IF F1 OR F2 OR F3 OR F4 THEN D1) → Anthracnose (D1)")
    bullet(doc, "F1 + F28 → R9 (IF F1 AND F28 THEN D1) → reinforces Anthracnose")
    bullet(doc, "F36 + F28 → R34 (risk) → 'Risk of Anthracnose is HIGH'")
    bullet(doc, "Treatments R18, R26 → remove/destroy infected fruit; apply fungicide; field sanitation.")
    body(doc, "Conclusion: the grower is correctly told they have anthracnose (fruit rot), why, and how "
              "to treat and contain it.")

    h(doc, "Scenario 2 — Diagnosis: Phytophthora Blight (Mode B)", 2)
    grid_table(doc, ["Input", "Selected fact"], [
        ["Stem/root", "F41: Dark water-soaked lesion at stem base/crown"],
        ["Stem", "F22: Plant suddenly wilts"],
        ["Environment", "F54: Field flooded/waterlogged after heavy rain"],
        ["Environment", "F33: Soil is wet"],
    ])
    body(doc, "Inference trace:")
    bullet(doc, "F41 + F54 → R39 (IF F41 AND F54 THEN D9) → Phytophthora Blight (D9)")
    bullet(doc, "F22 + F54 → R40 → reinforces Phytophthora Blight")
    bullet(doc, "F54 + F33 → R58 (risk) → 'Risk of Phytophthora Blight is HIGH'")
    bullet(doc, "Treatments R50, R51 → improve drainage; Phytophthora fungicide; raised beds + drip; "
                "remove infected plants.")
    body(doc, "Conclusion: a newly added disease (D9) is diagnosed from the new crown-rot and "
              "waterlogging facts, demonstrating the expanded knowledge base.")

    h(doc, "Scenario 3 — Prevention: rainy season on clay soil (Mode A)", 2)
    grid_table(doc, ["Input", "Selected fact"], [
        ["Planting season (PQ14)", "PSEASON_RAINY"],
        ["Soil type (PQ15)", "PSOIL_CLAY"],
        ["Field drainage (PQ4)", "PDRAIN_POOR"],
        ["Humidity (PQ2)", "PHUMID_HIGH"],
    ])
    body(doc, "Inference trace:")
    bullet(doc, "PSEASON_RAINY + (PDRAIN_POOR or PSOIL_CLAY) → PR9 → RISK_PHYTO = VERY HIGH")
    bullet(doc, "PSOIL_CLAY + PDRAIN_POOR → PR10 → RISK_BWILT = HIGH")
    bullet(doc, "PSEASON_RAINY + PHUMID_HIGH → PR13 → RISK_ANTH = HIGH")
    bullet(doc, "RISK_PHYTO → PC11 → 'Plant on high raised beds with plastic mulch and drip irrigation…'")
    bullet(doc, "RISK_BWILT → PC4 → rotation + raised beds; PSEASON_RAINY → PC14 → rainy-season protection.")
    body(doc, "Overall risk = VERY HIGH. Conclusion: before planting, the grower is warned that a rainy "
              "season on waterlogged clay soil is extremely risky for Phytophthora blight and is given "
              "concrete preventive actions — demonstrating soil- and season-aware prevention.")

    h(doc, "Scenario 4 — Full Assessment: diagnosis + prevention combined (Mode C)", 2)
    body(doc, "This scenario verifies the combined mode. The grower runs the diagnosis interview and "
              "then the prevention wizard in one session; the endpoint /api/assess/full runs both "
              "engines and returns a single report.")
    body(doc, "Step 1 - Diagnosis inputs: F41, F22, F54, F33 (crown lesion, sudden wilt, waterlogged "
              "field, wet soil). Step 2 - Prevention inputs: PSEASON_RAINY, PSOIL_CLAY, PDRAIN_POOR, "
              "PHUMID_HIGH.")
    body(doc, "Combined output:")
    bullet(doc, "Diagnosis section: diseases D7 (Bacterial Wilt) and D9 (Phytophthora Blight) are "
                "identified, each with its treatment actions, plus the diagnosis inference trace.")
    bullet(doc, "Prevention section: overall risk VERY HIGH, with risk facts RISK_PHYTO, RISK_BWILT and "
                "RISK_ANTH and four recommended preventive actions (raised beds + mulch + drip, "
                "rotation, rainy-season protection, drainage).")
    body(doc, "Both sections appear on one screen and are stored as a single history record with "
              "mode = 'full'. Conclusion: the system links diagnosis and prevention so the grower sees "
              "what is wrong now (Phytophthora/bacterial wilt) and exactly how to stop it recurring, "
              "satisfying the requirement to show both outputs together.")
    doc.add_page_break()

    # ── 7.0 CONCLUSION ────────────────────────────────────────────────────────────
    h(doc, "7.0  CONCLUSION", 1)
    body(doc,
         "ChiliCare successfully delivers a rule-based expert system that helps chili growers both "
         "diagnose existing diseases and prevent future ones. By translating published plant-pathology "
         f"knowledge into a knowledge base of {n_facts} facts and {n_rules} rules "
         f"({n_facts + n_rules} in total) and applying a forward-chaining inference engine, the system "
         "emulates the reasoning of a human agronomist while remaining fully explainable through its "
         "live inference panel. Its three-mode design — Diagnosis, Prevention, and a combined Full "
         "Assessment — and its use of soil type, soil pH and planting season make "
         "its advice genuinely context-aware, which sets it apart from generic plant-care apps.")
    body(doc,
         "Because the knowledge base is stored in MySQL and editable through the admin panel, ChiliCare "
         "is easy to maintain and extend — new diseases, facts and rules can be added without changing "
         "code. Future improvements could include image-based symptom recognition, integration with "
         "field IoT sensors, and a mobile app, but even in its current form ChiliCare meets its "
         "objectives as an accessible, cost-effective and reliable decision-support tool for chili "
         "growers.")
    doc.add_page_break()

    # ── 8.0 REFERENCES ────────────────────────────────────────────────────────────
    h(doc, "8.0  REFERENCES", 1)
    for i, ref in enumerate(REFERENCES, 1):
        doc.add_paragraph(f"{i}.  {ref}")

    doc.save(OUT)
    print(f"[OK] Report written to {os.path.abspath(OUT)}")
    print(f"     Facts: {n_facts} | Rules: {n_rules} | Total: {n_facts + n_rules}")


if __name__ == "__main__":
    build()
