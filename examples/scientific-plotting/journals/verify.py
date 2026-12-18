#!/usr/bin/env python3
"""Keep the gallery command available. The reader now ships with the skill."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scientific-plotting/templates/bills"))
from check_proof import main  # noqa: E402
from check_proof import verify as verify

if __name__ == "__main__":
    main()
