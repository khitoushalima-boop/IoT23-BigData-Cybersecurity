import gzip
import csv
from pathlib import Path
from collections import Counter

DATA_DIR = Path("dataset/cleaned")

label_counts = Counter()
detailed_counts = Counter()
proto_counts = Counter()

total_rows = 0

files = sorted(DATA_DIR.glob("*.csv.gz"))

print("Nombre de fichiers :", len(files))
print("Début de l'analyse EDA...")

for index, file in enumerate(files, 1):
    print(f"\n[{index}/{len(files)}] Analyse : {file.name}")

    with gzip.open(
        file, "rt", encoding="utf-8",
        errors="replace", newline=""
    ) as f:

        reader = csv.DictReader(f)

        for row in reader:
            total_rows += 1

            label_counts[row["label"]] += 1
            detailed_counts[row["detailed-label"]] += 1
            proto_counts[row["proto"]] += 1

print("\n========== BILAN EDA ==========")

print("Total des lignes :", f"{total_rows:,}")

print("\n--- Répartition des labels ---")
for label, count in label_counts.most_common():
    print(f"{label}: {count:,}")

print("\n--- Répartition des labels détaillés ---")
for label, count in detailed_counts.most_common(30):
    print(f"{label}: {count:,}")

print("\n--- Répartition des protocoles ---")
for proto, count in proto_counts.most_common():
    print(f"{proto}: {count:,}")

print("\nAnalyse EDA terminée.")
