
import argparse
from pymongo import MongoClient, UpdateOne

from src.config import (
    MONGO_URI,
    MONGO_DATABASE,
    MONGO_BATCH_SIZE,
)

from src.data_reader import iter_dataset_rows
from src.data_transformer import transform_record


# Collection réservée aux tests.
# Ne touche jamais à network_traffic_sample.
TEST_COLLECTION = "network_traffic_import_test"


def import_test(limit):
    client = MongoClient(
        MONGO_URI,
        serverSelectionTimeoutMS=5000
    )

    try:
        client.admin.command("ping")
        database = client[MONGO_DATABASE]
        collection = database[TEST_COLLECTION]

        print("=" * 65)
        print("TEST D'IMPORTATION MONGODB - IOT-23")
        print("=" * 65)
        print("Base :", MONGO_DATABASE)
        print("Collection :", TEST_COLLECTION)
        print("Limite :", limit)
        print("Taille des lots :", MONGO_BATCH_SIZE)

        operations = []
        processed = 0
        inserted = 0

        for record in iter_dataset_rows():
            document = transform_record(record)

            if "_id" not in document:
                raise ValueError(
                    "Document sans identifiant unique."
                )

            operations.append(
                UpdateOne(
                    {"_id": document["_id"]},
                    {"$setOnInsert": document},
                    upsert=True
                )
            )

            processed += 1

            if len(operations) >= MONGO_BATCH_SIZE:
                result = collection.bulk_write(
                    operations,
                    ordered=False
                )
                inserted += result.upserted_count
                operations.clear()

                print(
                    f"Lignes traitées : {processed:,} "
                    f"| Nouveaux documents : {inserted:,}"
                )

            if processed >= limit:
                break

        if operations:
            result = collection.bulk_write(
                operations,
                ordered=False
            )
            inserted += result.upserted_count

        total = collection.count_documents({})

        print("\n" + "=" * 65)
        print("RÉSULTAT DU TEST")
        print("=" * 65)
        print("Lignes traitées :", processed)
        print("Nouveaux documents :", inserted)
        print("Documents dans la collection :", total)

        if processed == limit:
            print("Statut : LIMITE DE TEST ATTEINTE")
        else:
            print("Statut : FIN DES DONNÉES DISPONIBLES")

        print("\nCollection sample :")
        print(
            database["network_traffic_sample"].count_documents({})
        )

        print("\nTest terminé. Aucun import complet effectué.")

    finally:
        client.close()


def main():
    parser = argparse.ArgumentParser(
        description="Importateur de test IoT-23 vers MongoDB"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=1000,
        help="Nombre maximal de lignes à tester"
    )

    args = parser.parse_args()

    if args.limit <= 0:
        parser.error("--limit doit être supérieur à zéro")

    if args.limit > 10000:
        parser.error(
            "Le test est limité à 10 000 lignes maximum."
        )

    import_test(args.limit)


if __name__ == "__main__":
    main()
