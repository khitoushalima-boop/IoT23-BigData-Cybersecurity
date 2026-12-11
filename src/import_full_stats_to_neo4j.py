
import json
import os
from pathlib import Path
from neo4j import GraphDatabase

# =====================================================
# CONFIGURATION
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent
REPORT_FILE = BASE_DIR / "reports" / "full_dataset_metrics.json"

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

if not NEO4J_PASSWORD:
    raise RuntimeError(
        "NEO4J_PASSWORD absent. Configure la variable dans CMD."
    )

# =====================================================
# LECTURE DU RAPPORT
# =====================================================

with REPORT_FILE.open("r", encoding="utf-8") as file:
    data = json.load(file)

captures = data["captures"]
global_traffic = data["global_traffic"]

dataset_record = {
    "name": data["dataset"],
    "files_processed": data["files_processed"],
    "total_rows": data["total_rows"],
    "total_bytes": global_traffic["total_bytes"],
    "total_packets": global_traffic["total_packets"],
    "labels": [
        f"{name}: {count}"
        for name, count in data["labels_normalized"].items()
    ],
    "protocols": [
        f"{name}: {count}"
        for name, count in data["protocols"].items()
    ]
}

capture_records = []

for name, stats in captures.items():
    capture_records.append({
        "name": name,
        "rows": stats["rows"],
        "malicious": stats["malicious"],
        "benign": stats["benign"],
        "other_labels": stats["other_labels"],
        "orig_bytes": stats["orig_bytes"],
        "resp_bytes": stats["resp_bytes"],
        "total_bytes": stats["orig_bytes"] + stats["resp_bytes"],
        "orig_packets": stats["orig_packets"],
        "resp_packets": stats["resp_packets"],
        "total_packets": stats["orig_packets"] + stats["resp_packets"]
    })

print("Rapport charge :", REPORT_FILE)
print("Nombre de captures :", len(capture_records))
print("Nombre total de lignes :", data["total_rows"])

# =====================================================
# IMPORTATION NEO4J
# =====================================================

driver = GraphDatabase.driver(
    NEO4J_URI,
    auth=(NEO4J_USER, NEO4J_PASSWORD)
)

try:
    driver.verify_connectivity()
    print("Connexion Neo4j reussie.")

    with driver.session() as session:

        session.run("""
            CREATE CONSTRAINT dataset_name_unique IF NOT EXISTS
            FOR (d:Dataset)
            REQUIRE d.name IS UNIQUE
        """).consume()

        session.run("""
            CREATE CONSTRAINT capture_name_unique IF NOT EXISTS
            FOR (c:Capture)
            REQUIRE c.name IS UNIQUE
        """).consume()

        session.run("""
            MERGE (d:Dataset {name: $name})
            SET d.files_processed = $files_processed,
                d.total_rows = $total_rows,
                d.total_bytes = $total_bytes,
                d.total_packets = $total_packets,
                d.labels = $labels,
                d.protocols = $protocols
        """, **dataset_record).consume()

        result = session.run("""
            MATCH (d:Dataset {name: $dataset_name})
            UNWIND $captures AS item
            MERGE (c:Capture {name: item.name})
            SET c.rows = item.rows,
                c.malicious = item.malicious,
                c.benign = item.benign,
                c.other_labels = item.other_labels,
                c.orig_bytes = item.orig_bytes,
                c.resp_bytes = item.resp_bytes,
                c.total_bytes = item.total_bytes,
                c.orig_packets = item.orig_packets,
                c.resp_packets = item.resp_packets,
                c.total_packets = item.total_packets
            MERGE (d)-[:HAS_CAPTURE]->(c)
            RETURN count(c) AS imported
        """,
            dataset_name=data["dataset"],
            captures=capture_records
        )

        print("Captures importees :", result.single()["imported"])

        result = session.run("""
            MATCH (d:Dataset {name: 'IoT-23'})
            OPTIONAL MATCH (d)-[:HAS_CAPTURE]->(c:Capture)
            RETURN d.name AS dataset,
                   d.total_rows AS rows,
                   count(c) AS captures,
                   d.total_bytes AS bytes,
                   d.total_packets AS packets
        """)

        record = result.single()

        print("\n========== VERIFICATION ==========")
        print("Dataset :", record["dataset"])
        print("Lignes :", record["rows"])
        print("Captures :", record["captures"])
        print("Octets :", record["bytes"])
        print("Paquets :", record["packets"])
        print("==================================")

finally:
    driver.close()

print("\nImportation terminee.")
