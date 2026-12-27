"""Data files for Circos, in addition to the matrix."""

import random
from pathlib import Path


def write_circos_data(totals: dict[str, int], folder: Path) -> None:
    """Write the karyotype and a random color for each address."""
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "karyotype.txt", "w") as karyotype:
        for i, total in enumerate(totals.values()):
            karyotype.write(f"chr - id{i} {i} 0 {total} id{i}\n")
    with open(folder / "colors.conf", "w") as colors:
        for i in range(len(totals)):
            color = ",".join(str(random.randint(0, 255)) for _ in range(3))
            colors.write(f"id{i} {color}\n")
