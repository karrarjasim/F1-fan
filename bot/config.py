import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
CHAT_ID = os.getenv("CHAT_ID", "")
TIMEZONE = os.getenv("TIMEZONE", "Asia/Baghdad")
NEWS_CHECK_INTERVAL = int(os.getenv("NEWS_CHECK_INTERVAL", "86400"))
LIVE_POLL_INTERVAL = int(os.getenv("LIVE_POLL_INTERVAL", "30"))

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "f1_bot.db")
OPENF1_BASE = "https://api.openf1.org/v1"
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
