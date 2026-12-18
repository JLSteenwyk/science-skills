"""Freeze exports once, then verify the exact file set and byte digests."""

import argparse
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MANIFEST = HERE / "challenges.sha256"


def manifest():
    lines = []
    for j in (1, 2, 3):
        case = ROOT / f"challenge{j}"
        if not (case / "request.md").is_file():
            raise SystemExit(f"Request missing from {case.name}")
        for p in sorted(case.iterdir()):
            if not p.is_file() or p.is_symlink():
                raise SystemExit(f"Unexpected path {p}")
            lines.append(
                f"{sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT).as_posix()}\n"
            )
    return "".join(lines).encode("utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--freeze", action="store_true")
    args = parser.parse_args()
    m = manifest()
    if args.freeze:
        with MANIFEST.open("xb") as f:
            f.write(m)
    if MANIFEST.read_bytes() != m:
        raise SystemExit("FAIL: challenge contents or names changed")
    print(sha256(m).hexdigest())
