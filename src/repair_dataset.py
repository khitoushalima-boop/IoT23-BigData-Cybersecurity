import os
import glob
import csv
import gzip

SRC_DIR = r"C:\Users\PC\Downloads\iot_23_datasets_small\opt\Malware-Project\BigDataset\IoTScenarios"
OUT_DIR = r"dataset\csv"

FIELDS = [
    "ts", "uid", "id.orig_h", "id.orig_p",
    "id.resp_h", "id.resp_p", "proto", "service",
    "duration", "orig_bytes", "resp_bytes", "conn_state",
    "local_orig", "local_resp", "missed_bytes", "history",
    "orig_pkts", "orig_ip_bytes", "resp_pkts",
    "resp_ip_bytes", "tunnel_parents", "label",
    "detailed-label"
]

PROBLEM_FILES = [
    "CTU-IoT-Malware-Capture-44-1",
    "CTU-IoT-Malware-Capture-48-1",
    "CTU-IoT-Malware-Capture-49-1",
    "CTU-IoT-Malware-Capture-52-1",
    "CTU-IoT-Malware-Capture-60-1",
    "CTU-IoT-Malware-Capture-7-1",
    "CTU-IoT-Malware-Capture-8-1",
    "CTU-IoT-Malware-Capture-9-1"
]

for i, name in enumerate(PROBLEM_FILES, 1):
    print(f"\nRéparation {i}/8 : {name}", flush=True)

    matches = glob.glob(
        os.path.join(SRC_DIR, "**", name, "**", "conn.log.labeled"),
        recursive=True
    )

    if not matches:
        print("ERREUR : fichier original introuvable.")
        continue

    source = matches[0]
    output = os.path.join(OUT_DIR, name + ".csv.gz")
    temporary = output + ".repair.tmp"

    count = 0

    try:
        with open(source, "r", encoding="utf-8",
                  errors="replace") as fin, \
             gzip.open(temporary, "wt", newline="",
                       encoding="utf-8", compresslevel=1) as fout:

            writer = csv.writer(fout)
            writer.writerow(FIELDS + ["capture"])

            for line in fin:
                if line.startswith("#") or not line.strip():
                    continue

                parts = line.rstrip("\r\n").split("\t")

                if len(parts) == 21:
                    last_fields = parts[20].split(maxsplit=2)
                    parts = parts[:20] + last_fields

                if len(parts) < 23:
                    parts += [""] * (23 - len(parts))

                if len(parts) != 23:
                    raise ValueError(
                        f"Ligne {count + 1}: {len(parts)} champs"
                    )

                writer.writerow(parts + [name])
                count += 1

                if count % 1_000_000 == 0:
                    print(f"   {count:,} lignes...", flush=True)

        os.replace(temporary, output)
        print(f"OK : {count:,} lignes réparées.", flush=True)

    except Exception as e:
        if os.path.exists(temporary):
            os.remove(temporary)
        print("ERREUR :", e)
        break

print("\nRéparation terminée.")
