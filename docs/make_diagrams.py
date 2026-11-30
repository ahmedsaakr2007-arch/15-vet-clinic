"""Regenerate the four PawsCare diagrams (needs Graphviz `dot` and matplotlib).

    python docs/make_diagrams.py
"""

from __future__ import annotations

import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "DejaVu Sans"
HEAD = f'bgcolor="white"; node [fontname="{FONT}", fontsize=11]; edge [fontname="{FONT}", fontsize=9, color="#54657a"];'

USE_CASE = f"""digraph usecase {{ rankdir=LR; {HEAD}
  o [label="Pet parent", shape=box, style="rounded,filled", fillcolor="#DCE6FA"];
  v [label="Vet / reception", shape=box, style="rounded,filled", fillcolor="#CDEBF5"];
  adm [label="Shelter admin", shape=box, style="rounded,filled", fillcolor="#E6D2F5"];
  node [shape=ellipse, style=filled, fillcolor="white", color="#1C49C2"];
  a1 [label="Book visit"]; a2 [label="Request refill"]; a3 [label="Board a pet"]; a4 [label="Adopt a pet, apply"]; a5 [label="Pay invoice"];
  node [color="#036A93"];
  b1 [label="Calendar, check in"]; b2 [label="SOAP note, sign"]; b3 [label="Vaccines, prescriptions"]; b4 [label="Pharmacy, labs"]; b5 [label="Billing"];
  node [color="#6504B5"];
  c1 [label="Application pipeline"]; c2 [label="Fosters"]; c3 [label="Reports, people, services"];
  o -> a1; o -> a2; o -> a3; o -> a4; o -> a5; v -> b1; v -> b2; v -> b3; v -> b4; v -> b5; adm -> c1; adm -> c2; adm -> c3;
}}"""

DATA_FLOW = f"""digraph dfd {{ rankdir=LR; {HEAD}
  user [label="Pet parent, clinic or admin", shape=box];
  web [label="Browser app\\n(HTML, CSS, JS)", shape=ellipse, style=filled, fillcolor="#DCE8FF"];
  api [label="JSON API", shape=ellipse, style=filled, fillcolor="#E6E6E6"];
  hub [label="PawsCareHub\\nrules R1-R20", shape=ellipse, style=filled, fillcolor="#E6D2F5"];
  db [label="SQLite\\n29 tables", shape=cylinder, style=filled, fillcolor="#FFF1CC"];
  user -> web [label="clicks"]; web -> api [label="fetch"]; api -> hub [label="call"]; hub -> db [label="SQL"]; db -> hub; hub -> api; api -> web [label="JSON"];
}}"""

ACTIVITY = f"""digraph act {{ rankdir=TB; {HEAD} node [shape=box, style="rounded,filled", fillcolor="white", color="#1C49C2"];
  subgraph cluster_u {{ label="Pet parent"; style=filled; fillcolor="#F4F4F4"; a1 [label="Choose pet, type, slot"]; a2 [label="Arrive, check in"]; a3 [label="Receive care, vaccines, Rx"]; a4 [label="Pay invoice"]; }}
  subgraph cluster_s {{ label="System"; style=filled; fillcolor="#CDEBF5"; b1 [label="R1-R3: hours, overlap, grid"]; b2 [label="R4: status flow"]; b3 [label="R5-R11: vaccine, dose, allergy, SOAP"]; b4 [label="R12, R13: invoice, tax, lock"]; }}
  a1 -> b1 -> a2 -> b2 -> a3 -> b3 -> a4 -> b4;
}}"""

def render_dot(name: str, src: str) -> None:
    path = os.path.join(HERE, name + ".dot")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(src)
    subprocess.run(["dot", "-Tpng", "-Gdpi=130", path, "-o", os.path.join(HERE, name + ".png")], check=True)


def sequence() -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    actors = ["Owner", "Browser", "API", "PawsCareHub", "SQLite"]
    msgs = [(0, 1, "click Book"), (1, 2, "POST /api/book"), (2, 3, "book_appointment()"), (3, 4, "read hours, overlaps (R1-R3)"), (4, 3, "rows"), (3, 4, "INSERT appointments"), (3, 4, "INSERT notifications"), (3, 2, "appointment id"), (2, 1, "JSON"), (1, 0, "confirmation shown")]
    fig, ax = plt.subplots(figsize=(11, 7))
    for i, a in enumerate(actors):
        ax.text(i, 0.3, a, ha="center", fontsize=11, bbox=dict(boxstyle="round", fc="#DCE8FF", ec="#1C49C2"))
        ax.plot([i, i], [0, -len(msgs) - 0.5], color="#9ca3af", lw=1, ls="--")
    for n, (a, b, t) in enumerate(msgs):
        y = -n - 0.5
        ax.annotate("", xy=(b, y), xytext=(a, y), arrowprops=dict(arrowstyle="->", color="#1C49C2"))
        ax.text((a + b) / 2, y + 0.1, t, ha="center", fontsize=9)
    ax.set_xlim(-0.5, 4.5)
    ax.set_ylim(-len(msgs) - 1, 1)
    ax.axis("off")
    fig.savefig(os.path.join(HERE, "03-sequence-diagram.png"), dpi=130, bbox_inches="tight")


if __name__ == "__main__":
    render_dot("01-use-case-diagram", USE_CASE)
    render_dot("02-activity-diagram", ACTIVITY)
    render_dot("04-data-flow-diagram", DATA_FLOW)
    sequence()
