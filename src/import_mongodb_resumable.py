import argparse
import json
from pathlib import Path

from pymongo import MongoClient, UpdateOne

from src.config import (
    MONGO_URI,
    MONGO_DATABASE,
    MONGO_BATCH_SIZE,
)
from src.data_reader import discover_files, iter_file_rows
from src.data_transformer import transform_record


# ============================================================
# IMPORT MONGODB REPRENABLE - MODE TEST UNIQUEMENT
# ============================================================

TEST_COLLECTION = "network_traffic_resumable_test"
CHECKPOINT_FILE = Path("reports/mongodb_resumable_checkpoint.json")
MAX_TEST_LIMIT = 10_000


def save_checkpoint(data):
    """Enregistre la progression de façon sécurisée."""
    CHECKPOINT_FILE.parent.mkdir(parents=True, exist_ok=True)

    temp_file = CHECKPOINT_FILE.with_suffix(".tmp")
    with temp_file.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    temp_file.replace(CHECKPOINT_FILE)


def load_checkpoint():
    """Charge la progression précédente."""
    if not CHECKPOINT_FILE.exists():
        return {
            "file_index": 0,
            "last_source_row": 0,
            "total_rows_processed": 0,
        }

    with CHECKPOINT_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)


def run_import(limit):
    files = discover_files()

    if not files:
        print("Aucun fichier CSV trouvé.")
        return

    checkpoint = load_checkpoint()

    file_index = checkpoint["file_index"]
    last_source_row = checkpoint["last_source_row"]

    if file_index >= len(files):
        print("Tous les fichiers ont déjà été parcourus.")
        return

    client = MongoClient(MONGO_URI)

    try:
        db = client[MONGO_DATABASE]
        collection = db[TEST_COLLECTION]

        operations = []
        processed_this_run = 0
        inserted_this_run = 0
        stop = False

        current_file_index = file_index
        current_source_row = last_source_row

        print("=" * 65)
        print("IMPORT MONGODB REPRENABLE - MODE TEST")
        print("=" * 65)
        print("Base :", MONGO_DATABASE)
        print("Collection :", TEST_COLLECTION)
        print("Limite de cette exécution :", limit)
        print("Progression précédente :", checkpoint["total_rows_processed"])
        print("Fichier de départ :", file_index + 1, "/", len(files))

        def flush_batch():
            nonlocal operations, inserted_this_run

            if not operations:
                return

            result = collection.bulk_write(operations, ordered=False)
            inserted_this_run += result.upserted_count

            save_checkpoint({
                "file_index": current_file_index,
                "last_source_row": current_source_row,
                "total_rows_processed": (
                    checkpoint["total_rows_processed"] + processed_this_run
                ),
            })

            print(
                "Lignes traitées :", processed_this_run,
                "| Nouveaux documents :", inserted_this_run,
            )

            operations = []

        for index in range(file_index, len(files)):
            current_file_index = index
            file_path = files[index]

            print("\nLecture :", file_path.name)

            skip_until = last_source_row if index == file_index else 0

            for record in iter_file_rows(file_path):
                source_row = int(record.get("source_row", 0))

                if source_row <= skip_until:
                    continue

                document = transform_record(record)

                if not document or not document.get("_id"):
                    raise ValueError(
                        f"Document sans identifiant dans {file_path.name}, "
                        f"ligne {source_row}"
                    )

                operations.append(
                    UpdateOne(
                        {"_id": document["_id"]},
                        {"$setOnInsert": document},
                        upsert=True,
                    )
                )

                current_source_row = source_row
                processed_this_run += 1

                if len(operations) >= MONGO_BATCH_SIZE:
                    flush_batch()

                if processed_this_run >= limit:
                    flush_batch()
                    stop = True
                    break

            if stop:
                break

            # Le fichier est entièrement parcouru.
            flush_batch()

            current_file_index = index + 1
            current_source_row = 0

            save_checkpoint({
                "file_index": current_file_index,
                "last_source_row": 0,
                "total_rows_processed": (
                    checkpoint["total_rows_processed"] + processed_this_run
                ),
            })

        print("\n" + "=" * 65)
        print("RÉSULTAT")
        print("=" * 65)
        print("Lignes traitées pendant cette exécution :", processed_this_run)
        print("Nouveaux documents :", inserted_this_run)
        print("Documents dans la collection :", collection.count_documents({}))
        print("Progression enregistrée :", CHECKPOINT_FILE)

        if stop:
            print("Statut : LIMITE DE TEST ATTEINTE")
            print("Tu peux relancer la commande pour tester la reprise.")
        else:
            print("Statut : FICHIERS PARCOURUS")

        print("\nAucun import complet n'a été lancé.")

    finally:
        client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Import MongoDB reprenable en mode test."
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=1000,
        help="Nombre maximum de lignes à traiter par exécution.",
    )

    args = parser.parse_args()

    if args.limit < 1 or args.limit > MAX_TEST_LIMIT:
        parser.error("La limite doit être comprise entre 1 et 10000.")

    run_import(args.limit)