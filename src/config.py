
from pathlib import Path
import os

# PROJECT
PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATASET_DIR = PROJECT_ROOT / "dataset" / "cleaned"
PROCESSED_DIR = PROJECT_ROOT / "dataset" / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"
LOGS_DIR = PROJECT_ROOT / "logs"
MODELS_DIR = PROJECT_ROOT / "models"

# FULL DATASET
EXPECTED_FILES = 23
EXPECTED_ROWS = 325_309_946
CSV_BATCH_SIZE = 10_000

# MONGODB
MONGO_URI = os.getenv(
    "MONGO_URI",
    "mongodb://localhost:27017/"
)

MONGO_DATABASE = "IoT23_BigData"
MONGO_SAMPLE_COLLECTION = "network_traffic_sample"
MONGO_FULL_COLLECTION = "network_traffic_full"
MONGO_BATCH_SIZE = 1_000

ENABLE_FULL_MONGODB_IMPORT = (
    os.getenv("ENABLE_FULL_MONGODB_IMPORT", "false").lower() == "true"
)

# NEO4J
NEO4J_URI = os.getenv(
    "NEO4J_URI",
    "bolt://localhost:7687"
)
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "")

# REDIS
REDIS_HOST = "localhost"
REDIS_PORT = 6379
REDIS_DB = 0

# CREATE DIRECTORIES
for directory in (
    PROCESSED_DIR,
    REPORTS_DIR,
    LOGS_DIR,
    MODELS_DIR
):
    directory.mkdir(parents=True, exist_ok=True)
