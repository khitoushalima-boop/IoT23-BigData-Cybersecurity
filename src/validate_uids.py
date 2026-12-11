
import gzip
import csv
import json
from pathlib import Path
from collections import Counter

from src.data_reader import discover_files

def main():
    results = []

    print("=" * 65)
    print("VALIDATION DES IDENTIFIANTS UID - IOT-23")
    print("=" * 65)

    for file_path in discover_files():
        total = 0
        missing_uid = 0
        duplicates = 0
        seen = set()

        print(f"\nAnalyse : {file_path.name}")

        with gzip.open(
            file_path,
            mode="rt",
            encoding="utf-8-sig",
            newline=""
        ) as f:
            reader = csv.DictReader(f)

            for row in reader:
                total += 1
                uid = (row.get("uid") or "").strip()

                if not uid:
                    missing_uid += 1
                    continue

                if uid in seen:
                    duplicates += 1
                else:
                    seen.add(uid)

                if total % 1_000_000 == 0:
                    print(f"  Lignes vérifiées : {total:,}")

        result = {
            "file": file_path.name,
            "total_rows": total,
            "missing_uid": missing_uid,
            "duplicate_uid": duplicates,
            "unique_uid": len(seen),
        }

        results.append(result)

        print("  Total :", total)
        print("  UID manquants :", missing_uid)
        print("  UID dupliqués :", duplicates)
        print("  UID uniques :", len(seen))

        del seen

    report = {
        "files_examined": len(results),
        "results": results,
        "total_rows": sum(x["total_rows"] for x in results),
        "total_missing_uid": sum(x["missing_uid"] for x in results),
        "total_duplicate_uid": sum(x["duplicate_uid"] for x in results),
    }

    output = Path("reports/uid_validation_report.json")
    output.parent.mkdir(exist_ok=True)
    output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print("\n" + "=" * 65)
    print("RAPPORT FINAL")
    print("=" * 65)
    print("Fichiers :", report["files_examined"])
    print("Lignes :", report["total_rows"])
    print("UID manquants :", report["total_missing_uid"])
    print("UID dupliqués :", report["total_duplicate_uid"])
    print("Rapport :", output.resolve())


if __name__ == "__main__":
    main()
