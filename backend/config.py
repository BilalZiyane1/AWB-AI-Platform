"""
Configuration for the AWB Loan Risk Analyzer.
Centralizes all settings, constants, and environment-based secrets.
"""

import os
from pathlib import Path

# ── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "loan_risk.db"
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

# ── Ollama / Llama 3.2 ──────────────────────────────────────────────────────
OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3.2")
OLLAMA_TEMPERATURE: float = float(os.getenv("OLLAMA_TEMPERATURE", "0.3"))

# ── Email (SMTP) ────────────────────────────────────────────────────────────
SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER: str = os.getenv("SMTP_USER", "")
SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM: str = os.getenv("SMTP_FROM", SMTP_USER or "noreply@awb.ma")

# ── Regulatory constants ────────────────────────────────────────────────────
MAX_LOAN_AMOUNT_CAP: float = 5_000_000.0   # Maximum single-loan cap (MAD)
MIN_INCOME_RATIO: float = 0.33             # Max % of income that can go to loan
MAX_DEBT_TO_INCOME: float = 0.50           # Total debt-to-income ceiling

# ── Risk thresholds ─────────────────────────────────────────────────────────
RISK_LOW_THRESHOLD: int = 80       # score >= 80 → LOW RISK (Approve)
RISK_MEDIUM_THRESHOLD: int = 50    # score >= 50 → MEDIUM RISK (Manual Review)
# Below 50 → HIGH RISK (Reject)

# ── Security ────────────────────────────────────────────────────────────────
ALLOWED_UPLOAD_TYPES: list[str] = ["application/pdf"]
MAX_UPLOAD_SIZE_MB: int = 10
AUDIT_TRUNCATE_LENGTH: int = 500   # Max chars logged for input/output summaries
