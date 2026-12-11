
import csv
import gzip
from pathlib import Path
from typing import Iterator, Optional

from src.config import (
    DATASET_DIR,
    EXPECTED_FILES,
)


# =========================================================
# LECTEUR DU DATASET IOT-23
# Lecture progressive sans chargement complet en mémoire
# =========================================================

def discover_files() -> list[Path]:
    """Découvre et trie les fichiers CSV compressés."""

    files = sorted(DATASET_DIR.glob("*.csv.gz"))

    if not files:
        raise FileNotFoundError(
            f"Aucun fichier CSV.GZ trouvé dans : {DATASET_DIR}"
        )

    if len(files) != EXPECTED_FILES:
        raise ValueError(
            f"Nombre de fichiers incorrect : {len(files)} "
            f"(attendu : {EXPECTED_FILES})"
        )

    return files


def get_capture_name(file_path: Path) -> str:
    """Retourne le nom de la capture sans extension."""

    name = file_path.name

    if name.endswith(".csv.gz"):
        return name[:-7]

    return file_path.stem


def iter_file_rows(
    file_path: Path,
    limit: Optional[int] = None
) -> Iterator[dict]:
    """
    Lit un fichier CSV.GZ ligne par ligne.

    limit=None : lit toutes les lignes.
    limit=N    : lit au maximum N lignes.

    Les valeurs restent sous forme de chaînes de caractères.
    """

    capture = get_capture_name(file_path)

    with gzip.open(
        file_path,
        mode="rt",
        encoding="utf-8-sig",
        newline=""
    ) as compressed_file:

        reader = csv.DictReader(compressed_file)

        if not reader.fieldnames:
            raise ValueError(
                f"En-tête CSV absent : {file_path.name}"
            )

        for row_number, row in enumerate(reader, start=1):

            if limit is not None and row_number > limit:
                break

            if not row:
                continue

            # Éliminer les éventuelles colonnes supplémentaires
            # produites par des lignes CSV mal formées.
            row.pop(None, None)

            # Nettoyer les espaces autour des noms et valeurs.
            document = {
                str(key).strip(): (
                    value.strip() if isinstance(value, str) else value
                )
                for key, value in row.items()
                if key is not None
            }

            # Métadonnées de traçabilité.
            document["capture"] = capture
            document["source_row"] = row_number

            yield document


def iter_dataset_rows(
    limit_per_file: Optional[int] = None
) -> Iterator[dict]:
    """
    Parcourt toutes les captures successivement.

    Ne conserve jamais l'ensemble du dataset en mémoire.
    """

    for file_path in discover_files():

        print(f"Lecture : {file_path.name}", flush=True)

        yield from iter_file_rows(
            file_path,
            limit=limit_per_file
        )


def inspect_dataset() -> None:
    """Affiche les informations générales des fichiers."""

    files = discover_files()

    print("=" * 60)
    print("DATASET IOT-23")
    print("=" * 60)

    print("Dossier :", DATASET_DIR)
    print("Nombre de captures :", len(files))

    total_compressed_size = sum(
        file.stat().st_size for file in files
    )

    print(
        "Taille compressée :",
        round(total_compressed_size / (1024 ** 3), 2),
        "Go"
    )

    for file_path in files:
        print(
            get_capture_name(file_path),
            "|",
            round(file_path.stat().st_size / (1024 ** 2), 2),
            "Mo"
        )


if __name__ == "__main__":

    inspect_dataset()

    print("\nTEST DE LECTURE :")

    files = discover_files()
    first_file = files[0]

    print("Premier fichier :", first_file.name)

    for index, document in enumerate(
        iter_file_rows(first_file, limit=3),
        start=1
    ):
        print(
            f"Ligne test {index} :",
            "capture =", document["capture"],
            "| source_row =", document["source_row"],
            "| champs =", len(document)
        )

    print("\nTest terminé.")
