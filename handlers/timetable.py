import io
from datetime import datetime
from openpyxl import load_workbook
from services.database import get_timetable_rows, update_timetable_cell, add_note, get_notes, update_note, delete_note, replace_timetable, get_status, set_status

FREE_KEYWORDS = ["LMS", "Assignment", "assignment"]

def parse_timetable():
    days, slots, entries = get_timetable_rows()
    return days, slots, entries

def get_timetable_text():
    today = datetime.now().strftime("%A").lower()
    days, slots, entries = parse_timetable()

    if not days or not slots:
        return "No timetable found."

    today_rows = []
    for (d, s), act in entries.items():
        if d.lower() == today:
            today_rows.append((s, act))

    if not today_rows:
        return f"📅 <b>{datetime.now().strftime('%A')}'s Timetable</b>\nNothing scheduled today."

    today_rows.sort(key=lambda x: slots.index(x[0]) if x[0] in slots else 999)

    lines = [f"📅 <b>{datetime.now().strftime('%A')}'s Timetable</b>"]
    for slot, activity in today_rows:
        first_line = activity.split("\n")[0]
        emoji = "🟡" if first_line == "LUNCH" else ("🟢" if any(k in activity for k in FREE_KEYWORDS) else "🔴")
        lines.append(f"{emoji} <b>{slot}</b> — {first_line}")

    return "\n".join(lines)

GREETINGS = {
    "hello": ["Hello!", "Hi there!", "Hey! How can I help you?"],
    "hi": ["Hi!", "Hello!", "Hey there!"],
    "hey": ["Hey!", "Hi!", "Hello!"],
    "good morning": ["Good morning!", "Good morning! How can I assist you today?"],
    "good afternoon": ["Good afternoon!", "Good afternoon! What can I do for you?"],
    "good evening": ["Good evening!", "Good evening! How can I help?"],
    "how are you": ["I'm doing great, thanks!", "All good here!", "Doing well, thanks for asking!"],
    "what's up": ["Not much, just hanging out!", "All good! What about you?"],
    "yo": ["Yo!", "Hey there!", "What's up?"],
}

def get_greeting(message):
    msg_lower = message.lower().strip()
    for key, replies in GREETINGS.items():
        if msg_lower.startswith(key) or msg_lower == key:
            import random
            return random.choice(replies)
    return None

def get_status_text():
    return get_status()

def set_status_text(message):
    msg = message.strip()
    replacements = [
        ("I am", "Captain is"), ("i am", "Captain is"),
        ("I'm", "Captain is"), ("i'm", "Captain is"),
        ("I will", "Captain will"), ("i will", "Captain will"),
        ("I'll", "Captain will"), ("i'll", "Captain will"),
        ("I have", "Captain has"), ("i have", "Captain has"),
        ("I've", "Captain has"), ("i've", "Captain has"),
        ("I ", "Captain "), ("i ", "Captain "),
    ]
    for old, new in replacements:
        if msg.startswith(old):
            msg = new + msg[len(old):]
            break
    if msg.lower().startswith("captain captain"):
        msg = msg[8:].strip()
        msg = "Captain " + msg
    set_status(msg)
    return f"✅ Status updated:\n{msg}"

def get_free_slots_text():
    today = datetime.now().strftime("%A").lower()
    days, slots, entries = parse_timetable()

    today_rows = []
    for (d, s), act in entries.items():
        if d.lower() == today:
            today_rows.append((s, act))

    today_rows.sort(key=lambda x: slots.index(x[0]) if x[0] in slots else 999)

    free_rows = []
    for slot, activity in today_rows:
        first_line = activity.split("\n")[0]
        if any(k in activity for k in FREE_KEYWORDS):
            free_rows.append(f"🟢 <b>{slot}</b> — {first_line}")

    if free_rows:
        return f"📅 <b>{datetime.now().strftime('%A')}'s Free Time</b>\n" + "\n".join(free_rows)
    return f"📅 <b>{datetime.now().strftime('%A')}</b>\nNo free time today."

def get_notes_text():
    rows = get_notes()
    if not rows:
        return "📝 No notes yet."
    lines = ["📝 <b>Your Notes</b>"]
    for r in rows:
        day_str = f" ({r['day']})" if r['day'] else ""
        lines.append(f"#{r['id']} [{r['note_date']}{day_str}] {r['content'][:60]}")
    return "\n".join(lines)

def handle_crud(text):
    t = text.lower()
    parts = text.strip().split(maxsplit=2)

    if len(parts) < 2:
        return ("text", "Usage:\n<b>add</b> <note>\n<b>add</b> <day> <time> <activity>\n<b>update</b> Monday 10:00-11:00 Physics\n<b>update note</b> <id> <new text>\n<b>delete note</b> <id>\n<b>remove</b> Monday 10:00-11:00")

    cmd = parts[0].lower()

    # Note-specific CRUD (update note <id> ... / delete note <id>)
    if len(parts) >= 2 and parts[1].lower() == "note":
        if cmd in ["update", "edit"]:
            if len(parts) < 3 or " " not in parts[2]:
                return ("text", "Usage: <b>update note</b> &lt;id&gt; &lt;new text&gt;")
            sub = parts[2].split(maxsplit=1)
            try:
                note_id = int(sub[0])
                if update_note(note_id, sub[1]):
                    return ("text", f"✅ Note #{note_id} updated.")
                return ("text", f"❌ Note #{note_id} not found.")
            except ValueError:
                return ("text", "❌ Invalid note ID.")
        elif cmd in ["remove", "delete"]:
            if len(parts) < 3:
                return ("text", "Usage: <b>delete note</b> &lt;id&gt;")
            try:
                note_id = int(parts[2])
                if delete_note(note_id):
                    return ("text", f"✅ Note #{note_id} deleted.")
                return ("text", f"❌ Note #{note_id} not found.")
            except ValueError:
                return ("text", "❌ Invalid note ID.")
        else:
            return ("text", "Usage:\n<b>update note</b> &lt;id&gt; &lt;new text&gt;\n<b>delete note</b> &lt;id&gt;")

    days, slots, entries = parse_timetable()

    if cmd in ["add", "new", "create"]:
        if len(parts) == 2:
            day = "Today"
            rest = parts[1]
        else:
            day = _resolve_day(parts[1].capitalize())
            rest = parts[2]
        return handle_add(day, rest, slots, entries)

    if len(parts) < 3:
        return ("text", "Usage:\n<b>update</b> Monday 10:00-11:00 Physics\n<b>remove</b> Monday 10:00-11:00\n<b>delete note</b> <id>")

    day = _resolve_day(parts[1].capitalize())
    rest = parts[2]

    if cmd in ["update", "edit"]:
        return handle_update(day, rest, slots, entries)
    elif cmd in ["remove", "delete"]:
        return handle_remove(day, rest, slots, entries)

    return ("text", "Unknown command.")

def _find_slot_index(time_str, time_slots):
    for i, slot in enumerate(time_slots):
        norm = slot.replace(" ", "").replace("-", "–").replace("—", "-")
        if time_str.replace(" ", "").replace("-", "–").replace("—", "-") in norm:
            return i
    return -1

def _resolve_day(day):
    d = day.lower().strip()
    if d == "today":
        return datetime.now().strftime("%A")
    if d == "tomorrow":
        from datetime import timedelta
        return (datetime.now() + timedelta(days=1)).strftime("%A")
    return day

def handle_add(day, rest, time_slots, entries):
    day = _resolve_day(day)

    note = rest.strip()
    date_str = datetime.now().strftime("%Y-%m-%d")

    time_word = None
    for w in note.split():
        if _find_slot_index(w, time_slots) != -1:
            time_word = w
            break

    if time_word:
        slot_idx = _find_slot_index(time_word, time_slots)
        slot = time_slots[slot_idx]
        activity = note.replace(time_word, "", 1).strip()
        if not activity:
            activity = "Lucky Day!"

        update_timetable_cell(day, slot, activity)
        return ("text", f"✅ Updated {day} {slot} → '{activity}'.")

    add_note(day, date_str, note)
    return ("text", f"✅ Note added for {day} ({date_str}):\n{note}")

def handle_update(day, rest, time_slots, entries):
    for i, slot in enumerate(time_slots):
        slot_norm = slot.replace(" ", "").replace("–", "-").replace("—", "-")
        for possible_time in rest.split():
            t_norm = possible_time.replace(" ", "").replace("–", "-").replace("—", "-")
            if t_norm in slot_norm or slot_norm in t_norm:
                activity = rest.replace(possible_time, "", 1).strip()
                if not activity:
                    return ("text", f"❌ No activity provided for {slot}.")
                update_timetable_cell(day, slot, activity)
                return ("text", f"✅ Updated {day} {slot} → '{activity}'.")
    return ("text", f"❌ Time slot not found in '{rest}'. Available: {', '.join(time_slots)}")

def handle_remove(day, rest, time_slots, entries):
    return ("text", "Remove via bot not supported yet. Edit the database directly.")

def handle_file(file_bytes, file_name, is_owner=False):
    VALID_DAYS = {"monday", "tuesday", "wednesday", "thursday", "friday"}
    try:
        wb = load_workbook(io.BytesIO(file_bytes))
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
    except Exception as e:
        return ("text", f"❌ Could not read Excel file: {e}")

    header = None
    for r in rows:
        if r and r[0] and str(r[0]).strip() == "Day":
            header = [str(c).strip() if c else "" for c in r]
            break

    if header:
        if not is_owner:
            return ("text", "❌ Only the captain can update the timetable.")
        time_slots = header[1:]
        new_rows = []
        valid_days_found = set()
        for r in rows:
            day_raw = str(r[0]).strip() if r[0] else ""
            if day_raw.lower() in VALID_DAYS:
                valid_days_found.add(day_raw)
                for i, slot in enumerate(time_slots):
                    if i + 1 < len(r) and r[i + 1] and str(r[i + 1]).strip():
                        new_rows.append((day_raw, slot, str(r[i + 1]).strip()))

        if valid_days_found:
            count = replace_timetable(new_rows)
            days_list = ", ".join(sorted(valid_days_found))
            return ("text", f"📅 Timetable updated! Replaced with {count} entries across: {days_list}")

        return ("text", "❌ No valid days (Mon-Fri) found in the sheet.")

    if not is_owner:
        return ("text", "❌ Only the captain can save files as notes.")

    date_str = datetime.now().strftime("%Y-%m-%d")
    day_name = datetime.now().strftime("%A")
    all_text = []
    for r in rows:
        for cell in r:
            if cell and str(cell).strip():
                all_text.append(str(cell).strip())
    content = " | ".join(all_text) if all_text else f"File: {file_name}"
    content = content[:500]
    add_note(day_name, date_str, content)
    return ("text", f"📄 Saved as note ({date_str}):\n{content[:100]}")
