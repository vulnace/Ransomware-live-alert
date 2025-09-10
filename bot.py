import os
import time
import json
import threading
import requests
from flask import Flask, jsonify

API_KEY = os.getenv("API_KEY")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
API_URL = "https://api-pro.ransomware.live/victims/recent"
SEEN_IDS_FILE = os.getenv("SEEN_IDS_FILE", "seen_ids.json")
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "30"))  # seconds
WEBHOOK_SLEEP = float(os.getenv("WEBHOOK_SLEEP", "1.0"))  # avoid rate-limit

headers = {"X-API-KEY": API_KEY}
app = Flask(__name__)

# === persistence helpers ===
def ensure_seen_file():
    if not os.path.exists(SEEN_IDS_FILE):
        with open(SEEN_IDS_FILE, "w") as f:
            json.dump([], f)

# === To avoid duplicate alerts ===
def load_seen_ids():
    ensure_seen_file()
    with open(SEEN_IDS_FILE, "r") as f:
        try:
            return set(json.load(f))
        except Exception:
            return set()

def save_seen_ids(ids):
    with open(SEEN_IDS_FILE, "w") as f:
        json.dump(list(ids), f)

# === alerting ===
def send_discord_alert(victim):
    if not WEBHOOK_URL:
        print("No WEBHOOK_URL set, skipping send.")
        return
    message = {
        "content": f"🚨 **New Ransomware Victim Detected!**\n"
                   f"**Name:** {victim.get('name')}\n"
                   f"**Group:** {victim.get('group_name')}\n"
                   f"**Published:** {victim.get('date')}\n"
                   f"**URL:** {victim.get('url') or 'N/A'}"
    }
    try:
        r = requests.post(WEBHOOK_URL, json=message, timeout=10)
        if r.status_code not in (200, 204):
            print(f"❌ Webhook failed: {r.status_code} {r.text}")
        else:
            print(f"✅ Alert sent for: {victim.get('name')}")
    except Exception as e:
        print("❌ Exception sending webhook:", e)
    time.sleep(WEBHOOK_SLEEP)

# === polling ===
def check_new_victims():
    seen_ids = load_seen_ids()
    try:
        r = requests.get(API_URL, headers=headers, timeout=10)
        if r.status_code != 200:
            print("❌ API Error:", r.status_code, r.text)
            return
        data = r.json()
        victims = data.get("data", data)  # handle list or dict-with-data
        new_ids = set()
        for v in victims:
            vid = v.get("id")
            if vid and vid not in seen_ids:
                send_discord_alert(v)
                new_ids.add(vid)
        if new_ids:
            seen_ids.update(new_ids)
            save_seen_ids(seen_ids)
    except Exception as e:
        print("❌ Exception in check_new_victims:", e)

def background_loop():
    print("Background loop started, polling every", POLL_INTERVAL, "seconds")
    while True:
        try:
            check_new_victims()
        except Exception as e:
            print("Background loop exception:", e)
        time.sleep(POLL_INTERVAL)

# === health endpoint (so Render or any other services treats this as a web service:) ===
@app.route("/")
def health():
    count = len(load_seen_ids())
    return jsonify({"status": "ok", "seen_ids": count})

if __name__ == "__main__":
    t = threading.Thread(target=background_loop, daemon=True)
    t.start()
    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port)