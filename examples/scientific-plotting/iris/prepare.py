"""Transcribe UCI's corrected Iris table to stdout without changing the measurements."""

import argparse
import csv
import hashlib
import sys
from zipfile import ZipFile

SHA256 = "0fed2a99db77ec533a62dc66894d3ec6df3b58b6a8f3cf4a6b47e4086b7f97dc"


def transcribe(archive, output):
    with ZipFile(archive) as source:
        data = source.read("bezdekIris.data")
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("The UCI source changed. Review its corrections before using these IDs.")
    rows = csv.reader(data.decode("ascii").strip().splitlines())
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(
        ["id", "species", "sepal_length_cm", "sepal_width_cm", "petal_length_cm", "petal_width_cm"]
    )
    for i, (sl, sw, pl, pw, species) in enumerate(rows, 1):
        writer.writerow([f"{i:03}", species.replace("-", " "), sl, sw, pl, pw])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", help="iris.zip from UCI, DOI 10.24432/C56C76")
    transcribe(cli.parse_args().archive, sys.stdout)
