
from pymongo import MongoClient
from neo4j import GraphDatabase
from collections import defaultdict
import os

# Connexions
MONGO_URI = "mongodb://localhost:27017"
MONGO_DB = "IoT23_BigData"
MONGO_COLLECTION = "network_traffic_sample"

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "MonMotDePasse123"

BATCH_SIZE = 1000

def main():
    mongo = MongoClient(MONGO_URI)
    collection = mongo[MONGO_DB][MONGO_COLLECTION]

    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USER, NEO4J_PASSWORD)
    )

    driver.verify_connectivity()
    print("Connexion MongoDB et Neo4j réussie.")

    # Création des contraintes et index
    with driver.session() as session:
        session.run("""
            CREATE CONSTRAINT device_ip IF NOT EXISTS
            FOR (d:Device)
            REQUIRE d.ip IS UNIQUE
        """)
        session.run("""
            CREATE INDEX communication_capture IF NOT EXISTS
            FOR ()-[r:COMMUNICATED_WITH]-()
            ON (r.capture)
        """)

    # Agrégation des communications
    groups = defaultdict(lambda: {
        "count": 0,
        "bytes": 0,
        "protocols": set(),
        "labels": set()
    })

    cursor = collection.find(
        {},
        {
            "id.orig_h": 1,
            "id.resp_h": 1,
            "proto": 1,
            "orig_bytes": 1,
            "resp_bytes": 1,
            "label": 1,
            "capture": 1
        }
    )

    total = 0

    for doc in cursor:
        data = doc.get("id", {})
        source = data.get("orig_h")
        destination = data.get("resp_h")

        if not source or not destination:
            continue

        capture = doc.get("capture", "unknown")
        key = (source, destination, capture)

        item = groups[key]
        item["count"] += 1
        item["bytes"] += (
            (doc.get("orig_bytes") or 0)
            + (doc.get("resp_bytes") or 0)
        )

        item["protocols"].add(
            str(doc.get("proto", "unknown")).lower()
        )
        item["labels"].add(
            str(doc.get("label", "unknown")).lower()
        )

        total += 1

        if total % 10000 == 0:
            print(f"Documents traités : {total}")

    print(f"Total traité : {total}")
    print(f"Groupes de communications : {len(groups)}")

    # Préparation des relations
    records = []

    for (source, destination, capture), item in groups.items():
        records.append({
            "source": source,
            "destination": destination,
            "capture": capture,
            "count": item["count"],
            "total_bytes": item["bytes"],
            "protocols": sorted(item["protocols"]),
            "labels": sorted(item["labels"])
        })

    # Importation dans Neo4j par lots
    query = """
    UNWIND $rows AS row
    MERGE (source:Device {ip: row.source})
    MERGE (destination:Device {ip: row.destination})
    MERGE (source)-[r:COMMUNICATED_WITH {
        capture: row.capture
    }]->(destination)
    SET r.connection_count = row.count,
        r.total_bytes = row.total_bytes,
        r.protocols = row.protocols,
        r.labels = row.labels
    """

    with driver.session() as session:
        for start in range(0, len(records), BATCH_SIZE):
            batch = records[start:start + BATCH_SIZE]
            session.execute_write(
                lambda tx: tx.run(query, rows=batch).consume()
            )
            print(
                f"Importé : {min(start + BATCH_SIZE, len(records))}"
                f" / {len(records)}"
            )

        result = session.run("""
            MATCH (d:Device)
            RETURN count(d) AS devices
        """)
        print("Nombre de Devices :", result.single()["devices"])

        result = session.run("""
            MATCH ()-[r:COMMUNICATED_WITH]->()
            RETURN count(r) AS communications
        """)
        print("Nombre de relations :", result.single()["communications"])

    driver.close()
    mongo.close()
    print("Importation terminée avec succès.")

if __name__ == "__main__":
    main()
