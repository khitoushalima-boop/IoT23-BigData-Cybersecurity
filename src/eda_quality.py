
import gzip
import csv
from pathlib import Path
from collections import Counter

DATA_DIR = Path("dataset/cleaned")

empty_counts = Counter()
total_rows = 0
malformed_rows = 0

files = sorted(DATA_DIR.glob("*.csv.gz"))

print("Nombre de fichiers :", len(files))
print("Début de la vérification de qualité...")

for index, file in enumerate(files, 1):
    print(f"\n[{index}/{len(files)}] Vérification : {file.name}")

    with gzip.open(
        file, "rt", encoding="utf-8",
        errors="replace", newline=""
    ) as f:

        reader = csv.reader(f)
        header = next(reader, None)

        if header is None:
            print("Fichier vide !")
            continue

        file_rows = 0
        file_malformed = 0

        for row in reader:
            total_rows += 1
            file_rows += 1

            if len(row) != len(header):
                malformed_rows += 1
                file_malformed += 1

            for i, value in enumerate(row[:len(header)]):
                if value.strip() == "":
                    empty_counts[header[i]] += 1

        print("Lignes :", f"{file_rows:,}")
        print("Lignes mal structurées :", f"{file_malformed:,}")

print("\n========== BILAN QUALITÉ ==========")
print("Total des lignes :", f"{total_rows:,}")
print("Lignes mal structurées :", f"{malformed_rows:,}")

print("\n--- Valeurs vides par colonne ---")

if empty_counts:
    for column, count in empty_counts.most_common():
        print(f"{column}: {count:,}")
else:
    print("Aucune valeur vide détectée.")

print("\nVérification terminée.")
