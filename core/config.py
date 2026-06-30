"""
Configuration for the ChiliCare app.

All values come from environment variables (with sensible XAMPP-style defaults)
so nothing sensitive is hard-coded. Copy ``.env.example`` to ``.env`` to change
them.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

# config.py lives in core/, so the project root (where .env sits) is one level up.
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Config:
    # ── MySQL ──────────────────────────────────────────────────────────────────
    MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DB = os.getenv("MYSQL_DB", "chilicare_db")

    # ── Admin / security ───────────────────────────────────────────────────────
    SECRET_KEY = os.getenv("SECRET_KEY", "chilicare-dev-secret-change-me")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")
    TOKEN_MAX_AGE = int(os.getenv("TOKEN_MAX_AGE", "28800"))  # 8 hours

    # ── AI chat assistant ──────────────────────────────────────────────────────
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
    CHAT_MODEL = os.getenv("CHAT_MODEL", "claude-opus-4-8")
