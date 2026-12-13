import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("FRAUD_DATA_DIR", ROOT / "Data"))
ARTIFACTS = Path(os.environ.get("FRAUD_ARTIFACT_DIR", ROOT / "artifacts"))
BUNDLE_ROOT = ARTIFACTS / "models"
EVALUATION_ROOT = ARTIFACTS / "evaluations"
MODEL_VERSION = os.environ.get("FRAUD_MODEL_VERSION", "v007")
DEFAULT_DB = "postgresql+psycopg://fraud:fraud@127.0.0.1:5432/fraud"
DATABASE_URL = os.environ.get("FRAUD_DATABASE_URL", DEFAULT_DB)
FEATURE_VERSION = "ieee-cis-v1"
SPLIT_BOUNDARIES = (8745772, 11246605, 13151840)
SEED = 42
THREADS = max(1, min(8, int(os.environ.get("FRAUD_THREADS", "4"))))
