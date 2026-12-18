"""Probe the published skill on controlled edits to disposable copies of the example."""

import argparse
import sys
import tempfile
import unittest
from pathlib import Path

import pymupdf as pdf
from matplotlib.patches import Rectangle

SKILL = Path(__file__).resolve().parents[3] / "scientific-plotting"
sys.path[:0] = [str(SKILL / "templates/bills"), str(SKILL / "scripts")]

import check_proof  # noqa: E402
import compare_proofs  # noqa: E402
import figure as f  # noqa: E402
import preflight  # noqa: E402

# Each of these edits must trigger the relevant check, even with no baseline PDF.
CASES = {
    "moved_point": "position",
    "wrong_count": "numbers",
    "tiny_axis": "Smallest text",
    "wrong_fit": "fit endpoint",
    "axis_unit": "length",
    "species_key": "Adélie",
    "season_order": "2009–10",
    "reversed_graphic": "Read .0.24",
    "bill_endpoint": "length bracket",
    "stale_caption": "caption",
    "alt_sign": "alt text",
    "covered_points": "9 featureless",
    "scale_mismatch": "position",
    "depth_units": "depth",
    "depth_bracket": "depth bracket",
    "key_shape": "Chinstrap",
    "season_stem": "connection",
    "caption_words": "caption",
    "overprint_gray": "9 featureless",
    "stale_tie": "SVG title for split-Gentoo-22",
    "duplicate_fit": "one fit",
    "solid_pooled": "line style",
    "covered_estimate": "summary symbol",
}


def make(out, name, df, stats):
    original_caption, original_alt = f.legend(df, stats, True, "abc")
    folder = out / name
    folder.mkdir(exist_ok=True, parents=True)
    base = folder / "bills_nature"
    fig = f.build(df, stats, f.PROFILES["nature"], False, False)
    keys, anatomy, chart, summary = fig.axes
    assert [a.get_gid() for a in fig.axes] == [
        "labels-and-key",
        "bill-landmarks",
        "by-species",
        "correlations",
    ]
    caption, alt = original_caption, original_alt
    if name == "moved_point":
        p = chart.collections[0]
        coords = p.get_offsets().copy()
        coords[0, 0] += 0.1
        p.set_offsets(coords)
    if name == "wrong_count":
        assert summary.texts[9].get_text() == "342"
        summary.texts[9].set_text("344")
    if name == "tiny_axis":
        chart.xaxis.label.set_fontsize(3.5)
    if name == "wrong_fit":
        for line in chart.lines[:2]:
            line.set_ydata(line.get_ydata() + 0.6)
    if name == "duplicate_fit":
        for source, copy in zip(chart.lines[:2], chart.lines[2:4], strict=True):
            copy.set_data(*source.get_data())
            copy.set_color(source.get_color())
    if name == "solid_pooled":
        for line in chart.lines[-2:]:
            assert line.get_gid().startswith("fit-Pooled-")
            line.set_linestyle("-")
    if name == "covered_estimate":
        mark = summary.lines[6]
        assert mark.get_marker() == "D"
        x, y = mark.get_xydata()[0]
        summary.add_patch(
            Rectangle((x - 1.4, y - 1.4), 2.8, 2.8, color="white", linewidth=0, zorder=50)
        )
    if name == "axis_unit":
        chart.set_xlabel("Bill length (cm)")
    if name == "species_key":
        keys.texts[1].set_text("Gentoo")
        keys.texts[3].set_text("Adélie")
    if name == "season_order":
        vals = {"2007–08": "2009–10", "2009–10": "2007–08"}
        for t in summary.texts:
            if t.get_text() in vals:
                t.set_text(vals[t.get_text()])
    if name == "reversed_graphic":
        zero = summary.lines[4].get_xdata()[0]
        for line in summary.lines[5:7]:
            line.set_xdata(2 * zero - line.get_xdata())
    if name == "bill_endpoint":
        anatomy.lines[0].set_xdata([53, 53, 70, 70])
        anatomy.texts[0].set_x(61.5)
    if name == "stale_caption":
        caption = caption.replace("342 have both", "344 have both")
        assert caption != original_caption
    if name == "alt_sign":
        alt = alt.replace("−0.24", "+0.24")
        assert alt != original_alt
    if name == "scale_mismatch":
        # An illustrator moves the labels without rescaling the data, leaving equally spaced ticks.
        chart.set_xticks([35, 40, 45, 50, 55, 60], ["30", "35", "40", "45", "50", "55"])
    if name == "depth_units":
        chart.set_ylabel("Bill depth (cm)")
    if name == "depth_bracket":
        bar = anatomy.lines[1]
        assert bar.get_gid() == "depth-bracket"
        bar.set_ydata([32.7, 32.7, 42.5, 42.5])
    if name == "key_shape":
        assert keys.lines[1].get_marker() == "^"
        keys.lines[1].set_marker("s")
    if name == "season_stem":
        # Disconnect the last Gentoo estimate from the right end of its stem.
        stem = summary.lines[-6]
        assert summary.lines[-5].get_marker() == "s"
        x0, x1 = stem.get_xdata()
        stem.set_xdata([x0, x1 - 2.5])
    if name == "caption_words":
        caption = caption.replace("negatively when pooled", "positively when pooled")
        assert caption != original_caption
    if name in ("covered_points", "overprint_gray"):
        chart.add_patch(
            Rectangle(
                (40.25, 18.9),
                3.5,
                1.6,
                fill=True,
                facecolor="#e5e5e5" if name == "overprint_gray" else "white",
                edgecolor="none",
                zorder=50,
            )
        )
    fig.savefig(
        base.with_suffix(".pdf"),
        metadata={"Title": "Bill dimensions in the Palmer Archipelago", "CreationDate": None},
    )
    f.save_svg(fig, base.with_suffix(".svg"), df[df.included], caption, alt)
    f.plt.close(fig)
    if name == "stale_tie":
        # Drop the second member of a tie from the first mark's tooltip only.
        svg = base.with_suffix(".svg")
        old = svg.read_text(encoding="utf-8")
        pair = ", Gentoo 33 (PAL0708, N56A1)"
        assert old.count(pair) == 2
        svg.write_text(old.replace(pair, "", 1), encoding="utf-8")
    base.with_suffix(".caption.txt").write_text(caption + "\n")
    base.with_suffix(".alt.txt").write_text(alt + "\n")
    return base.with_suffix(".pdf")


class FigureTests(unittest.TestCase):
    def test_deliberate_edits(self):
        frame = f.load_data()
        stats = f.estimates(frame)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            control = make(out, "clean", frame, stats)
            check_proof.verify(control)
            for name, reason in CASES.items():
                with self.subTest(edit=name):
                    path = make(out, name, frame, stats)
                    args = argparse.Namespace(
                        pdf=path,
                        caption=path.with_suffix(".caption.txt"),
                        alt=path.with_suffix(".alt.txt"),
                        checks=None,
                        journal="nature",
                        min_ppi=None,
                        at_width_mm=183.0,
                        panels="abc",
                    )
                    with pdf.open(path) as doc:
                        result = preflight.inspect(doc[0], args)
                    if name == "tiny_axis":
                        self.assertRegex(" ".join(result["fixes"]), reason)
                    else:
                        with self.assertRaisesRegex(ValueError, reason):
                            check_proof.verify(path)
                    if name in ("covered_points", "overprint_gray"):
                        self.assertEqual(len(result["mark_visibility"]["flat_centers_mm"]), 9)
                    diff, _, _ = compare_proofs.summarize(control, path)
                    self.assertTrue(diff["review_changes"])
                    self.assertEqual(
                        bool(diff["changed_pixels"]),
                        name not in ("stale_caption", "alt_sign", "caption_words", "stale_tie"),
                    )


if __name__ == "__main__":
    unittest.main()
