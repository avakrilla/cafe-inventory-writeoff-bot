import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "bot.db"

load_dotenv(BASE_DIR / ".env")

BOT_TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = os.getenv("OWNER_ID")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN не задан в .env")

if not OWNER_ID:
    raise RuntimeError("OWNER_ID не задан в .env")

OWNER_ID = int(OWNER_ID)

TIMEZONE = "Europe/Moscow"
REPORT_HOUR = 20
REPORT_MINUTE = 0

REPORT_ACCESS_USER_ID = int(os.getenv("REPORT_ACCESS_USER_ID", "0"))
