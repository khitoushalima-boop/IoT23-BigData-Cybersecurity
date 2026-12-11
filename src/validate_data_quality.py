
import json
from collections import Counter
from datetime import datetime

from src.config import REPORTS_DIR
from src.data_reader import discover_files, iter_file_rows


NUMERIC_COLUMNS = [
    "ts",
    "id.orig_p",
    "id.resp_p",
    "duration",
    "orig_bytes",
    "resp_bytes",
    "missed_bytes",
    "orig_pkts",
    "orig_ip_bytes",
    "resp_pkts",
    "resp_ip_bytes",
]

MISSING_VALUES = {"", "-", "na", "nan", "none", "null"}


def is_missing(value):
    return value is None or str(value).strip().lower() in MISSING_VALUES


def validate_file(file_path, sample_limit=1000):
    missing_counts = Counter()
    invalid_numeric = Counter()
    labels = Counter()
    protocols = Counter()
    sampled_rows = 0

    for row in iter_file_rows(file_path, limit=sample_limit):
        sampled_rows += 1

        for column in NUMERIC_COLUMNS:
            value = row.get(column)

            if is_missing(value):
                missing_counts[column] += 1
                continue

            try:
                float(str(value).strip())
            except (ValueError, TypeError):
                invalid_numeric[column] += 1

        label = str(row.get("label", "")).strip()
        protocol = str(row.get("proto", "")).strip().lower()

        if label:
            labels[label] += 1

        if protocol:
            protocols[protocol] += 1

    return {
        "file": file_path.name,
        "sampled_rows": sampled_rows,
        "missing_values": dict(missing_counts),
        "invalid_numeric_values": dict(invalid_numeric),
        "labels": dict(labels),
        "protocols": dict(protocols),
    }


def main():
    files = discover_files()
    results = []

    print("=" * 65)
    print("CONTROLE DE QUALITE DES DONNEES IOT-23")
    print("=" * 65)

    for index, file_path in enumerate(files, start=1):
        print(f"\n[{index}/{len(files)}] {file_path.name}")

        result = validate_file(file_path)
        results.append(result)

        print("Lignes examinees :", result["sampled_rows"])
        print("Valeurs manquantes :", sum(result["missing_values"].values()))
        print("Valeurs numeriques invalides :",
              sum(result["invalid_numeric_values"].values()))
        print("Labels :", result["labels"])
        print("Protocoles :", result["protocols"])

    report = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "files_examined": len(results),
        "sample_limit_per_file": 1000,
        "total_sampled_rows": sum(r["sampled_rows"] for r in results),
        "results": results,
    }

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    output_file = REPORTS_DIR / "data_quality_report.json"

    with output_file.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 65)
    print("RESUME")
    print("=" * 65)
    print("Fichiers examines :", len(results))
    print("Total des lignes echantillonnees :",
          report["total_sampled_rows"])
    print("Rapport enregistre :", output_file)


if __name__ == "__main__":
    main()
