import os
import joblib
import pandas as pd

from pymongo import MongoClient
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

# 1. Connexion MongoDB
client = MongoClient("mongodb://localhost:27017/")
collection = client["IoT23_BigData"]["network_traffic_sample"]

print("Lecture des données MongoDB...")
data = pd.DataFrame(list(collection.find({}, {"_id": 0})))

# 2. Normalisation des labels
data["label"] = data["label"].astype(str).str.lower().str.strip()
data = data[data["label"].isin(["benign", "malicious"])].copy()

# 3. Sélection des caractéristiques
numeric_features = [
    "duration",
    "orig_bytes",
    "resp_bytes",
    "missed_bytes",
    "orig_pkts",
    "orig_ip_bytes",
    "resp_pkts",
    "resp_ip_bytes"
]

categorical_features = [
    "proto",
    "service",
    "conn_state",
    "history"
]

features = numeric_features + categorical_features

X = data[features].copy()
y = data["label"].map({
    "benign": 0,
    "malicious": 1
})

# 4. Prétraitement
numeric_transformer = Pipeline(steps=[
    ("imputer", SimpleImputer(strategy="median"))
])

categorical_transformer = Pipeline(steps=[
    ("imputer", SimpleImputer(strategy="most_frequent")),
    ("onehot", OneHotEncoder(handle_unknown="ignore"))
])

preprocessor = ColumnTransformer(transformers=[
    ("num", numeric_transformer, numeric_features),
    ("cat", categorical_transformer, categorical_features)
])

# 5. Séparation entraînement / test
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

print("Taille entraînement :", len(X_train))
print("Taille test :", len(X_test))

# 6. Modèle Random Forest
model = Pipeline(steps=[
    ("preprocessor", preprocessor),
    ("classifier", RandomForestClassifier(
        n_estimators=100,
        max_depth=20,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1
    ))
])

print("Entraînement du modèle...")
model.fit(X_train, y_train)

# 7. Évaluation
predictions = model.predict(X_test)

print("\n===== RESULTATS RANDOM FOREST =====")
print("Accuracy :", round(accuracy_score(y_test, predictions), 4))

print("\nRapport de classification :")
print(classification_report(
    y_test,
    predictions,
    target_names=["Benign", "Malicious"]
))

print("Matrice de confusion :")
print(confusion_matrix(y_test, predictions))

# 8. Sauvegarde du modèle
os.makedirs("models", exist_ok=True)

joblib.dump(model, "models/random_forest_iot23.joblib")

print("\nModèle sauvegardé dans models/random_forest_iot23.joblib")

client.close()
print("Traitement terminé avec succès.")
