import os
import json
import math
from pathlib import Path
from datetime import datetime

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import joblib
import redis
from pymongo import MongoClient
from neo4j import GraphDatabase


# ============================================================
# IoT-23 BIG DATA ANALYTICS PLATFORM
# MongoDB | Neo4j | Redis | Data Quality | ML | Performance
# ============================================================

st.set_page_config(
    page_title="IoT-23 | Big Data Analytics",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "reports"
MODEL_PATH = BASE_DIR / "models" / "random_forest_iot23.joblib"
FULL_STATS_PATH = REPORTS_DIR / "full_dataset_metrics.json"

MONGO_URI = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017/")
MONGO_DB = os.getenv("MONGO_DB", "IoT23_BigData")
MONGO_COLLECTION = os.getenv("MONGO_COLLECTION", "network_traffic_sample")

# Neo4j is currently configured in recovery mode without authentication.
# Set NEO4J_PASSWORD in the environment when authentication is re-enabled.
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://127.0.0.1:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "")

REDIS_HOST = os.getenv("REDIS_HOST", "127.0.0.1")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))

BATCH_SIZE = 2000
EXPECTED_FULL_ROWS = 325_309_946

FEATURES = [
    "duration", "orig_bytes", "resp_bytes", "missed_bytes",
    "orig_pkts", "orig_ip_bytes", "resp_pkts", "resp_ip_bytes",
    "proto", "service", "conn_state", "history",
]
CATEGORICAL_FEATURES = {"proto", "service", "conn_state", "history"}


# ----------------------------- THEME -----------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #f4f7fb; }
[data-testid="stHeader"] { background: rgba(244,247,251,.92); }
[data-testid="stSidebar"] { background: linear-gradient(180deg,#10243d 0%,#173b5e 100%); }
[data-testid="stSidebar"] * { color: #eef5ff !important; }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color:#c7d7e8 !important; }
.block-container { padding-top: 1.6rem; padding-bottom: 2rem; max-width: 1500px; }
.hero {
  background: linear-gradient(115deg,#10243d 0%,#1d5279 58%,#287e91 100%);
  padding: 1.7rem 2rem; border-radius: 18px; color: white; margin-bottom: 1.2rem;
  box-shadow: 0 10px 30px rgba(16,36,61,.15);
}
.hero h1 { color:white; font-size:2rem; font-weight:800; margin:0; }
.hero p { color:#d7e8f4; margin:.4rem 0 0 0; font-size:1rem; }
.eyebrow { color:#9bd6df; font-size:.75rem; font-weight:700; letter-spacing:.14em; text-transform:uppercase; }
.section-head { color:#163653; font-size:1.25rem; font-weight:800; margin:.5rem 0 .2rem 0; }
.muted { color:#6b7d90; font-size:.9rem; }
div[data-testid="stMetric"] {
  background:white; border:1px solid #e5ebf2; padding:16px 18px;
  border-radius:14px; box-shadow:0 3px 12px rgba(18,45,70,.04);
}
div[data-testid="stMetricLabel"] { color:#62758a; }
div[data-testid="stMetricValue"] { color:#173c5a; }
.stTabs [data-baseweb="tab-list"] { gap:8px; }
.stTabs [data-baseweb="tab"] { background:#eaf0f6; border-radius:9px 9px 0 0; padding:9px 16px; }
div[data-testid="stAlert"] { border-radius:12px; }
hr { border-color:#e3eaf1; }
.footer { text-align:center; color:#7b8da0; font-size:.78rem; padding:1.4rem 0 .5rem 0; }
</style>
""", unsafe_allow_html=True)


# ----------------------------- HELPERS -----------------------------

def safe_int(value, default=0):
    try:
        return default if value is None else int(float(value))
    except (ValueError, TypeError, OverflowError):
        return default


def safe_float(value, default=0.0):
    try:
        return default if value is None else float(value)
    except (ValueError, TypeError, OverflowError):
        return default


def fmt_num(value):
    return f"{safe_int(value):,}".replace(",", " ")


def format_bytes(value):
    amount = float(safe_int(value))
    for unit in ("B", "KB", "MB", "GB", "TB", "PB"):
        if abs(amount) < 1024 or unit == "PB":
            return f"{amount:,.2f} {unit}"
        amount /= 1024
    return f"{amount:,.2f} PB"


def parse_counts(value, uppercase=False):
    if isinstance(value, dict):
        return {
            (str(k).strip().upper() if uppercase else str(k).strip().lower()): safe_int(v)
            for k, v in value.items()
        }
    output = {}
    for item in value or []:
        try:
            name, count = str(item).rsplit(":", 1)
            key = name.strip().upper() if uppercase else name.strip().lower()
            output[key] = safe_int(count.strip())
        except (ValueError, TypeError):
            continue
    return output


def load_full_stats():
    if not FULL_STATS_PATH.exists():
        return {}
    try:
        with FULL_STATS_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data.get("global_stats"), dict):
            data = data["global_stats"]
        if not isinstance(data, dict):
            return {}
        result = dict(data)
        result["total_rows"] = safe_int(result.get("total_rows", result.get("total_connections", 0)))
        result["files_processed"] = safe_int(result.get("files_processed", result.get("total_files", 0)))
        result["total_bytes"] = safe_int(result.get("total_bytes", 0))
        result["total_packets"] = safe_int(result.get("total_packets", 0))
        return result
    except Exception:
        return {}


def status_badge(ok):
    return "🟢 Opérationnel" if ok else "🔴 Indisponible"


# ----------------------------- CONNECTIONS -----------------------------

@st.cache_resource
def get_mongo():
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
    client.admin.command("ping")
    return client


@st.cache_resource
def get_neo4j():
    # auth=None is intentional for the currently active Neo4j recovery
    # configuration (dbms.security.auth_enabled=false).
    auth = (NEO4J_USER, NEO4J_PASSWORD) if NEO4J_PASSWORD else None
    driver = GraphDatabase.driver(NEO4J_URI, auth=auth)
    driver.verify_connectivity()
    return driver


@st.cache_resource
def get_redis():
    client = redis.Redis(
        host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB,
        decode_responses=True, socket_connect_timeout=3,
    )
    client.ping()
    return client


@st.cache_resource
def load_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Modèle introuvable : {MODEL_PATH}")
    return joblib.load(MODEL_PATH)


# ----------------------------- DATA COLLECTION -----------------------------

local_stats = load_full_stats()
mongo = collection = driver = redis_client = None
mongo_error = neo_error = redis_error = None
mongo_total = devices = relations = 0
dataset_stats = {}
neo_capture_stats = []
redis_global = {}
redis_protocols = {}
redis_capture_keys = []

try:
    mongo = get_mongo()
    collection = mongo[MONGO_DB][MONGO_COLLECTION]
    mongo_total = collection.count_documents({})
except Exception as exc:
    mongo_error = str(exc)

try:
    driver = get_neo4j()
    with driver.session(database=os.getenv("NEO4J_DATABASE", "neo4j")) as session:
        row = session.run("MATCH (d:Device) RETURN count(d) AS n").single()
        devices = safe_int(row["n"]) if row else 0
        row = session.run(
            "MATCH ()-[r:COMMUNICATED_WITH]->() RETURN count(r) AS n"
        ).single()
        relations = safe_int(row["n"]) if row else 0

        row = session.run("""
            MATCH (d:Dataset {name: 'IoT-23'})
            RETURN d.name AS name, d.files_processed AS files_processed,
                   d.total_rows AS total_rows, d.total_bytes AS total_bytes,
                   d.total_packets AS total_packets, d.labels AS labels,
                   d.protocols AS protocols
        """).single()
        if row:
            dataset_stats = dict(row)

        # Direct Capture match: does not depend on HAS_CAPTURE relationship.
        records = session.run("""
            MATCH (c:Capture)
            RETURN c.name AS capture, c.rows AS rows,
                   c.malicious AS malicious, c.benign AS benign,
                   c.other_labels AS other_labels,
                   c.orig_bytes AS orig_bytes, c.resp_bytes AS resp_bytes,
                   c.total_bytes AS total_bytes,
                   c.orig_packets AS orig_packets,
                   c.resp_packets AS resp_packets,
                   c.total_packets AS total_packets
            ORDER BY c.rows DESC
        """)
        neo_capture_stats = [record.data() for record in records]
except Exception as exc:
    neo_error = str(exc)

if not dataset_stats:
    dataset_stats = local_stats

try:
    redis_client = get_redis()
    redis_global = redis_client.hgetall("iot23:stats")
    redis_protocols = redis_client.hgetall("iot23:protocols")
    redis_capture_keys = redis_client.keys("iot23:captures:*")
except Exception as exc:
    redis_error = str(exc)

mongo_ok = mongo_error is None and collection is not None
neo_ok = neo_error is None and driver is not None
redis_ok = redis_error is None and redis_client is not None


# ----------------------------- SIDEBAR -----------------------------

st.sidebar.markdown("## 🌐 IoT-23")
st.sidebar.caption("BIG DATA ANALYTICS PLATFORM")
st.sidebar.divider()

pages = [
    "Vue exécutive",
    "Dataset & qualité",
    "MongoDB — Flux",
    "Neo4j — Graphe",
    "Redis — Temps réel",
    "Machine Learning",
    "Architecture & performance",
]
page = st.sidebar.radio("NAVIGATION", pages, index=0)

st.sidebar.divider()
st.sidebar.markdown("### État des services")
st.sidebar.write(f"{status_badge(mongo_ok)}  MongoDB")
st.sidebar.write(f"{status_badge(neo_ok)}  Neo4j")
st.sidebar.write(f"{status_badge(redis_ok)}  Redis")
st.sidebar.divider()
st.sidebar.caption("Master 2 Génie Logiciel • 2026–2027")
st.sidebar.caption("IoT-23 • 23 captures réseau")


# ----------------------------- HEADER -----------------------------

st.markdown("""
<div class="hero">
  <div class="eyebrow">Big Data • Cybersecurity • NoSQL</div>
  <h1>IoT-23 Analytics Platform</h1>
  <p>Plateforme intégrée d’ingestion, d’exploration, de graphes,
  de statistiques temporelles et de détection d’activités réseau.</p>
</div>
""", unsafe_allow_html=True)


# ============================================================
# PAGE 1 — EXECUTIVE OVERVIEW
# ============================================================

if page == "Vue exécutive":
    st.markdown('<div class="section-head">Vue exécutive</div>', unsafe_allow_html=True)
    st.markdown('<div class="muted">Synthèse des volumes du dataset et de l’état de la plateforme.</div>', unsafe_allow_html=True)

    total_rows = safe_int(dataset_stats.get("total_rows", local_stats.get("total_rows", 0)))
    full_labels = parse_counts(dataset_stats.get("labels"))
    full_protocols = parse_counts(dataset_stats.get("protocols"), uppercase=True)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Lignes du dataset complet", fmt_num(total_rows), "23 captures")
    k2.metric("Documents MongoDB", fmt_num(mongo_total), "Échantillon stocké")
    k3.metric("Appareils Neo4j", fmt_num(devices), "Nœuds Device")
    k4.metric("Communications Neo4j", fmt_num(relations), "Relations du graphe")

    st.caption(
        "Important : les statistiques globales couvrent les 325 309 946 lignes analysées. "
        "MongoDB, le graphe Device/COMMUNICATED_WITH et Redis représentent l’échantillon importé, "
        "pas les 325 millions de documents."
    )
    st.divider()

    left, right = st.columns([1.2, 1])
    with left:
        st.markdown("#### Profil de classification — dataset complet")
        benign = full_labels.get("benign", 0)
        malicious = full_labels.get("malicious", 0)
        other = max(total_rows - benign - malicious, 0)
        if benign + malicious + other > 0:
            label_df = pd.DataFrame({
                "Classe": ["Benign", "Malicious", "Autres / non classés"],
                "Lignes": [benign, malicious, other],
            })
            fig = px.pie(label_df, names="Classe", values="Lignes", hole=.58,
                         color="Classe",
                         color_discrete_map={"Benign": "#2a9d8f", "Malicious": "#e76f51",
                                             "Autres / non classés": "#9aa9b8"})
            fig.update_layout(margin=dict(t=15, b=15, l=10, r=10), legend_title="")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Les compteurs de labels ne sont pas disponibles dans les statistiques agrégées.")
    with right:
        st.markdown("#### Profil des protocoles — dataset complet")
        if full_protocols:
            proto_df = pd.DataFrame({"Protocole": list(full_protocols), "Connexions": list(full_protocols.values())})
            fig = px.bar(proto_df.sort_values("Connexions", ascending=True), x="Connexions",
                         y="Protocole", orientation="h", color="Connexions",
                         color_continuous_scale="Blues")
            fig.update_layout(coloraxis_showscale=False, margin=dict(t=15, b=15, l=5, r=5))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Statistiques de protocoles indisponibles.")

    st.divider()
    st.markdown("#### Santé de l’infrastructure")
    cols = st.columns(3)
    for col, name, ok, err in [
        (cols[0], "MongoDB", mongo_ok, mongo_error),
        (cols[1], "Neo4j", neo_ok, neo_error),
        (cols[2], "Redis", redis_ok, redis_error),
    ]:
        with col:
            (st.success if ok else st.error)(f"{name} : {'Connecté' if ok else 'Déconnecté'}")
            if err:
                with st.expander(f"Détails {name}"):
                    st.code(err)

    st.markdown("#### Volumétrie globale")
    v1, v2, v3 = st.columns(3)
    v1.metric("Fichiers analysés", fmt_num(dataset_stats.get("files_processed", 23)))
    v2.metric("Volume réseau", format_bytes(dataset_stats.get("total_bytes", 0)))
    v3.metric("Paquets réseau", fmt_num(dataset_stats.get("total_packets", 0)))


# ============================================================
# PAGE 2 — DATASET & QUALITY
# ============================================================

elif page == "Dataset & qualité":
    st.markdown('<div class="section-head">Dataset, ingestion et qualité des données</div>', unsafe_allow_html=True)
    st.markdown('<div class="muted">Traçabilité des 23 captures, validation du schéma et indicateurs de qualité issus des traitements du projet.</div>', unsafe_allow_html=True)

    total_rows = safe_int(dataset_stats.get("total_rows", 0))
    labels = parse_counts(dataset_stats.get("labels"))
    protocols = parse_counts(dataset_stats.get("protocols"), uppercase=True)

    a, b, c, d = st.columns(4)
    a.metric("Captures", fmt_num(dataset_stats.get("files_processed", 23)))
    b.metric("Lignes traitées", fmt_num(total_rows))
    c.metric("Benign", fmt_num(labels.get("benign", 0)))
    d.metric("Malicious", fmt_num(labels.get("malicious", 0)))

    st.info(
        "Pipeline projet : CSV bruts IoT-23 → validation du schéma → nettoyage et contrôles "
        "qualité/provenance → import échantillonné MongoDB → graphe Neo4j → compteurs Redis "
        "→ dashboard, exports et classification."
    )

    tab1, tab2, tab3 = st.tabs(["Synthèse dataset", "Qualité & provenance", "Répartition"])
    with tab1:
        st.markdown("#### Indicateurs globaux calculés en streaming")
        metrics = [
            ("Nombre de lignes", fmt_num(total_rows)),
            ("Nombre de fichiers", fmt_num(dataset_stats.get("files_processed", 0))),
            ("Octets réseau", format_bytes(dataset_stats.get("total_bytes", 0))),
            ("Paquets réseau", fmt_num(dataset_stats.get("total_packets", 0))),
        ]
        st.dataframe(pd.DataFrame(metrics, columns=["Indicateur", "Valeur"]),
                     use_container_width=True, hide_index=True)
        st.caption(f"Valeur de référence attendue dans ce projet : {fmt_num(EXPECTED_FULL_ROWS)} lignes.")
        if total_rows:
            if total_rows == EXPECTED_FULL_ROWS:
                st.success("Le total des lignes correspond au total de référence enregistré.")
            else:
                st.warning("Le total diffère de la référence : vérifier le rapport global et les fichiers traités.")
    with tab2:
        st.markdown("#### Contrôles et provenance documentés")
        quality_items = [
            ("Schéma CSV", "24 colonnes de référence ; en-têtes des 23 captures vérifiés."),
            ("Échantillonnage de validation", "10 lignes par fichier utilisées pour contrôler la structure."),
            ("UID", "Scan complet : 0 UID manquant et 0 doublon par capture."),
            ("Identifiant MongoDB", "Clé composée capture:uid validée pour l’unicité."),
            ("Mode de traitement", "Parcours streaming afin d’éviter le chargement intégral en mémoire."),
            ("Provenance", "Les données sont issues des captures IoT-23 ; ne pas utiliser les CSV Kaggle prétraités."),
        ]
        st.dataframe(pd.DataFrame(quality_items, columns=["Contrôle", "Résultat / règle"]),
                     use_container_width=True, hide_index=True)
        st.caption("Les résultats ci-dessus reprennent les contrôles réalisés dans les scripts du projet. "
                   "Ils ne sont pas recalculés à chaque ouverture du dashboard.")
        if FULL_STATS_PATH.exists():
            st.success(f"Rapport agrégé détecté : {FULL_STATS_PATH.relative_to(BASE_DIR)}")
        else:
            st.warning("Rapport reports/full_dataset_metrics.json introuvable.")
    with tab3:
        if labels:
            df = pd.DataFrame({"Classe": list(labels), "Nombre": list(labels.values())})
            st.plotly_chart(px.bar(df, x="Classe", y="Nombre", color="Classe",
                                   color_discrete_sequence=["#2a9d8f", "#e76f51", "#9aa9b8"]),
                            use_container_width=True)
        if protocols:
            df = pd.DataFrame({"Protocole": list(protocols), "Nombre": list(protocols.values())})
            st.plotly_chart(px.bar(df, x="Protocole", y="Nombre", color="Protocole"),
                            use_container_width=True)


# ============================================================
# PAGE 3 — MONGODB
# ============================================================

elif page == "MongoDB — Flux":
    st.markdown('<div class="section-head">MongoDB — stockage et exploration des flux</div>', unsafe_allow_html=True)
    st.markdown('<div class="muted">Exploration documentaire de la collection réseau échantillonnée.</div>', unsafe_allow_html=True)

    if not mongo_ok:
        st.error("MongoDB indisponible.")
        if mongo_error:
            st.code(mongo_error)
    else:
        c1, c2, c3 = st.columns(3)
        c1.metric("Base", MONGO_DB)
        c2.metric("Collection", MONGO_COLLECTION)
        c3.metric("Documents", fmt_num(mongo_total))
        st.info("La collection est un échantillon importé pour les démonstrations et les requêtes. "
                "L’import complet des 325 millions de lignes n’a pas été effectué.")

        if mongo_total:
            tab1, tab2, tab3 = st.tabs(["Labels & protocoles", "Captures", "Documents"])
            with tab1:
                labels = list(collection.aggregate([
                    {"$group": {"_id": "$label", "Nombre": {"$sum": 1}}},
                    {"$sort": {"Nombre": -1}},
                ]))
                protos = list(collection.aggregate([
                    {"$group": {"_id": "$proto", "Nombre": {"$sum": 1}}},
                    {"$sort": {"Nombre": -1}},
                ]))
                lcol, pcol = st.columns(2)
                with lcol:
                    st.markdown("#### Classification")
                    if labels:
                        df = pd.DataFrame(labels).rename(columns={"_id": "Label"})
                        st.plotly_chart(px.pie(df, names="Label", values="Nombre", hole=.5),
                                        use_container_width=True)
                        st.dataframe(df, use_container_width=True, hide_index=True)
                with pcol:
                    st.markdown("#### Protocoles")
                    if protos:
                        df = pd.DataFrame(protos).rename(columns={"_id": "Protocole"})
                        st.plotly_chart(px.bar(df, x="Protocole", y="Nombre"),
                                        use_container_width=True)
                        st.dataframe(df, use_container_width=True, hide_index=True)
            with tab2:
                capture_rows = list(collection.aggregate([
                    {"$group": {"_id": "$capture", "Documents": {"$sum": 1}}},
                    {"$sort": {"Documents": -1}},
                ]))
                if capture_rows:
                    df = pd.DataFrame([{"Capture": x["_id"] or "Inconnue",
                                        "Documents": x["Documents"]} for x in capture_rows])
                    st.plotly_chart(px.bar(df, x="Capture", y="Documents"),
                                    use_container_width=True)
                    st.dataframe(df, use_container_width=True, hide_index=True)
            with tab3:
                limit = st.selectbox("Nombre de documents à afficher", [10, 25, 50, 100], index=1)
                sample = list(collection.find({}, {"_id": 0}).limit(limit))
                if sample:
                    st.dataframe(pd.json_normalize(sample), use_container_width=True, hide_index=True)
                    csv = pd.json_normalize(sample).to_csv(index=False).encode("utf-8-sig")
                    st.download_button("Télécharger cet aperçu CSV", csv,
                                       "iot23_mongodb_sample.csv", "text/csv")


# ============================================================
# PAGE 4 — NEO4J
# ============================================================

elif page == "Neo4j — Graphe":
    st.markdown('<div class="section-head">Neo4j — graphe des communications</div>', unsafe_allow_html=True)
    st.markdown('<div class="muted">Exploration des appareils, relations réseau et agrégats par capture.</div>', unsafe_allow_html=True)

    if not neo_ok:
        st.error("Neo4j indisponible.")
        if neo_error:
            st.code(neo_error)
    else:
        c1, c2, c3 = st.columns(3)
        c1.metric("Nœuds Device", fmt_num(devices))
        c2.metric("Relations COMMUNICATED_WITH", fmt_num(relations))
        c3.metric("Nœuds Capture", fmt_num(len(neo_capture_stats)))

        st.info("Les nœuds Device et les relations COMMUNICATED_WITH proviennent du jeu de données "
                "importé depuis l’échantillon MongoDB. Les propriétés agrégées Dataset/Capture "
                "représentent les statistiques globales calculées sur les captures.")

        tab1, tab2, tab3 = st.tabs(["Captures agrégées", "Réseau de communications", "Requêtes Cypher"])
        with tab1:
            if neo_capture_stats:
                df = pd.DataFrame(neo_capture_stats)
                rename = {
                    "capture": "Capture", "rows": "Lignes", "malicious": "Malicious",
                    "benign": "Benign", "other_labels": "Autres labels",
                    "orig_bytes": "Octets source", "resp_bytes": "Octets destination",
                    "total_bytes": "Total octets", "orig_packets": "Paquets source",
                    "resp_packets": "Paquets destination", "total_packets": "Total paquets",
                }
                st.dataframe(df.rename(columns=rename), use_container_width=True, hide_index=True)
                if "rows" in df and df["rows"].notna().any():
                    st.plotly_chart(px.bar(df.sort_values("rows", ascending=False),
                                           x="capture", y="rows", title="Lignes par capture"),
                                    use_container_width=True)
                if {"benign", "malicious"}.issubset(df.columns):
                    plot_df = df.melt(id_vars="capture", value_vars=["benign", "malicious"],
                                      var_name="Classe", value_name="Lignes")
                    st.plotly_chart(px.bar(plot_df, x="capture", y="Lignes", color="Classe",
                                           barmode="group", title="Classification par capture"),
                                    use_container_width=True)
            else:
                st.warning("Aucune statistique Capture trouvée. Vérifier les nœuds :Capture.")
        with tab2:
            mode = st.radio("Filtre", ["Toutes les communications", "Communications malveillantes"],
                            horizontal=True)
            limit = st.slider("Nombre de relations à visualiser", 10, 150, 50, 10)
            if mode == "Communications malveillantes":
                cypher = """
                    MATCH (a:Device)-[rel:COMMUNICATED_WITH]->(b:Device)
                    WHERE any(x IN coalesce(rel.labels, []) WHERE toLower(x) = 'malicious')
                    RETURN a.ip AS source, b.ip AS destination,
                           rel.connection_count AS count, rel.labels AS labels
                    ORDER BY count DESC LIMIT $limit
                """
            else:
                cypher = """
                    MATCH (a:Device)-[rel:COMMUNICATED_WITH]->(b:Device)
                    RETURN a.ip AS source, b.ip AS destination,
                           rel.connection_count AS count, rel.labels AS labels
                    ORDER BY count DESC LIMIT $limit
                """
            try:
                with driver.session(database=os.getenv("NEO4J_DATABASE", "neo4j")) as session:
                    rows = [r.data() for r in session.run(cypher, limit=limit)]
                if rows:
                    node_ids = sorted({str(x[k]) for x in rows for k in ("source", "destination") if x.get(k) is not None})
                    pos = {name: (math.cos(2 * math.pi * i / max(len(node_ids), 1)),
                                  math.sin(2 * math.pi * i / max(len(node_ids), 1)))
                           for i, name in enumerate(node_ids)}
                    edge_x, edge_y, mal_x, mal_y = [], [], [], []
                    for item in rows:
                        s, d = str(item["source"]), str(item["destination"])
                        x1, y1 = pos[s]; x2, y2 = pos[d]
                        target_x, target_y = (mal_x, mal_y) if "malicious" in [
                            str(z).lower() for z in (item.get("labels") or [])
                        ] else (edge_x, edge_y)
                        target_x.extend([x1, x2, None]); target_y.extend([y1, y2, None])
                    fig = go.Figure()
                    if edge_x:
                        fig.add_trace(go.Scatter(x=edge_x, y=edge_y, mode="lines",
                                                 line=dict(color="#3b82b9", width=1.5),
                                                 name="Bénin", hoverinfo="skip"))
                    if mal_x:
                        fig.add_trace(go.Scatter(x=mal_x, y=mal_y, mode="lines",
                                                 line=dict(color="#e45756", width=2),
                                                 name="Malveillant", hoverinfo="skip"))
                    fig.add_trace(go.Scatter(
                        x=[pos[n][0] for n in node_ids], y=[pos[n][1] for n in node_ids],
                        mode="markers+text", text=node_ids, textposition="top center",
                        marker=dict(size=13, color="#1d7894", line=dict(color="white", width=1)),
                        name="Appareils", hovertemplate="IP : %{text}<extra></extra>",
                    ))
                    fig.update_layout(height=620, template="plotly_white",
                                      title="Sous-graphe des communications",
                                      xaxis=dict(visible=False), yaxis=dict(visible=False, scaleanchor="x"),
                                      margin=dict(l=10, r=10, t=55, b=10))
                    st.success(f"{len(node_ids)} appareils et {len(rows)} relations affichés.")
                    st.plotly_chart(fig, use_container_width=True)
                    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
                else:
                    st.info("Aucune relation ne correspond au filtre.")
            except Exception as exc:
                st.error(f"Erreur de requête du graphe : {exc}")
        with tab3:
            st.markdown("**Nombre d’appareils**")
            st.code("MATCH (d:Device) RETURN count(d) AS devices")
            st.markdown("**Nombre de communications**")
            st.code("MATCH ()-[r:COMMUNICATED_WITH]->() RETURN count(r) AS relations")
            st.markdown("**Captures disponibles**")
            st.code("MATCH (c:Capture) RETURN c.name, c.rows ORDER BY c.rows DESC")


# ============================================================
# PAGE 5 — REDIS
# ============================================================

elif page == "Redis — Temps réel":
    st.markdown('<div class="section-head">Redis — compteurs et suivi temporel</div>', unsafe_allow_html=True)
    st.markdown('<div class="muted">Consultation des compteurs globaux, protocoles et clés de captures.</div>', unsafe_allow_html=True)

    if not redis_ok:
        st.error("Redis indisponible.")
        if redis_error:
            st.code(redis_error)
    else:
        st.info("Les compteurs Redis correspondent aux données échantillonnées importées depuis MongoDB. "
                "Ils ne représentent pas automatiquement les 325 millions de lignes.")
        if redis_global:
            total = safe_int(redis_global.get("total_connections"))
            benign = safe_int(redis_global.get("benign"))
            malicious = safe_int(redis_global.get("malicious"))
            a, b, c = st.columns(3)
            a.metric("Connexions comptabilisées", fmt_num(total))
            b.metric("Benign", fmt_num(benign))
            c.metric("Malicious", fmt_num(malicious))
            if benign + malicious:
                st.plotly_chart(px.pie(
                    pd.DataFrame({"Classe": ["Benign", "Malicious"],
                                  "Nombre": [benign, malicious]}),
                    names="Classe", values="Nombre", hole=.55,
                    color="Classe",
                    color_discrete_map={"Benign": "#2a9d8f", "Malicious": "#e76f51"},
                ), use_container_width=True)
        else:
            st.warning("La clé Redis iot23:stats ne contient aucune donnée.")
        if redis_protocols:
            df = pd.DataFrame([{"Protocole": k.upper(), "Connexions": safe_int(v)}
                               for k, v in redis_protocols.items()])
            st.plotly_chart(px.bar(df, x="Protocole", y="Connexions"),
                            use_container_width=True)
        st.markdown("#### Compteurs par capture")
        st.metric("Clés de capture", fmt_num(len(redis_capture_keys)))
        for key in sorted(redis_capture_keys):
            with st.expander(key.replace("iot23:captures:", "")):
                values = redis_client.hgetall(key)
                st.json(values if values else {"information": "Aucune valeur"})


# ============================================================
# PAGE 6 — MACHINE LEARNING
# ============================================================

elif page == "Machine Learning":
    st.markdown('<div class="section-head">Machine Learning — détection de trafic</div>', unsafe_allow_html=True)
    st.markdown('<div class="muted">Prédiction des classes Benign / Malicious avec le modèle Random Forest entraîné.</div>', unsafe_allow_html=True)

    if not mongo_ok:
        st.error("MongoDB doit être connecté pour lancer l’analyse.")
    elif not MODEL_PATH.exists():
        st.error(f"Modèle introuvable : {MODEL_PATH}")
    else:
        try:
            model = load_model()
            st.success("Modèle Random Forest chargé.")
            m1, m2 = st.columns(2)
            m1.metric("Algorithme", "Random Forest")
            m2.metric("Accuracy de référence", "93,59 %")
            st.caption("Valeur de l’évaluation initiale communiquée dans le projet ; "
                       "elle ne doit pas être confondue avec l’accuracy du lot analysé ci-dessous.")

            with st.expander("Rapports d’évaluation du modèle"):
                report_files = [
                    ("Matrice de confusion", REPORTS_DIR / "confusion_matrix.png"),
                    ("Métriques de classification", REPORTS_DIR / "classification_metrics.png"),
                    ("Importance des variables", REPORTS_DIR / "feature_importance.png"),
                ]
                cols = st.columns(2)
                for i, (label, path) in enumerate(report_files):
                    with cols[i % 2]:
                        if path.exists():
                            st.image(str(path), caption=label, use_container_width=True)
                        else:
                            st.caption(f"{label} : fichier non disponible.")

            captures = sorted(x for x in collection.distinct("capture") if x is not None)
            c1, c2 = st.columns(2)
            c1.metric("Documents MongoDB", fmt_num(mongo_total))
            c2.metric("Captures disponibles", fmt_num(len(captures)))
            selected_capture = st.selectbox("Périmètre d’analyse",
                                            ["Toutes les captures"] + captures)
            max_docs = st.number_input("Nombre maximal de documents (0 = tous les documents du filtre)",
                                       min_value=0, max_value=max(mongo_total, 1),
                                       value=min(mongo_total, 20000), step=1000)
            launch = st.button("Lancer la classification", type="primary", use_container_width=True)

            if launch:
                query = {} if selected_capture == "Toutes les captures" else {"capture": selected_capture}
                available = collection.count_documents(query)
                if max_docs > 0:
                    available = min(available, int(max_docs))
                if available == 0:
                    st.warning("Aucun document à analyser.")
                else:
                    projection = {"_id": 0, "capture": 1, "label": 1,
                                  **{f: 1 for f in FEATURES}}
                    cursor = collection.find(query, projection).limit(available).batch_size(BATCH_SIZE)
                    progress = st.progress(0)
                    status = st.empty()
                    outputs = []
                    processed = 0
                    try:
                        batch = []
                        for doc in cursor:
                            batch.append(doc)
                            if len(batch) >= BATCH_SIZE:
                                frame = pd.DataFrame(batch)
                                batch = []
                                if "label" not in frame:
                                    continue
                                frame["label"] = frame["label"].astype(str).str.strip().str.lower()
                                frame = frame[frame["label"].isin(["benign", "malicious"])].copy()
                                if not frame.empty:
                                    for feature in FEATURES:
                                        if feature not in frame:
                                            frame[feature] = "unknown" if feature in CATEGORICAL_FEATURES else 0
                                        if feature in CATEGORICAL_FEATURES:
                                            frame[feature] = frame[feature].fillna("unknown").astype(str)
                                        else:
                                            frame[feature] = pd.to_numeric(frame[feature], errors="coerce").fillna(0)
                                    pred = model.predict(frame[FEATURES])
                                    frame["Label réel"] = frame["label"].map({"benign": "Benign", "malicious": "Malicious"})
                                    frame["Prédiction"] = [
                                        "Benign" if str(x).strip().lower() in ("0", "benign")
                                        else "Malicious" if str(x).strip().lower() in ("1", "malicious")
                                        else str(x) for x in pred
                                    ]
                                    frame["Correct"] = frame["Label réel"] == frame["Prédiction"]
                                    outputs.append(frame[["capture", "Label réel", "Prédiction", "Correct"] + FEATURES])
                                processed += len(batch)  # batch reset; progress is updated below from loop count
                                status.info("Classification en cours…")
                            # progress based on cursor traversal
                            progress.progress(min((processed + 1) / available, 1.0))
                        if batch:
                            frame = pd.DataFrame(batch)
                            if "label" in frame:
                                frame["label"] = frame["label"].astype(str).str.strip().str.lower()
                                frame = frame[frame["label"].isin(["benign", "malicious"])].copy()
                                if not frame.empty:
                                    for feature in FEATURES:
                                        if feature not in frame:
                                            frame[feature] = "unknown" if feature in CATEGORICAL_FEATURES else 0
                                        if feature in CATEGORICAL_FEATURES:
                                            frame[feature] = frame[feature].fillna("unknown").astype(str)
                                        else:
                                            frame[feature] = pd.to_numeric(frame[feature], errors="coerce").fillna(0)
                                    pred = model.predict(frame[FEATURES])
                                    frame["Label réel"] = frame["label"].map({"benign": "Benign", "malicious": "Malicious"})
                                    frame["Prédiction"] = [
                                        "Benign" if str(x).strip().lower() in ("0", "benign")
                                        else "Malicious" if str(x).strip().lower() in ("1", "malicious")
                                        else str(x) for x in pred
                                    ]
                                    frame["Correct"] = frame["Label réel"] == frame["Prédiction"]
                                    outputs.append(frame[["capture", "Label réel", "Prédiction", "Correct"] + FEATURES])
                    finally:
                        cursor.close()
                    progress.progress(1.0)
                    if outputs:
                        result = pd.concat(outputs, ignore_index=True)
                        total = len(result)
                        correct = int(result["Correct"].sum())
                        accuracy = correct / total * 100 if total else 0
                        predicted = result["Prédiction"].value_counts()
                        a, b, c, d = st.columns(4)
                        a.metric("Lignes classifiées", fmt_num(total))
                        b.metric("Accuracy du lot", f"{accuracy:.2f}%")
                        c.metric("Prédites Benign", fmt_num(predicted.get("Benign", 0)))
                        d.metric("Prédites Malicious", fmt_num(predicted.get("Malicious", 0)))
                        st.plotly_chart(px.pie(
                            result, names="Prédiction", hole=.55,
                            title="Répartition des prédictions",
                        ), use_container_width=True)
                        summary = result.groupby("capture", dropna=False).agg(
                            Total=("Correct", "size"),
                            Correctes=("Correct", "sum"),
                        ).reset_index()
                        summary["Accuracy (%)"] = (summary["Correctes"] / summary["Total"] * 100).round(2)
                        st.markdown("#### Résultats par capture")
                        st.dataframe(summary, use_container_width=True, hide_index=True)
                        cm = pd.crosstab(result["Label réel"], result["Prédiction"])
                        cm = cm.reindex(index=["Benign", "Malicious"],
                                        columns=["Benign", "Malicious"], fill_value=0)
                        st.markdown("#### Matrice de confusion")
                        st.dataframe(cm, use_container_width=True)
                        st.download_button("Télécharger les prédictions CSV",
                                           result.to_csv(index=False).encode("utf-8-sig"),
                                           "IoT23_RandomForest_Predictions.csv",
                                           "text/csv", use_container_width=True)
                        st.caption("L’accuracy calculée compare les prédictions aux labels présents dans les documents analysés. "
                                   "Elle ne constitue pas une validation indépendante sur des captures inédites.")
                    else:
                        st.warning("Aucune ligne avec label Benign ou Malicious n’a été classifiée.")
        except Exception as exc:
            st.error(f"Erreur Machine Learning : {exc}")


# ============================================================
# PAGE 7 — ARCHITECTURE & PERFORMANCE
# ============================================================

elif page == "Architecture & performance":
    st.markdown('<div class="section-head">Architecture, exploitation et performance</div>', unsafe_allow_html=True)
    st.markdown('<div class="muted">Vue logique de la chaîne de traitement et des choix d’architecture.</div>', unsafe_allow_html=True)

    st.markdown("#### Chaîne Big Data de bout en bout")
    stages = [
        ("01", "Sources", "23 captures IoT-23 au format CSV compressé"),
        ("02", "Validation", "Schéma, types, UID, doublons et provenance"),
        ("03", "Préparation", "Nettoyage et parcours en streaming"),
        ("04", "MongoDB", "Stockage documentaire des flux échantillonnés"),
        ("05", "Neo4j", "Appareils et relations de communication"),
        ("06", "Redis", "Compteurs agrégés et statistiques par capture"),
        ("07", "Analytics", "Dashboard, exports et Random Forest"),
    ]
    for number, title, desc in stages:
        with st.container(border=True):
            x, y = st.columns([0.12, 0.88])
            x.markdown(f"### {number}")
            y.markdown(f"**{title}**  \n{desc}")

    st.markdown("#### Rôle des technologies")
    roles = pd.DataFrame([
        ["MongoDB", "Base documentaire", "Stockage et exploration des flux réseau échantillonnés."],
        ["Neo4j", "Base orientée graphe", "Modélisation des appareils et des communications entre hôtes."],
        ["Redis", "Stockage en mémoire", "Compteurs, agrégations rapides et clés de statistiques."],
        ["Random Forest", "Classification", "Prédiction Benign / Malicious à partir des caractéristiques réseau."],
        ["Streamlit + Plotly", "Restitution", "Visualisation interactive, exploration et exports."],
    ], columns=["Composant", "Rôle", "Utilisation dans le projet"])
    st.dataframe(roles, use_container_width=True, hide_index=True)

    st.markdown("#### Contraintes de volumétrie")
    total_rows = safe_int(dataset_stats.get("total_rows", EXPECTED_FULL_ROWS))
    st.metric("Lignes traitées dans l’analyse complète", fmt_num(total_rows))
    st.warning(
        "L’import intégral dans MongoDB n’est pas activé dans cette plateforme. "
        "Les mesures globales sont conservées sous forme agrégée ; le stockage documentaire, "
        "le graphe détaillé et les compteurs Redis utilisent l’échantillon. "
        "Cette séparation évite de confondre volumétrie analysée et volumétrie réellement stockée."
    )

    st.markdown("#### Paramètres de connexion actifs")
    config_df = pd.DataFrame([
        ["MongoDB", MONGO_URI, MONGO_DB, MONGO_COLLECTION],
        ["Neo4j", NEO4J_URI, os.getenv("NEO4J_DATABASE", "neo4j"), "Device / Capture"],
        ["Redis", f"{REDIS_HOST}:{REDIS_PORT}", f"DB {REDIS_DB}", "iot23:*"],
    ], columns=["Service", "Endpoint", "Base / DB", "Espace de données"])
    st.dataframe(config_df, use_container_width=True, hide_index=True)
    st.caption("Ne pas afficher de secrets dans le dashboard. Les paramètres sensibles doivent être fournis par variables d’environnement ou secrets Streamlit.")


# ----------------------------- FOOTER -----------------------------

st.markdown("""
<div class="footer">
  IoT-23 Big Data Analytics Platform · Master 2 Génie Logiciel · 2026–2027
  <br>MongoDB · Neo4j · Redis · Random Forest · Streamlit
</div>
""", unsafe_allow_html=True)
