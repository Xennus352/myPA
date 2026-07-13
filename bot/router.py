from config import LOCATION_KEYWORDS, TIMETABLE_KEYWORDS, FREE_KEYWORDS, CRUD_KEYWORDS, NOTES_KEYWORDS, SET_STATUS_KEYWORDS
from handlers.location import get_coords, get_place_name
from handlers.timetable import get_timetable_text, get_free_slots_text, handle_crud, get_notes_text, get_status_text, set_status_text, get_greeting
from services.database import is_status_free
from services.llm import get_llm_response

def auto_answer(message, is_owner=False):
    msg_lower = message.lower()

    greeting = get_greeting(message)
    if greeting:
        return ("text", greeting)

    for kw in SET_STATUS_KEYWORDS:
        if kw in msg_lower:
            if not is_owner:
                return ("text", "❌ Only the captain can change the status.")
            parts = message.strip().split(maxsplit=2)
            status_msg = parts[2] if len(parts) >= 3 else ""
            if status_msg:
                return ("text", set_status_text(status_msg))
            return ("text", "Usage: <b>set status</b> &lt;message&gt;")

    if not is_owner and is_status_free():
        return None

    for kw in LOCATION_KEYWORDS:
        if kw in msg_lower:
            lat, lon = get_coords()
            place = get_place_name(lat, lon)
            return ("location", lat, lon, place)

    for kw in CRUD_KEYWORDS:
        if kw in msg_lower:
            action_word = message.strip().split()[0].lower() if message.strip().split() else ""
            if action_word in ["add", "update", "edit", "remove", "delete", "new", "create"]:
                if not is_owner:
                    return ("text", "❌ Only the captain can add, update or delete notes.")
                return handle_crud(message)

    for kw in TIMETABLE_KEYWORDS:
        if kw in msg_lower:
            return ("text", get_timetable_text())

    for kw in FREE_KEYWORDS:
        if kw in msg_lower:
            return ("text", get_free_slots_text())

    for kw in NOTES_KEYWORDS:
        if kw in msg_lower:
            return ("text", get_notes_text())

    llm_reply = get_llm_response(message)
    if llm_reply:
        return ("text", llm_reply)
    return ("text", get_status_text())
