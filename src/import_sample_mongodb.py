
import csv
import gzip
import random
from pathlib import Path

from pymongo import MongoClient, ASCENDING

# Configuration
DATA_DIR = Path("dataset/cleaned")
SAMPLE_SIZE = 5000
BATCH_SIZE = 1000
SEED = 42

DB_NAME = "IoT23_BigData"
COLLECTION_NAME = "network_traffic_sample"

NUMERIC_FLOAT = {"ts", "duration"}
NUMERIC_INT = {
    "id.orig_p", "id.resp_p", "orig_bytes", "resp_bytes",
    "missed_bytes", "orig_pkts", "orig_ip_bytes",
    "resp_pkts", "resp_ip_bytes"
}

def convert_value(field, value):
    value = value.strip()

    if value in ("", "-"):
        return None if field in NUMERIC_FLOAT | NUMERIC_INT else value

    try:
        if field in NUMERIC_FLOAT:
            return float(value)
        if field in NUMERIC_INT:
            return int(value)
    except ValueError:
        return None

    return value


def prepare_document(row, capture):
    doc = {}

    # Structure MongoDB imbriquée pour les adresses et ports
    doc["id"] = {
        "orig_h": row.get("id.orig_h", "-"),
        "orig_p": convert_value("id.orig_p", row.get("id.orig_p", "-")),
        "resp_h": row.get("id.resp_h", "-"),
        "resp_p": convert_value("id.resp_p", row.get("id.resp_p", "-"))
    }

    for field, value in row.items():
        if field.startswith("id."):
            continue
        if field is None:
            continue
        doc[field] = convert_value(field, value)

    doc["capture"] = capture
    return doc


def reservoir_sample(file_path, rng):
    reservoir = []
    total_rows = 0

    capture = file_path.name.removesuffix(".csv.gz")

    print(f"\nLecture : {capture}", flush=True)

    with gzip.open(file_path, "rt", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)

        for row in reader:
            total_rows += 1

            if len(reservoir) < SAMPLE_SIZE:
                reservoir.append(row)
            else:
                position = rng.randrange(total_rows)
                if position < SAMPLE_SIZE:
                    reservoir[position] = row

            if total_rows % 1_000_000 == 0:
                print(f"  {total_rows:,} lignes parcourues", flush=True)

    documents = [
        prepare_document(row, capture)
        for row in reservoir
    ]

    print(
        f"  Lignes parcourues : {total_rows:,} | "
        f"Échantillon : {len(documents):,}",
        flush=True
    )

    return documents


def main():
    files = sorted(DATA_DIR.glob("*.csv.gz"))

    if len(files) != 23:
        raise RuntimeError(
            f"23 fichiers attendus, {len(files)} trouvés."
        )

    client = MongoClient(
        "mongodb://127.0.0.1:27017",
        serverSelectionTimeoutMS=5000
    )
    client.admin.command("ping")

    collection = client[DB_NAME][COLLECTION_NAME]

    if collection.count_documents({}) != 0:
        raise RuntimeError(
            f"La collection {COLLECTION_NAME} n'est pas vide. "
            "Importation annulée pour éviter les doublons."
        )

    rng = random.Random(SEED)
    total_imported = 0

    try:
        for index, file_path in enumerate(files, 1):
            print(f"\n========== Capture {index}/23 ==========")

            documents = reservoir_sample(file_path, rng)

            for start in range(0, len(documents), BATCH_SIZE):
                batch = documents[start:start + BATCH_SIZE]
                if batch:
                    collection.insert_many(batch, ordered=False)

            total_imported += len(documents)
            print(
                f"Importés jusqu'ici : {total_imported:,}",
                flush=True
            )

        collection.create_index([("capture", ASCENDING)])
        collection.create_index([("label", ASCENDING)])
        collection.create_index([("id.orig_h", ASCENDING)])
        collection.create_index([("id.resp_h", ASCENDING)])

        print("\n========== IMPORTATION TERMINÉE ==========")
        print("Nombre total importé :", collection.count_documents({}))
        print("Nombre de captures :", collection.distinct("capture").__len__())

    finally:
        client.close()


if __name__ == "__main__":
    main()
