"""Select six complete classes from the public UCI Leaf archive without rewriting any masks."""

import argparse
import csv
import hashlib
import io
import re
import zipfile
from pathlib import Path

SHA256 = "9d951760ac7609f5e824b2d996d8f1ab09d06febb67653a2abb84065ee379522"
# Names from Table 1, including class 11, misspelled in a directory name.
SPECIES = {
    11: "Acer palmatum",
    6: "Crataegus monogyna",
    5: "Quercus robur",
    7: "Ilex aquifolium",
    8: "Nerium oleander",
    13: "Corylus avellana",
}
CREDIT = (
    "Selected records and original binary masks from Silva & Marçal (2013), Leaf, "
    "UCI Machine Learning Repository. https://doi.org/10.24432/C53C78 "
    "(CC BY 4.0, https://creativecommons.org/licenses/by/4.0/). "
    "We kept all specimens of six classes, renamed the files and reformatted selected columns."
)


def prepare(archive, out):
    with archive.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA256:
            raise ValueError("Source archive changed. Check specimen IDs, features and rights.")
    out.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(archive) as z:
        masks = {}
        for path in z.namelist():
            match = re.fullmatch(r"BW/[^/]+/iPAD2_C(\d+)_EX(\d+)_B.TIFF", path)
            if match and int(match[1]) in SPECIES:
                masks[int(match[1]), int(match[2])] = path
        table = csv.reader(io.StringIO(z.read("leaf.csv").decode("ascii")))
        data = {(int(r[0]), int(r[1])): r[5] for r in table if r and int(r[0]) in SPECIES}
        if set(data) != set(masks) or len(data) != 70:
            raise ValueError("Check one-to-one correspondence of masks and records.")
        with (
            (out / "specimens.csv").open("w", newline="", encoding="utf-8") as f,
            zipfile.ZipFile(out / "masks.zip", "w") as pack,
        ):

            def store(name, content):
                pack.writestr(zipfile.ZipInfo(name), content, compress_type=zipfile.ZIP_DEFLATED)

            store("CREDIT.txt", CREDIT + "\n")
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(["group", "species", "specimen", "solidity", "sha256"])
            for k, species in SPECIES.items():
                for (c, n), ratio in sorted(data.items()):
                    if c == k:
                        b = z.read(masks[c, n])
                        store(f"{c:02}-{n:02}.tiff", b)
                        writer.writerow(
                            [f"{c:02}", species, f"{n:02}", ratio, hashlib.sha256(b).hexdigest()]
                        )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path, help="Original UCI leaf.zip")
    cli.add_argument("out", type=Path, help="A new output folder")
    a = cli.parse_args()
    prepare(a.archive, a.out)
