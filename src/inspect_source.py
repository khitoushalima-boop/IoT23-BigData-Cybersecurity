import os
import glob

SRC_DIR = r"C:\Users\PC\Downloads\iot_23_datasets_small\opt\Malware-Project\BigDataset\IoTScenarios"

problem_files = [
    "CTU-IoT-Malware-Capture-44-1",
    "CTU-IoT-Malware-Capture-48-1",
    "CTU-IoT-Malware-Capture-49-1",
    "CTU-IoT-Malware-Capture-52-1",
    "CTU-IoT-Malware-Capture-60-1",
    "CTU-IoT-Malware-Capture-7-1",
    "CTU-IoT-Malware-Capture-8-1",
    "CTU-IoT-Malware-Capture-9-1",
]

for name in problem_files:
    paths = glob.glob(
        os.path.join(SRC_DIR, "**", name, "**", "conn.log.labeled"),
        recursive=True
    )

    if not paths:
        print("Fichier introuvable :", name)
        continue

    print("\n" + "=" * 60)
    print(name)

    with open(paths[0], "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("#separator"):
                print("Séparateur :", repr(line.rstrip("\r\n")))
            elif line.startswith("#fields"):
                print("Nombre de champs :", len(line.rstrip("\r\n").split("\t")) - 1)
                print("Champs :", repr(line.rstrip("\r\n").split("\t")[1:]))
            elif not line.startswith("#") and line.strip():
                print("Nombre de tabulations :", line.count("\t"))
                print("Première ligne de données :", repr(line[:500]))
                break
