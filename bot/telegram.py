import requests
from config import BASE_URL, BOT_TOKEN

FILE_BASE_URL = f"https://api.telegram.org/file/bot{BOT_TOKEN}"

def send_message(chat_id, text, parse_mode="HTML", reply_to=None, connection_id=None):
    params = {"chat_id": chat_id, "text": text, "parse_mode": parse_mode}
    if reply_to:
        params["reply_to_message_id"] = reply_to
    if connection_id:
        params["business_connection_id"] = connection_id
    try:
        return requests.post(f"{BASE_URL}/sendMessage", data=params, timeout=10)
    except requests.RequestException as e:
        print(f"send_message error: {e}")
        return None

def send_location(chat_id, lat, lon, reply_to=None, connection_id=None):
    params = {"chat_id": chat_id, "latitude": lat, "longitude": lon}
    if reply_to:
        params["reply_to_message_id"] = reply_to
    if connection_id:
        params["business_connection_id"] = connection_id
    try:
        return requests.post(f"{BASE_URL}/sendLocation", data=params, timeout=10)
    except requests.RequestException as e:
        print(f"send_location error: {e}")
        return None

def get_updates(offset):
    params = {"offset": offset, "timeout": 5, "allowed_updates": ["message", "business_message", "business_connection"]}
    try:
        return requests.post(f"{BASE_URL}/getUpdates", json=params, timeout=10)
    except requests.RequestException as e:
        print(f"get_updates error: {e}")
        return None

def get_file_path(file_id):
    try:
        resp = requests.post(f"{BASE_URL}/getFile", json={"file_id": file_id}, timeout=10)
        data = resp.json()
        if data.get("ok"):
            return data["result"]["file_path"]
    except Exception as e:
        print(f"getFile error: {e}")
    return None

def download_file(file_id):
    file_path = get_file_path(file_id)
    if not file_path:
        return None
    try:
        resp = requests.get(f"{FILE_BASE_URL}/{file_path}", timeout=15)
        return resp.content
    except Exception as e:
        print(f"download_file error: {e}")
        return None
