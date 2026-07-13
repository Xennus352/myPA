import time, os
from config import OWNER_ID
from bot.telegram import get_updates, send_message, send_location, download_file
from bot.router import auto_answer
from handlers.location import update_location
from handlers.timetable import handle_file
from services.database import init_db

def process_update(update):
    msg = update.get("business_message") or update.get("message")
    if not msg:
        return

    connection_id = msg.get("business_connection_id")
    chat_id = msg["chat"]["id"]
    message_id = msg["message_id"]
    is_owner = (chat_id == OWNER_ID)

    loc = msg.get("location")
    if loc:
        update_location(loc["latitude"], loc["longitude"])
        print(f"📍 Location updated")

    doc = msg.get("document")
    if doc:
        file_name = doc.get("file_name", "")
        if file_name.lower().endswith((".xlsx", ".xls")):
            print(f"📄 Excel file: {file_name}")
            file_bytes = download_file(doc["file_id"])
            if file_bytes:
                answer_type, *data = handle_file(file_bytes, file_name, is_owner)
                send_message(chat_id, data[0], reply_to=message_id, connection_id=connection_id)
                print(f"🤖 {answer_type}: {data}")
            else:
                send_message(chat_id, "❌ Failed to download file.", reply_to=message_id, connection_id=connection_id)
            return
        send_message(chat_id, f"📄 Received: {file_name}. Send .xlsx files to update timetable.", reply_to=message_id, connection_id=connection_id)
        return

    text = msg.get("text")
    if not text:
        return

    result = auto_answer(text, is_owner)
    if result is None:
        return

    answer_type, *data = result
    print(f"🤖 {answer_type}: {data}")

    if answer_type == "location":
        lat, lon, place = data
        send_location(chat_id, lat, lon, reply_to=message_id, connection_id=connection_id)
        send_message(chat_id, f"📍 {place}", reply_to=message_id, connection_id=connection_id)
    else:
        send_message(chat_id, data[0], reply_to=message_id, connection_id=connection_id)

print("PA Bot is running...")
print("Initializing database pool...")
try:
    init_db()
    print("Database pool ready.")
    from services.database import get_timetable_rows, get_notes
    print("Warming cache...")
    get_timetable_rows()
    get_notes()
    print("Cache warmed.")
except Exception as e:
    print(f"Database init error (will retry on first query): {e}")

offset = 0

while True:
    try:
        resp = get_updates(offset)
        if resp is None:
            time.sleep(2)
            continue
        data = resp.json()
        if data.get("ok"):
            for result in data["result"]:
                process_update(result)
            if data["result"]:
                offset = data["result"][-1]["update_id"] + 1
    except Exception as e:
        print(f"Error: {e}")
        time.sleep(2)
