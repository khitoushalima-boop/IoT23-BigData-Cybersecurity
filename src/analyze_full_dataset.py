import csv
import gzip
import glob
import json
from pathlib import Path
from collections import Counter

DATA_DIR = Path("dataset/cleaned")
OUTPUT_DIR = Path("reports")
OUTPUT_DIR.mkdir(exist_ok=True)

files = sorted(glob.glob(str(DATA_DIR / "*.csv.gz")))

if len(files) != 23:
    raise RuntimeError(f"23 fichiers attendus, {len(files)} trouvés.")

total_rows = 0
labels = Counter()
protocols = Counter()
services = Counter()
states = Counter()
captures = Counter()

print("=" * 60)
print("ANALYSE COMPLETE DU DATASET IoT-23")
print("Nombre de fichiers :", len(files))
print("=" * 60)

for index, file_path in enumerate(files, 1):
    filename = Path(file_path).name
    print(f"\n[{index}/23] Analyse : {filename}", flush=True)

    file_rows = 0

    with gzip.open(
        file_path,
        "rt",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        reader = csv.DictReader(f)

        required = {
            "id.orig_h", "id.resp_h",
            "proto", "service", "conn_state",
            "label", "capture"
        }

        if not required.issubset(set(reader.fieldnames or [])):
            raise RuntimeError(
                f"Colonnes manquantes dans {filename}"
            )

        for row in reader:
            total_rows += 1
            file_rows += 1

            label = (row.get("label") or "UNKNOWN").strip()
            proto = (row.get("proto") or "UNKNOWN").strip()
            service = (row.get("service") or "UNKNOWN").strip()
            state = (row.get("conn_state") or "UNKNOWN").strip()
            capture = (row.get("capture") or filename).strip()

            labels[label] += 1
            protocols[proto] += 1
            services[service] += 1
            states[state] += 1
            captures[capture] += 1

            if file_rows % 1_000_000 == 0:
                print(
                    f"  {file_rows:,} lignes lues...",
                    flush=True
                )

    print(
        f"  Termine : {file_rows:,} lignes",
        flush=True
    )

report = {
    "dataset": "IoT-23",
    "files_processed": len(files),
    "total_rows": total_rows,
    "labels": dict(labels.most_common()),
    "protocols": dict(protocols.most_common()),
    "services": dict(services.most_common()),
    "connection_states": dict(states.most_common()),
    "captures": dict(captures.most_common())
}

output_file = OUTPUT_DIR / "full_dataset_report.json"

with open(output_file, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=4, ensure_ascii=False)

print("\n" + "=" * 60)
print("ANALYSE TERMINEE")
print("=" * 60)
print("Fichiers traites :", len(files))
print("Total des lignes :", f"{total_rows:,}")

print("\nLABELS :")
for name, count in labels.most_common():
    print(f"  {name}: {count:,}")

print("\nPROTOCOLES :")
for name, count in protocols.most_common():
    print(f"  {name}: {count:,}")

print("\nCAPTURES :")
for name, count in captures.most_common():
    print(f"  {name}: {count:,}")

print("\nRapport enregistre :", output_file)
