import gzip
import csv
from pathlib import Path

DATA_DIR = Path("dataset/cleaned")

NUMERIC_COLUMNS = [
    "duration",
    "orig_bytes",
    "resp_bytes",
    "missed_bytes",
    "orig_pkts",
    "orig_ip_bytes",
    "resp_pkts",
    "resp_ip_bytes"
]

stats = {
    col: {
        "count": 0,
        "invalid": 0,
        "min": float("inf"),
        "max": float("-inf"),
        "sum": 0.0
    }
    for col in NUMERIC_COLUMNS
}

files = sorted(DATA_DIR.glob("*.csv.gz"))

print("Début de l'analyse numérique...")

for index, file in enumerate(files, 1):
    print(f"\n[{index}/{len(files)}] {file.name}")

    with gzip.open(
        file, "rt", encoding="utf-8",
        errors="replace", newline=""
    ) as f:

        reader = csv.DictReader(f)

        for row in reader:
            for col in NUMERIC_COLUMNS:
                value = row[col].strip()

                try:
                    number = float(value)

                    if not number == number or number in (float("inf"), float("-inf")):
                        stats[col]["invalid"] += 1
                        continue

                    s = stats[col]
                    s["count"] += 1
                    s["sum"] += number
                    s["min"] = min(s["min"], number)
                    s["max"] = max(s["max"], number)

                except (ValueError, AttributeError):
                    stats[col]["invalid"] += 1

print("\n========== STATISTIQUES NUMÉRIQUES ==========")

for col, s in stats.items():
    print(f"\nVariable : {col}")
    print("Valeurs valides :", f"{s['count']:,}")
    print("Valeurs invalides :", f"{s['invalid']:,}")

    if s["count"] > 0:
        print("Minimum :", s["min"])
        print("Maximum :", s["max"])
        print("Moyenne :", s["sum"] / s["count"])
    else:
        print("Aucune valeur numérique valide.")

print("\nAnalyse numérique terminée.")
