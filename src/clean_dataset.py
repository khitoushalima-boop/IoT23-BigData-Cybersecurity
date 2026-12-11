
import gzip
import csv
from pathlib import Path

INPUT_DIR = Path("dataset/csv")
OUTPUT_DIR = Path("dataset/cleaned")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

total_files = 0
total_rows = 0
total_invalid = 0

for input_file in sorted(INPUT_DIR.glob("*.csv.gz")):
    print(f"\nTraitement : {input_file.name}")

    output_file = OUTPUT_DIR / input_file.name
    valid_rows = 0
    invalid_rows = 0

    with gzip.open(input_file, "rt", encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)

        with gzip.open(output_file, "wt", encoding="utf-8", newline="") as target:
            writer = csv.DictWriter(
                target,
                fieldnames=reader.fieldnames
            )
            writer.writeheader()

            for row in reader:
                # Vérifier que la ligne contient les 24 colonnes
                if None in row or any(
                    value is None for value in row.values()
                ):
                    invalid_rows += 1
                    continue

                # Supprimer les espaces inutiles
                row = {
                    key: value.strip()
                    for key, value in row.items()
                }

                writer.writerow(row)
                valid_rows += 1

    total_files += 1
    total_rows += valid_rows
    total_invalid += invalid_rows

    print(f"Lignes conservées : {valid_rows:,}")
    print(f"Lignes invalides : {invalid_rows:,}")

print("\n========== BILAN ==========")
print(f"Fichiers traités : {total_files}")
print(f"Lignes conservées : {total_rows:,}")
print(f"Lignes invalides : {total_invalid:,}")
print("Nettoyage terminé.")
