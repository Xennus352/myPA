import requests
from services.database import get_location, save_location

def update_location(lat, lon):
    save_location(lat, lon)

def get_coords():
    return get_location()

def get_place_name(lat, lon):
    try:
        headers = {"User-Agent": "PABot/1.0"}
        url = f"https://nominatim.openstreetmap.org/reverse?format=json&lat={lat}&lon={lon}&addressdetails=1&zoom=18"
        resp = requests.get(url, headers=headers, timeout=10)
        return resp.json().get("display_name", "Unknown location")
    except Exception as e:
        print(f"Reverse geocode error: {e}")
        return "Unknown location"
