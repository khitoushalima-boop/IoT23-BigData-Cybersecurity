
import csv
import gzip
import glob
import json
from pathlib import Path
from collections import Counter, defaultdict

DATA_DIR = Path("dataset/cleaned")
OUTPUT_DIR = Path("reports")
OUTPUT_DIR.mkdir(exist_ok=True)

files = sorted(glob.glob(str(DATA_DIR / "*.csv.gz")))

if len(files) != 23:
    raise RuntimeError(f"23 fichiers attendus, {len(files)} trouvés.")

def to_int(value):
    try:
        return int(value)
    except (ValueError, TypeError):
        return 0

total_rows = 0
total_orig_bytes = 0
total_resp_bytes = 0
total_orig_packets = 0
total_resp_packets = 0

labels = Counter()
protocols = Counter()
services = Counter()
states = Counter()

captures = defaultdict(lambda: {
    "rows": 0,
    "malicious": 0,
    "benign": 0,
    "other_labels": 0,
    "orig_bytes": 0,
    "resp_bytes": 0,
    "orig_packets": 0,
    "resp_packets": 0
})

print("DEBUT DU TRAITEMENT DES 23 CAPTURES", flush=True)

for index, file_path in enumerate(files, 1):
    print(f"\n[{index}/23] {Path(file_path).name}", flush=True)

    with gzip.open(
        file_path, "rt",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        reader = csv.DictReader(f)

        for row in reader:
            total_rows += 1

            capture = (
                row.get("capture") or Path(file_path).stem
            ).strip()

            label = (row.get("label") or "unknown").strip().lower()
            proto = (row.get("proto") or "unknown").strip().lower()
            service = (row.get("service") or "unknown").strip().lower()
            state = (row.get("conn_state") or "unknown").strip()

            orig_bytes = to_int(row.get("orig_bytes"))
            resp_bytes = to_int(row.get("resp_bytes"))
            orig_packets = to_int(row.get("orig_pkts"))
            resp_packets = to_int(row.get("resp_pkts"))

            labels[label] += 1
            protocols[proto] += 1
            services[service] += 1
            states[state] += 1

            c = captures[capture]
            c["rows"] += 1
            c["orig_bytes"] += orig_bytes
            c["resp_bytes"] += resp_bytes
            c["orig_packets"] += orig_packets
            c["resp_packets"] += resp_packets

            if label == "malicious":
                c["malicious"] += 1
            elif label == "benign":
                c["benign"] += 1
            else:
                c["other_labels"] += 1

            total_orig_bytes += orig_bytes
            total_resp_bytes += resp_bytes
            total_orig_packets += orig_packets
            total_resp_packets += resp_packets

    print("  Capture terminee", flush=True)

report = {
    "dataset": "IoT-23",
    "files_processed": len(files),
    "total_rows": total_rows,
    "labels_normalized": dict(labels.most_common()),
    "protocols": dict(protocols.most_common()),
    "services": dict(services.most_common()),
    "connection_states": dict(states.most_common()),
    "global_traffic": {
        "orig_bytes": total_orig_bytes,
        "resp_bytes": total_resp_bytes,
        "total_bytes": total_orig_bytes + total_resp_bytes,
        "orig_packets": total_orig_packets,
        "resp_packets": total_resp_packets,
        "total_packets": total_orig_packets + total_resp_packets
    },
    "captures": dict(captures)
}

output = OUTPUT_DIR / "full_dataset_metrics.json"

with open(output, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)

print("\n========== RESULTATS ==========")
print("Total lignes :", f"{total_rows:,}")
print("Labels :", dict(labels))
print("Protocoles :", dict(protocols))
print("Total octets :", f"{total_orig_bytes + total_resp_bytes:,}")
print("Total paquets :", f"{total_orig_packets + total_resp_packets:,}")
print("Rapport :", output)
print("Traitement termine.")
