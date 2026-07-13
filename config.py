import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN") or "8983939811:AAEWtwa3ybVDVeQjeHZYehYJRL-QDkD87fM"
BASE_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"

DATABASE_URL = os.getenv("DATABASE_URL") or "postgresql://neondb_owner:npg_kUfnBPcNi9O3@ep-aged-sunset-atmsw5vn-pooler.c-9.us-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require&connect_timeout=10"

LOCATION_KEYWORDS = ["location", "where", "gps", "map", "address"]
TIMETABLE_KEYWORDS = ["schedule", "timetable", "timetables"]
FREE_KEYWORDS = ["free", "when", "time", "busy", "available", "freetime"]
CRUD_KEYWORDS = ["add", "update", "edit", "remove", "delete", "new", "create"]
NOTES_KEYWORDS = ["notes", "mynotes", "list notes"]
SET_STATUS_KEYWORDS = ["set status", "set my status", "status set"]

OWNER_ID = int(os.getenv("OWNER_ID") or "5458464856")

GROQ_API_KEY = os.getenv("GROQ_API_KEY") or ""

STATE_FILE = "current_location.json"
