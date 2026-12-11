
import csv
import gzip
from collections import Counter
from pathlib import Path

from src.data_reader import discover_files


def inspect_csv(file_path: Path):
    """Vérifie l'en-tête et quelques lignes du fichier."""

    with gzip.open(
        file_path,
        mode="rt",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        reader = csv.reader(f)

        header = next(reader, None)

        if not header:
            return None, 0, ["Fichier vide ou sans en-tête"]

        header = [column.strip() for column in header]

        problems = []

        duplicates = [
            name for name, count in Counter(header).items()
            if count > 1
        ]

        if duplicates:
            problems.append(
                f"Colonnes dupliquées : {duplicates}"
            )

        checked = 0

        for row in reader:
            if not row:
                continue

            checked += 1

            if len(row) != len(header):
                problems.append(
                    f"Nombre de champs incorrect à la ligne {checked + 1}: "
                    f"{len(row)} au lieu de {len(header)}"
                )
                break

            if checked >= 10:
                break

        return header, checked, problems


def main():

    files = discover_files()

    reference_header = None
    compatible = 0

    print("=" * 65)
    print("VALIDATION DES STRUCTURES CSV - IOT-23")
    print("=" * 65)

    for file_path in files:

        header, checked, problems = inspect_csv(file_path)

        print(f"\nFichier : {file_path.name}")

        if header is None:
            print("ERREUR : en-tête absent")
            continue

        print("Nombre de colonnes :", len(header))
        print("Lignes de test vérifiées :", checked)

        if reference_header is None:
            reference_header = header
            print("Structure de référence définie.")

        elif header == reference_header:
            compatible += 1
            print("Structure compatible.")

        else:
            missing = sorted(set(reference_header) - set(header))
            additional = sorted(set(header) - set(reference_header))

            print("Structure différente.")
            print("Colonnes absentes :", missing)
            print("Colonnes supplémentaires :", additional)

        for problem in problems:
            print("AVERTISSEMENT :", problem)

    print("\n" + "=" * 65)
    print("RÉSUMÉ")
    print("=" * 65)

    print("Fichiers examinés :", len(files))
    print("Fichiers compatibles avec le premier :", compatible)
    print("Colonnes de référence :", reference_header)


if __name__ == "__main__":
    main()
