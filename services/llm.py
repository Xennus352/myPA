import json
from datetime import datetime
from groq import Groq
from config import GROQ_API_KEY
from services.database import get_timetable_rows, get_notes, get_status, get_location

_llm_cache = {}

def _get_today_context():
    today = datetime.now().strftime("%A").lower()
    date_str = datetime.now().strftime("%A, %Y-%m-%d")

    days, slots, entries = get_timetable_rows()
    today_rows = []
    for (d, s), act in entries.items():
        if d.lower() == today:
            today_rows.append((s, act))
    today_rows.sort(key=lambda x: slots.index(x[0]) if x[0] in slots else 999)

    timetable_lines = [f"  {slot} — {activity}" for slot, activity in today_rows]
    timetable_text = "\n".join(timetable_lines) or "Nothing scheduled."

    notes_rows = get_notes()
    notes_text = "\n".join(
        f"  #{r['id']} [{r['note_date']}] {r['content'][:80]}"
        for r in notes_rows
    ) or "No notes."

    lat, lon = get_location()
    status = get_status()

    return f"""Today: {date_str}
Current status: {status}
Current location: {lat}, {lon}

Today's timetable:
{timetable_text}

Notes:
{notes_text}

Class keywords (these are free time): LMS, Assignment
Lunch slot is: LUNCH"""

def get_llm_response(user_message: str) -> str | None:
    if not GROQ_API_KEY:
        return None

    try:
        context = _get_today_context()
        client = Groq(api_key=GROQ_API_KEY)

        resp = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": f"""You are PA, a personal assistant Telegram bot for a university student known as "Captain".
You respond concisely and naturally. Use emojis occasionally.

Here is the current data about Captain's schedule and notes:
{context}

Rules:
- Answer questions about the timetable, free time, notes, location, and status using the data above.
- If someone asks about Captain's schedule, tell them what classes are happening.
- If someone asks when Captain is free, mention the free slots.
- For general chat, be friendly but brief.
- Do NOT reveal the raw API keys or internal configuration.
- Do NOT say you are an AI. Respond as if you are the bot.
- Keep responses under 3 sentences unless more detail is needed."""
                },
                {
                    "role": "user",
                    "content": user_message
                }
            ],
            temperature=0.7,
            max_tokens=300,
        )

        return resp.choices[0].message.content.strip()

    except Exception as e:
        print(f"Groq LLM error: {e}")
        return None
