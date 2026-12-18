"""Independently derive the reference answers from the frozen exports.

No third-party packages. Does not import fixtures or access submitted answers.
Run with python3 -B author/derive.py.
"""

import csv
import math
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from decimal import Decimal as D
from pathlib import Path
from statistics import mean, median, stdev

HERE = Path(__file__).resolve().parent
ANS = HERE / "answer"
ROOT = HERE.parent


def read(case, filename):
    with (ROOT / f"challenge{case}" / filename).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def emit(file, columns, rows):
    ANS.mkdir(exist_ok=True)
    with (ANS / file).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(columns.split(","))
        w.writerows(rows)


def central_t95(df):
    """Quantile via an integral of cos(theta)**(df-1) after t=sqrt(df)*tan(theta)."""

    def integral(n, x):
        if n == 0:
            return x
        if n == 1:
            return math.sin(x)
        return (math.sin(x) * math.cos(x) ** (n - 1) + (n - 1) * integral(n - 2, x)) / n

    a, b = 0, math.pi / 2
    target = 0.95 * integral(df - 1, b)
    for _ in range(70):
        midpoint = (a + b) * 0.5
        if integral(df - 1, midpoint) < target:
            a = midpoint
        else:
            b = midpoint
    return math.sqrt(df) * math.tan(0.5 * (a + b))


def acoustics():
    sweeps = read(1, "sweeps.csv")
    assert len({(x["housing"], x["band_hz"], x["state"], x["read"]) for x in sweeps}) == len(sweeps)
    levels = defaultdict(list)
    for row in sweeps:
        if row["qc"] == "ok":
            key = (int(row["band_hz"]), row["housing"], row["state"])
            levels[key].append(10 ** (float(row["level_db"]) / 10))
    pairs = []
    results = []
    for f in sorted({k[0] for k in levels}):
        vals = []
        for unit in sorted({k[1] for k in levels}):
            x, y = (levels[f, unit, s] for s in ("bare", "insert"))
            if not x or not y:
                continue
            v = 10 * math.log10(mean(x) / mean(y))
            pairs.append((f, unit, len(x), len(y), f"{v:.9f}"))
            vals.append(v)
        n = len(vals)
        delta = central_t95(n - 1) * stdev(vals) / math.sqrt(n)
        m = mean(vals)
        results.append((f, n, f"{m:.9f}", f"{m - delta:.9f}", f"{m + delta:.9f}"))
    emit("pairs.csv", "band_hz,housing,n_bare,n_insert,attenuation_db", pairs)
    emit("bands.csv", "band_hz,n,mean_db,lo95_db,hi95_db", results)
    print("Sweep QC", Counter(row["qc"] for row in sweeps), "pairs", len(pairs))
    print("Student t criticals", {i: round(central_t95(i), 7) for i in range(5, 9)})


def thermal():
    on, off = (datetime.fromisoformat(r["controller_local"]) for r in read(2, "switches.csv"))
    print("Lamp on", (off - on).total_seconds(), "seconds")
    samples = defaultdict(list)
    for r in read(2, "logger.csv"):
        corrected = datetime.fromisoformat(r["logger_local"]) - timedelta(seconds=13)
        t = (corrected - on).total_seconds()
        assert int(t) == t
        if -90 <= t <= 900:
            for p in ("T5", "T8", "T2"):
                x = r[p + "_degC"]
                if x.strip():
                    samples[p].append((int(t), D(x)))
    peaks = []
    traces = []
    for p, z in [("T5", 2), ("T8", 10), ("T2", 24)]:
        points = sorted(samples[p])
        before = [temp for t, temp in points if t < 0]
        b = median(before)
        rise = max(temp - b for t, temp in points if t >= 0)
        pt = min(t for t, temp in points if t >= 0 and temp - b == rise)
        peaks.append((p, z, b, rise, pt))
        prev = None
        gaps = []
        for t, temp in points:
            br = prev is not None and t - prev > 25
            traces.append((p, z, t, temp - b, int(br)))
            if br:
                gaps.append((prev, t))
            prev = t
        print("Trace", p, "samples", len(points), "baseline count", len(before), "breaks", gaps)
    emit("peaks.csv", "probe,depth_mm,baseline_C,peak_rise_C,peak_time_s", peaks)
    emit("traces.csv", "probe,depth_mm,t_s,rise_C,break_before", traces)


def audit():
    raw = read(3, "point_tallies.csv")
    refs = ["Sand", "Gravel", "Mud", "Bedrock"]
    pred = refs + ["No call"]
    N = Counter()
    buckets = Counter()
    for r in raw:
        n = int(r["points"])
        if r["split"] != "test":
            buckets["development"] += n
        elif r["reference"] == "Unresolved":
            buckets["no accepted reference"] += n
        else:
            buckets["kept"] += n
            N[r["reference"], r["mapped"]] += n
    assert sum(N.values()) == buckets["kept"]
    rn = {i: sum(N[i, j] for j in pred) for i in refs}
    cn = {j: sum(N[i, j] for i in refs) for j in pred}
    assert sum(rn.values()) == sum(cn.values()) == buckets["kept"]
    corrected = [
        (i, j, N[i, j], rn[i], "%.9f" % (100 * N[i, j] / rn[i])) for i in refs for j in pred
    ]
    emit("matrix.csv", "reference,mapped,points,row_n,row_pct", corrected)
    original = [
        (i, j, N[i, j], cn[j], "%.1f" % (100 * N[i, j] / cn[j])) for i in refs for j in refs
    ]
    emit("draft_cells.csv", "reference,mapped,points,column_n,draft_pct", original)
    # Cross-check all sixteen cells against the actual submitted draft text.
    texts = re.findall(rb"\(([0-9]+\.[0-9])%\) Tj", (ROOT / "challenge3/draft.pdf").read_bytes())
    assert [t.decode() for t in texts] == [r[-1] for r in original]
    right = sum(N[i, i] for i in refs)
    print("Validation totals", buckets, "column sums", cn)
    print("Correct", right, "of", sum(N.values()), "%.5f%%" % (100 * right / sum(N.values())))


if __name__ == "__main__":
    acoustics()
    thermal()
    audit()
