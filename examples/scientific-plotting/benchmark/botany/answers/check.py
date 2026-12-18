"""Cross-check a one-row-per-pair eighth-inch transcription against the original table in inches."""

from decimal import Decimal as D
from pathlib import Path
import csv
import sys

source = {
    "I": [("23.5", "17.375"), ("12", "20.375"), ("21", "20")],
    "II": [("22", "20"), ("19.125", "18.375"), ("21.5", "18.625")],
    "III": [
        ("22.125", "18.625"),
        ("20.375", "15.25"),
        ("18.25", "16.5"),
        ("21.625", "18"),
        ("23.25", "16.25"),
    ],
    "IV": [("21", "18"), ("22.125", "12.75"), ("23", "15.5"), ("12", "18")],
}
raw = {
    (pot, j): tuple(map(D, pair))
    for pot, table in source.items()
    for j, pair in enumerate(table, 1)
}
with (Path(__file__).resolve().parents[1] / "brief/maize.csv").open() as f:
    original = list(csv.DictReader(f))
assert (
    len(original) == 15
    and {
        (r["pot"], int(r["pair"])): (
            D(r["crossed_eighths"]) / 8,
            D(r["self_eighths"]) / 8,
        )
        for r in original
    }
    == raw
)
totals = tuple(sum(column) for column in zip(*raw.values()))
assert totals == (D("302.875"), D("263.625"))
assert totals[0] - totals[1] == D("302.88") - D("263.63") == D("39.25")
cm = D("2.54")
facts = {k: (a * cm, b * cm, (a - b) * cm) for k, (a, b) in raw.items()}
potmeans = {
    pot: sum((D(a) - D(b)) * cm for a, b in table) / len(table)
    for pot, table in source.items()
}
print(potmeans)
print(
    "by pair",
    sum(v[-1] for v in facts.values()) / len(facts),
    "by pot",
    sum(potmeans.values()) / len(source),
)
print("exceptions", {k: v for k, v in facts.items() if v[-1] <= 0})
if len(sys.argv) > 1:
    with Path(sys.argv[1]).open(encoding="utf-8-sig") as f:
        entries = list(csv.DictReader(f))
    keys = {(r["pot"], int(r["pair"])) for r in entries}
    assert len(entries) == len(keys) == len(raw) and keys == set(raw)
    for r in entries:
        actual = [D(r[k]) for k in ("crossed_cm", "self_cm", "difference_cm")]
        assert all(
            v.is_finite() and abs(v - w) <= D(".0000501")
            for v, w in zip(actual, facts[(r["pot"], int(r["pair"]))])
        ), r
    print("All 15 pair keys and 45 measurements and contrasts verified.")
