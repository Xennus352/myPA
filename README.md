# PA Bot — Personal Assistant Telegram Bot

A Python-based Telegram bot that acts as a **personal assistant** — manages your timetable, tracks your location, stores notes, and sets a dynamic status so people know what you're up to.

Built for a university student ("Captain") running 24/7 on a server with a PostgreSQL database (Neon.tech).

---

## Features

### 👑 Owner Only

| Command / Action | What It Does |
|---|---|
| `set status <message>` | Updates bot status ("I am" → "Captain is" automatically) |
| `add <day> <time> <activity>` | Add a timetable entry |
| `add <note text>` | Add a note (saved with today's date) |
| `update <day> <time> <activity>` | Update a timetable cell |
| `update note <id> <new text>` | Edit a saved note |
| `delete note <id>` | Remove a note |
| Upload `.xlsx` (with "Day" header) | **Replace** entire timetable |
| Upload any other file | Save file content as a note |

### 👤 Public (Anyone)

| Message | What It Does |
|---|---|
| `schedule` / `timetable` | Shows **today's** timetable with color-coded activities |
| `free` / `when` / `available` | Shows **free time slots** today (LMS/Assignment periods) |
| `location` / `where` / `gps` | Sends current location pin + place name |
| `notes` / `mynotes` / `list notes` | Lists all saved notes |
| `hi` / `hello` / `good morning` etc. | Returns a friendly greeting |
| *Any other message* | LLM-powered reply about schedule, notes, location, or general chat |
| *Fallback* | Current bot status if LLM unavailable (e.g. "Captain is in a meeting") |

### Behavior Notes

- **Status contains "free"** → bot silently ignores all non-owner messages (except greetings). Perfect for when you're free.
- **Greetings** always work regardless of status.
- **Location sharing** — when you share a live location in chat, the bot saves it automatically. Anyone can then ask `location` to see where you are.
- **Excel upload** — the bot checks for a header row starting with "Day". If found, it replaces the timetable wholesale. Otherwise saves as a note.
- **Default status** is `"Captain is busy now!"`.

---

## Quick Start

### Prerequisites

- Python 3.14+
- A Telegram bot token (from [@BotFather](https://t.me/BotFather))
- A PostgreSQL database (Neon, Supabase, or local)

### Setup

```bash
# Clone the repo
git clone <repo-url>
cd pa

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure — copy .env.example to .env and fill in your values
cp .env.example .env
# Then edit .env with your BOT_TOKEN, DATABASE_URL, and OWNER_ID

# Run
python3 main.py
```

### Configuration (`config.py`)

| Variable | What to Set |
|---|---|
| `BOT_TOKEN` | Your Telegram bot token from BotFather |
| `DATABASE_URL` | PostgreSQL connection string |
| `OWNER_ID` | Your Telegram user ID (numeric) |
| `LOCATION_KEYWORDS` | Triggers for location response |
| `TIMETABLE_KEYWORDS` | Triggers for timetable display |
| `FREE_KEYWORDS` | Triggers for free-slot display |
| `CRUD_KEYWORDS` | Triggers for add/update/delete |
| `NOTES_KEYWORDS` | Triggers for notes list |
| `SET_STATUS_KEYWORDS` | Triggers for status update |

> **Security:** Secrets are loaded from `.env` first, with hardcoded fallbacks in `config.py`. Copy `.env.example` to `.env` and fill in your values — **never commit `.env`** to git.

---

## Database Schema

Four tables are created automatically on first run:

### `timetable`
| Column | Type | Notes |
|---|---|---|
| `day` | TEXT | Mon–Fri |
| `time_slot` | TEXT | e.g. `09:00-10:00` |
| `activity` | TEXT | Class name or "LMS" / "LUNCH" |

Primary key: `(day, time_slot)`

### `location`
| Column | Type |
|---|---|
| `id` | SERIAL PK |
| `lat` / `lon` | DOUBLE PRECISION |
| `updated_at` | TIMESTAMP |

### `notes`
| Column | Type |
|---|---|
| `id` | SERIAL PK |
| `day` | TEXT |
| `note_date` | TEXT |
| `content` | TEXT |
| `created_at` | TIMESTAMP |

### `bot_status`
| Column | Type |
|---|---|
| `id` | SERIAL PK (always 1) |
| `message` | TEXT |
| `updated_at` | TIMESTAMP |

---

## Project Structure

```
pa/
├── main.py                    # Entry point — polling loop
├── config.py                  # Tokens, keywords, constants
├── .env                       # Secrets (git-ignored)
├── .env.example               # Template for .env
├── bot/
│   ├── router.py              # Message routing logic
│   └── telegram.py            # Telegram API wrapper
├── handlers/
│   ├── location.py            # Location save + reverse geocode
│   └── timetable.py           # Timetable, notes, status, CRUD, file upload
├── services/
│   ├── database.py            # PostgreSQL pool, schema, queries, cache
│   └── llm.py                 # Groq LLM integration (smart replies)
├── timetable.xlsx             # Source timetable (replace via bot)
├── greetings_dataset.json     # ~460 greeting-response pairs (unused, for future use)
├── requirements.txt           # requests, openpyxl, psycopg2-binary, python-dotenv
└── pyproject.toml             # Project metadata (uv)
```

---

## Message Routing Priority

When the bot receives a text message, it checks in this order:

1. **Greeting** → respond with random greeting
2. **Set status** → owner only, update status
3. **Free-status guard** → if status contains "free" and sender is NOT owner → **silently ignore**
4. **Location keywords** → send location pin
5. **CRUD keywords** → owner only, add/update/delete
6. **Timetable keywords** → show today's schedule
7. **Free-time keywords** → show today's free slots
8. **Notes keywords** → list all notes
9. **Fallback** → return current status text

---

## How It Helps

- **Classmates** can check your schedule without asking — just message the bot.
- **Friends** can see your location or status to know if you're free.
- **You** can update your timetable from a spreadsheet, store quick notes, and set your availability in one command.

---

## Deployment

Run persistently with `nohup` or a process manager:

```bash
nohup python3 main.py >> bot.log 2>&1 &
```

The bot uses long-polling (`getUpdates`) — no webhooks required. It automatically reconnects on errors.
