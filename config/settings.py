"""
Centralized configuration — loads all secrets from .env
Every module imports from here, never directly from os.environ.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the nova-ecosystem root
_ENV_PATH = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path=_ENV_PATH)

def _require(key: str) -> str:
    val = os.getenv(key)
    if not val:
        raise EnvironmentError(
            f"Missing required environment variable: {key}\n"
            f"Copy nova-ecosystem/.env.example to nova-ecosystem/.env and fill it in."
        )
    return val

# ── Anthropic ──────────────────────────────────────────────────────────────
ANTHROPIC_API_KEY: str = _require("ANTHROPIC_API_KEY")
CLAUDE_MODEL: str = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")

# ── GitHub ─────────────────────────────────────────────────────────────────
GITHUB_TOKEN: str = _require("GITHUB_TOKEN")

# ── Alpaca (Trading) ───────────────────────────────────────────────────────
ALPACA_API_KEY: str = os.getenv("ALPACA_API_KEY", "")
ALPACA_SECRET_KEY: str = os.getenv("ALPACA_SECRET_KEY", "")
ALPACA_BASE_URL: str = os.getenv("ALPACA_BASE_URL", "https://paper-api.alpaca.markets")
TRADING_MODE: str = os.getenv("TRADING_MODE", "PAPER")  # "PAPER" or "LIVE"

# ── Email / SendGrid ───────────────────────────────────────────────────────
SENDGRID_API_KEY: str = os.getenv("SENDGRID_API_KEY", "")
FROM_EMAIL: str = os.getenv("FROM_EMAIL", "frank@novadevautomation.com")
FROM_NAME: str = os.getenv("FROM_NAME", "Frank @ Nova Dev Automation")

# ── Trading Bot Thresholds ─────────────────────────────────────────────────
REQUIRED_WIN_RATE: float = float(os.getenv("REQUIRED_WIN_RATE", "0.65"))
REQUIRED_TRADE_COUNT: int = int(os.getenv("REQUIRED_TRADE_COUNT", "200"))
MAX_ALLOWED_DRAWDOWN: float = float(os.getenv("MAX_ALLOWED_DRAWDOWN", "0.15"))
MAX_RISK_PER_TRADE: float = float(os.getenv("MAX_RISK_PER_TRADE", "0.02"))
MAX_DAILY_DRAWDOWN: float = float(os.getenv("MAX_DAILY_DRAWDOWN", "0.10"))
MAX_OPEN_POSITIONS: int = int(os.getenv("MAX_OPEN_POSITIONS", "5"))

# ── GitHub Scanner ─────────────────────────────────────────────────────────
SCANNER_MIN_STARS: int = int(os.getenv("SCANNER_MIN_STARS", "1000"))
SCANNER_TOP_N: int = int(os.getenv("SCANNER_TOP_N", "20"))
SCANNER_RESCAN_INTERVAL_DAYS: int = int(os.getenv("SCANNER_RESCAN_INTERVAL_DAYS", "7"))

# ── Paths ──────────────────────────────────────────────────────────────────
ROOT_DIR = Path(__file__).parent.parent
LOGS_DIR = ROOT_DIR / "logs"
DATA_DIR = ROOT_DIR / "data"
ACTIVATED_REPOS_DIR = ROOT_DIR / "activated_repos"
PDF_OUTPUT_DIR = ROOT_DIR / "part1_pdf_guide" / "output"
GITHUB_SKILLS_MEMORY_PATH = ROOT_DIR / "github_scanner" / "GITHUB_SKILLS_MEMORY.md"
DB_PATH = ROOT_DIR / "data" / "nova.db"

# ── App flags ──────────────────────────────────────────────────────────────
DRY_RUN: bool = os.getenv("DRY_RUN", "false").lower() == "true"
