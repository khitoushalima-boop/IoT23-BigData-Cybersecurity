
import os
import joblib
import pandas as pd
import matplotlib.pyplot as plt

from pymongo import MongoClient
from sklearn.metrics import (
    confusion_matrix,
    ConfusionMatrixDisplay,
    classification_report
)

# 1. Charger le modèle
print("Chargement du modèle Random Forest...")
model = joblib.load("models/random_forest_iot23.joblib")

# 2. Relire les données MongoDB
print("Lecture des données...")
client = MongoClient("mongodb://localhost:27017/")
collection = client["IoT23_BigData"]["network_traffic_sample"]

data = pd.DataFrame(list(collection.find({}, {"_id": 0})))
client.close()

# 3. Préparer les données comme lors de l'entraînement
data["label"] = data["label"].astype(str).str.lower().str.strip()
data = data[data["label"].isin(["benign", "malicious"])].copy()

numeric_features = [
    "duration", "orig_bytes", "resp_bytes", "missed_bytes",
    "orig_pkts", "orig_ip_bytes", "resp_pkts", "resp_ip_bytes"
]

categorical_features = [
    "proto", "service", "conn_state", "history"
]

features = numeric_features + categorical_features

X = data[features]
y = data["label"].map({"benign": 0, "malicious": 1})

# 4. Reproduire la séparation utilisée à l'entraînement
from sklearn.model_selection import train_test_split

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, random_state=42, stratify=y
)

# 5. Prédictions
print("Calcul des prédictions...")
predictions = model.predict(X_test)

os.makedirs("reports", exist_ok=True)

# 6. Graphique 1 : matrice de confusion
cm = confusion_matrix(y_test, predictions)

display = ConfusionMatrixDisplay(
    confusion_matrix=cm,
    display_labels=["Benign", "Malicious"]
)

display.plot(values_format="d")
plt.title("Random Forest - Matrice de confusion")
plt.tight_layout()
plt.savefig("reports/confusion_matrix.png", dpi=300)
plt.close()

# 7. Graphique 2 : métriques par classe
report = classification_report(
    y_test,
    predictions,
    target_names=["Benign", "Malicious"],
    output_dict=True
)

metrics = pd.DataFrame({
    "Precision": [
        report["Benign"]["precision"],
        report["Malicious"]["precision"]
    ],
    "Recall": [
        report["Benign"]["recall"],
        report["Malicious"]["recall"]
    ],
    "F1-score": [
        report["Benign"]["f1-score"],
        report["Malicious"]["f1-score"]
    ]
}, index=["Benign", "Malicious"])

metrics.plot(kind="bar", ylim=(0, 1), figsize=(8, 5))
plt.title("Random Forest - Métriques de classification")
plt.ylabel("Score")
plt.xticks(rotation=0)
plt.tight_layout()
plt.savefig("reports/classification_metrics.png", dpi=300)
plt.close()

# 8. Graphique 3 : importance des caractéristiques
preprocessor = model.named_steps["preprocessor"]
classifier = model.named_steps["classifier"]

feature_names = preprocessor.get_feature_names_out()
importances = classifier.feature_importances_

importance_df = pd.DataFrame({
    "Feature": feature_names,
    "Importance": importances
}).sort_values("Importance", ascending=False).head(15)

importance_df = importance_df.sort_values("Importance")

plt.figure(figsize=(10, 6))
plt.barh(importance_df["Feature"], importance_df["Importance"])
plt.title("Random Forest - Top 15 caractéristiques importantes")
plt.xlabel("Importance")
plt.tight_layout()
plt.savefig("reports/feature_importance.png", dpi=300)
plt.close()

print("\n===== RAPPORTS GENERES =====")
print("reports/confusion_matrix.png")
print("reports/classification_metrics.png")
print("reports/feature_importance.png")

print("\nTop 15 caractéristiques :")
print(importance_df.sort_values("Importance", ascending=False).to_string(index=False))

print("\nGénération terminée avec succès.")
