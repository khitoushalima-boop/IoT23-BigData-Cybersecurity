import os
import csv
import glob
import gzip
import shutil

SRC_DIR = r"C:\Users\PC\Downloads\iot_23_datasets_small\opt\Malware-Project\BigDataset\IoTScenarios"
OUT_DIR = r"dataset\csv"

os.makedirs(OUT_DIR, exist_ok=True)

FIELDS = [
    "ts", "uid", "id.orig_h", "id.orig_p", "id.resp_h", "id.resp_p",
    "proto", "service", "duration", "orig_bytes", "resp_bytes",
    "conn_state", "local_orig", "local_resp", "missed_bytes",
    "history", "orig_pkts", "orig_ip_bytes", "resp_pkts",
    "resp_ip_bytes", "tunnel_parents", "label", "detailed-label"
]

def capture_name(path):
    for part in os.path.normpath(path).split(os.sep):
        if part.startswith("CTU-"):
            return part
    return os.path.basename(os.path.dirname(os.path.dirname(path)))

def compress_existing_csv(csv_path):
    gz_path = csv_path + ".gz"
    tmp_path = gz_path + ".tmp"

    if os.path.exists(gz_path):
        print("   CSV compressé déjà présent.")
        return

    print(f"   Compression : {os.path.basename(csv_path)}", flush=True)

    try:
        with open(csv_path, "rb") as fin:
            with gzip.open(tmp_path, "wb", compresslevel=1) as fout:
                shutil.copyfileobj(fin, fout, length=1024 * 1024)

        os.replace(tmp_path, gz_path)
        os.remove(csv_path)

        print(f"   Compression terminée : {os.path.basename(gz_path)}", flush=True)

    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise

def convert(path, out_path, name):
    n = 0
    tmp_path = out_path + ".tmp"

    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fin, \
             gzip.open(tmp_path, "wt", newline="", encoding="utf-8",
                       compresslevel=1) as fout:

            writer = csv.writer(fout)
            writer.writerow(FIELDS + ["capture"])

            for line in fin:
                if line.startswith("#"):
                    continue

                parts = line.rstrip("\r\n").split("\t")

                if len(parts) == 21:
                    parts = parts[:20] + parts[20].split()

                if len(parts) < 23:
                    parts += [""] * (23 - len(parts))

                writer.writerow(parts[:23] + [name])
                n += 1

                if n % 1_000_000 == 0:
                    print(f"   {n:,} lignes...", flush=True)

        os.replace(tmp_path, out_path)
        return n

    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise

# 1. Compresser les CSV déjà créés, du plus petit au plus grand.
existing = glob.glob(os.path.join(OUT_DIR, "*.csv"))
existing.sort(key=os.path.getsize)

print(f"CSV existants à compresser : {len(existing)}")

for i, csv_file in enumerate(existing, 1):
    print(f"\nCompression {i}/{len(existing)}", flush=True)
    compress_existing_csv(csv_file)

# 2. Trouver les 23 captures originales.
files = sorted(
    glob.glob(os.path.join(SRC_DIR, "**", "conn.log.labeled"), recursive=True)
)

print(f"\nCaptures originales trouvées : {len(files)}")

# 3. Convertir uniquement les captures sans CSV compressé.
for i, f in enumerate(files, 1):
    name = capture_name(f)
    out = os.path.join(OUT_DIR, f"{name}.csv.gz")

    if os.path.exists(out) and os.path.getsize(out) > 0:
        print(f"[{i}/{len(files)}] {name} déjà terminé, ignoré")
        continue

    print(f"\nConversion {i}/{len(files)} : {name}", flush=True)

    n = convert(f, out, name)

    print(f"Lignes : {n:,} -> {out}", flush=True)

print("\nToutes les conversions sont terminées.")
