import os
import glob
import gzip
import csv

SRC_DIR = r"C:\Users\PC\Downloads\iot_23_datasets_small\opt\Malware-Project\BigDataset\IoTScenarios"
OUT_DIR = r"dataset\csv"

for gz_path in sorted(glob.glob(os.path.join(OUT_DIR, "*.csv.gz"))):
    name = os.path.basename(gz_path).replace(".csv.gz", "")

    with gzip.open(gz_path, "rt", encoding="utf-8",
                   errors="replace", newline="") as f:
        reader = csv.reader(f)
        header = next(reader, [])
        sample = next(reader, [])

    if len(header) != 24 or len(sample) != 24:
        print("\n" + "=" * 60)
        print("CAPTURE :", name)
        print("Colonnes CSV :", len(header))
        print("Colonnes ligne exemple :", len(sample))
        print("En-tête actuel :", header)

        source_files = glob.glob(
            os.path.join(SRC_DIR, "**", name, "**", "conn.log.labeled"),
            recursive=True
        )

        if source_files:
            with open(source_files[0], "r", encoding="utf-8",
                      errors="replace") as source:
                for line in source:
                    if line.startswith("#fields"):
                        print("Champs originaux :", line.strip())
                        break
