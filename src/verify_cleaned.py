
import os
import glob
import gzip
import csv

DATA_DIR = "dataset/cleaned"

EXPECTED_COLUMNS = [
    "ts", "uid", "id.orig_h", "id.orig_p",
    "id.resp_h", "id.resp_p", "proto", "service",
    "duration", "orig_bytes", "resp_bytes", "conn_state",
    "local_orig", "local_resp", "missed_bytes", "history",
    "orig_pkts", "orig_ip_bytes", "resp_pkts",
    "resp_ip_bytes", "tunnel_parents", "label",
    "detailed-label", "capture"
]

files = sorted(glob.glob(os.path.join(DATA_DIR, "*.csv.gz")))

print("Nombre de fichiers :", len(files))
print("-" * 60)

for i, path in enumerate(files, 1):
    try:
        with gzip.open(path, "rt", encoding="utf-8",
                       errors="replace", newline="") as f:
            reader = csv.reader(f)
            header = next(reader, [])

            samples = [next(reader, None) for _ in range(5)]

        valid_header = header == EXPECTED_COLUMNS
        valid_rows = all(
            row is None or len(row) == 24
            for row in samples
        )

        status = "OK" if valid_header and valid_rows else "ERREUR"

        print(f"{i:02}/{len(files)} - {os.path.basename(path)} : {status}")

        if not valid_header:
            print("   Nombre de colonnes :", len(header))
            print("   En-tête incorrect.")

        if not valid_rows:
            print("   Erreur dans les lignes échantillonnées.")

    except Exception as e:
        print(f"{os.path.basename(path)} : ERREUR - {e}")

print("-" * 60)
print("Vérification terminée.")
