
from pymongo import MongoClient
import redis
from datetime import datetime, timezone

# Connexion MongoDB
mongo = MongoClient("mongodb://localhost:27017")
db = mongo["IoT23_BigData"]
collection = db["network_traffic_sample"]

# Connexion Redis
r = redis.Redis(
    host="localhost",
    port=6379,
    decode_responses=True
)

try:
    r.ping()
    print("Connexion MongoDB et Redis réussie.")

    # Réinitialiser uniquement les statistiques de ce projet
    r.delete("iot23:stats")
    r.delete("iot23:captures")
    r.delete("iot23:protocols")

    # Statistiques globales par label
    labels = list(collection.aggregate([
        {
            "$group": {
                "_id": {"$toLower": "$label"},
                "count": {"$sum": 1}
            }
        }
    ]))

    total = collection.count_documents({})

    stats = {
        "total_connections": total,
        "benign": 0,
        "malicious": 0
    }

    for item in labels:
        label = item["_id"]
        if label in ("benign", "malicious"):
            stats[label] = item["count"]

    # Statistiques par capture et label
    captures = collection.aggregate([
        {
            "$group": {
                "_id": {
                    "capture": "$capture",
                    "label": {"$toLower": "$label"}
                },
                "count": {"$sum": 1}
            }
        }
    ])

    capture_stats = {}

    for item in captures:
        capture = item["_id"]["capture"] or "unknown"
        label = item["_id"]["label"] or "unknown"

        capture_stats.setdefault(capture, {})
        capture_stats[capture][label] = item["count"]

    # Statistiques par protocole
    protocols = collection.aggregate([
        {
            "$group": {
                "_id": {"$toLower": "$proto"},
                "count": {"$sum": 1}
            }
        }
    ])

    protocol_stats = {}

    for item in protocols:
        protocol = item["_id"] or "unknown"
        protocol_stats[protocol] = item["count"]

    # Enregistrement dans Redis
    r.hset(
        "iot23:stats",
        mapping={
            key: str(value)
            for key, value in stats.items()
        }
    )

    for capture, values in capture_stats.items():
        r.hset(
            f"iot23:captures:{capture}",
            mapping={
                key: str(value)
                for key, value in values.items()
            }
        )

    r.hset(
        "iot23:protocols",
        mapping={
            key: str(value)
            for key, value in protocol_stats.items()
        }
    )

    r.set(
        "iot23:last_update",
        datetime.now(timezone.utc).isoformat()
    )

    # Affichage des résultats
    print("\n===== STATISTIQUES GLOBALES =====")
    for key, value in stats.items():
        print(f"{key}: {value}")

    print("\nNombre de captures :", len(capture_stats))
    print("Nombre de protocoles :", len(protocol_stats))

    print("\n===== STATISTIQUES ENREGISTRÉES DANS REDIS =====")
    print("Globales :", r.hgetall("iot23:stats"))
    print("Protocoles :", r.hgetall("iot23:protocols"))

    print("\nImportation des statistiques terminée avec succès.")

except Exception as e:
    print("Erreur :", e)

finally:
    mongo.close()
    r.close()
