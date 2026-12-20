"""Project settings: which companies, where files go, which models."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Read settings from the .env file (if there is one) into environment variables.
load_dotenv()

# The three companies, with their SEC ID numbers (CIKs).
COMPANIES = {
    "AAPL": {"name": "Apple", "cik": "0000320193"},
    "MSFT": {"name": "Microsoft", "cik": "0000789019"},
    "NVDA": {"name": "Nvidia", "cik": "0001045810"},
}

# How many recent annual reports to use per company.
N_FILINGS = 3

# Where downloaded and processed files are stored.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

# Free models that run locally (used from session 5 on).
EMBED_MODEL = "BAAI/bge-small-en-v1.5"
RERANK_MODEL = "BAAI/bge-reranker-base"


def sec_user_agent():
    """Return the name and email the SEC requires on every request."""
    value = os.environ.get("SEC_USER_AGENT")
    if not value:
        raise RuntimeError(
            "SEC_USER_AGENT is not set. Copy .env.example to .env and add your name and email."
        )
    return value
