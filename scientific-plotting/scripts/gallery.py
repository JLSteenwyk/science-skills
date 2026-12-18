"""Make a local proof browser that contains its own PDF previews. No server."""

import base64
import json
from pathlib import Path

import pymupdf
from figures import json_file

TITLES = {
    "quartet": "Competing trees",
    "traits": "Traits across taxa",
    "genome": "Genomic tracks",
    "paired": "Paired measurements",
    "spatial": "Calibrated image",
    "mechanism": "Mechanism and tests",
    "time": "Development over time",
    "distribution": "Distributions",
    "library": "Drawing library",
}
CONCEPTS = {
    "integrated": "Aligned states",
    "mechanism": "Mechanism first",
    "evidence": "Measurements first",
}


def write(root, title, manifests, mode):
    cards = []
    for key, m in manifests.items():
        f = root / key
        with pymupdf.open(f / "figure.pdf") as doc:
            page = doc[0]
            factor = min(3.5, 2800 / max(page.rect.width, page.rect.height))
            image = base64.b64encode(
                page.get_pixmap(matrix=pymupdf.Matrix(factor, factor), alpha=False).tobytes("png")
            ).decode("ascii")
        proof = json_file(f / "preflight.json")
        marks = json.loads((f / "marks.json").read_text(encoding="utf-8"))
        alt = (f / "figure.alt.txt").read_text(encoding="utf-8").strip()
        caption = (f / "figure.caption.txt").read_text(encoding="utf-8").strip()
        label = (
            CONCEPTS[m["design"]]
            if mode == "compare" or (mode == "examples" and m["family"] == "mechanism")
            else TITLES[m["family"]]
        )
        cards.append(
            {
                "id": key,
                "label": label,
                "src": image,
                "alt": alt,
                "caption": caption,
                "sim": m["simulated"],
                "family": m["family"],
                "design": m["design"],
                "marks": marks,
                "issues": proof["fixes"],
                "notes": m["review"] + proof["review"],
                "width": m["width_mm"],
                "height": m["height_mm"],
                "style": m["style"],
                "files": list(m["files"]) + ["manifest.json"],
                "journal": m["journal"],
            }
        )
    payload = json.dumps(
        {"title": title, "mode": mode, "cards": cards},
        ensure_ascii=True,
        allow_nan=False,
        separators=(",", ":"),
    )
    template = (Path(__file__).resolve().parents[1] / "assets/gallery.html").read_text(
        encoding="utf-8"
    )
    (root / "index.html").write_text(
        template.replace(
            "@DATA@",
            payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"),
        ),
        encoding="utf-8",
    )
