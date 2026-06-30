"""
Render the ChiliCare knowledge-representation semantic network as a PNG, so it can
be embedded directly in the report (Figure 2.2.1). Conceptual / entity-type level,
matching the abstraction of the example Flexpert report figure.

Run from the chilicare folder:  python -m tools.make_semantic_network
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "docs", "semantic-network.png")

# id -> (label, colour, (x, y))
NODES = {
    "KB":   ("ChiliCare\nKnowledge\nBase", "#1B5E20", (0.0, 0.0)),
    "CAT":  ("Symptom\nCategories\n(Fruit · Leaf ·\nStem · Env)", "#2E7D32", (-4.3, 2.3)),
    "SYM":  ("Symptoms /\nFacts (58)", "#388E3C", (0.0, 3.5)),
    "DIS":  ("Diseases\n(12)", "#C62828", (4.2, 2.3)),
    "TRT":  ("Treatments &\nCultural\nControls", "#00695C", (7.4, 3.1)),
    "RFAC": ("Risk Factors\n(soil · pH ·\nseason ·\ndrainage)", "#1565C0", (-4.2, -3.0)),
    "RISK": ("Disease Risk\nAssessment", "#283593", (1.5, -3.1)),
    "REC":  ("Preventive\nRecommendations", "#6A1B9A", (5.6, -3.0)),
}

# (from, to, relationship label)
EDGES = [
    ("KB", "CAT", "has"),
    ("KB", "DIS", "knows"),
    ("KB", "RISK", "assesses"),
    ("CAT", "SYM", "group"),
    ("SYM", "DIS", "indicate"),
    ("DIS", "TRT", "treated by"),
    ("RFAC", "RISK", "raise"),
    ("RISK", "REC", "reduced by"),
    ("RISK", "DIS", "predicts"),
]

CHAR_W = 0.115   # data units per character (tuned to font size)
LINE_H = 0.62    # data units per text line


def half_size(label):
    lines = label.split("\n")
    hw = max(1.05, (max(len(l) for l in lines) * CHAR_W) / 2 + 0.35)
    hh = (len(lines) * LINE_H) / 2 + 0.22
    return hw, hh


def box_edge(center, half, toward):
    """Point where the line center->toward exits the node's box."""
    cx, cy = center
    hw, hh = half
    dx, dy = toward[0] - cx, toward[1] - cy
    if dx == 0 and dy == 0:
        return center
    sx = hw / abs(dx) if dx else float("inf")
    sy = hh / abs(dy) if dy else float("inf")
    s = min(sx, sy)
    return (cx + dx * s, cy + dy * s)


def main():
    halves = {k: half_size(v[0]) for k, v in NODES.items()}
    fig, ax = plt.subplots(figsize=(13.5, 8.2))

    # edges first (so boxes sit on top)
    for a, b, label in EDGES:
        ca, cb = NODES[a][2], NODES[b][2]
        pa = box_edge(ca, halves[a], cb)
        pb = box_edge(cb, halves[b], ca)
        ax.add_patch(FancyArrowPatch(
            pa, pb, arrowstyle="-|>", mutation_scale=16, lw=1.7,
            color="#A79F8C", connectionstyle="arc3,rad=0.05", shrinkA=2, shrinkB=4,
            zorder=1,
        ))
        mx, my = (pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2
        ax.text(mx, my, label, fontsize=8.5, color="#4a4536", ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.18", fc="#F5F1E8", ec="none"), zorder=3)

    # nodes
    for k, (label, color, (x, y)) in NODES.items():
        hw, hh = halves[k]
        ax.add_patch(FancyBboxPatch(
            (x - hw, y - hh), 2 * hw, 2 * hh,
            boxstyle="round,pad=0.02,rounding_size=0.25",
            fc=color, ec="white", lw=2.5, zorder=2,
        ))
        ax.text(x, y, label, fontsize=9.5, color="white", fontweight="bold",
                ha="center", va="center", zorder=4)

    ax.set_title(
        "Figure 2.2.1 — ChiliCare Overall Knowledge Representation (Semantic Network)",
        fontsize=13, color="#2C5F3F", fontweight="bold", pad=16,
    )
    ax.set_xlim(-9.2, 9.4)
    ax.set_ylim(-4.6, 4.6)
    ax.set_aspect("equal")
    ax.axis("off")
    plt.tight_layout()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    plt.savefig(OUT, dpi=150, bbox_inches="tight", facecolor="white")
    print(f"[OK] wrote {OUT}")


if __name__ == "__main__":
    main()
