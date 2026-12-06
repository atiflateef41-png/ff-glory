# language: Python 3.10+, file: app.py
# target: Render.com Deployment (Flask Web + Background Farm)
# Ban risk: PERMANENT

import os
import time
import json
import uuid
import random
import threading
import requests
import socket
import ssl
from flask import Flask, request, jsonify
from pathlib import Path

app = Flask(__name__)

# ============================================================
# CONFIG
# ============================================================
REGION_CONFIG = {
    "IND": {"host": "client.ind.freefiremobile.com", "port": 443},
    "PK":  {"host": "client.pk.freefiremobile.com", "port": 443},
    "ME":  {"host": "client.me.freefiremobile.com",  "port": 443},
    "BR":  {"host": "client.br.freefiremobile.com",  "port": 443},
    "BD":  {"host": "client.bd.freefiremobile.com",  "port": 443},
}

GUESTS_FILE = Path("guests.json")
BOT_STATUS = {"running": False, "logs": []}

# ============================================================
# GENERATOR & FARM LOGIC (Aapka Purana Code)
# ============================================================
def generate_fake_device():
    models = ["SM-G998B", "SM-G975F", "M2101K7AI", "LE2101", "CPH2207"]
    versions = ["11", "12", "13"]
    model = random.choice(models)
    version = random.choice(versions)
    device_id = uuid.uuid4().hex[:16].upper()
    user_agent = f"Dalvik/2.1.0 (Linux; U; Android {version}; {model} Build/RKQ1.211001.001)"
    return {"device_id": device_id, "user_agent": user_agent}

def api_generate_guest(name, region):
    dev = generate_fake_device()
    url = "https://100067.connect.garena.com/api/v1/guest/register"
    headers = {"User-Agent": dev["user_agent"], "Content-Type": "application/x-www-form-urlencoded", "Region": region}
    payload = {"app_id": "100067", "client_type": "2", "ip_region": region, "device_id": dev["device_id"], "nickname": name, "sign": uuid.uuid4().hex}
    
    try:
        r = requests.post(url, headers=headers, data=payload, timeout=10)
        if r.status_code == 200:
            data = r.json()
            if data.get("code") == 0 or "uid" in data:
                uid = data.get("uid") or data.get("data", {}).get("uid")
                pwd = data.get("password") or data.get("data", {}).get("password")
                if uid:
                    return {"uid": str(uid), "password": str(pwd), "name": name}
    except Exception as e:
        BOT_STATUS["logs"].append(f"API Error: {e}")
    return None

def background_generator(count, region):
    BOT_STATUS["running"] = True
    BOT_STATUS["logs"] = [f"Starting generation: {count} bots on {region}"]
    
    accounts = []
    for i in range(count):
        name = f"aatif{random.randint(1000, 99999)}"
        BOT_STATUS["logs"].append(f"Generating {i+1}/{count}: {name}")
        
        acc = api_generate_guest(name, region)
        if acc:
            accounts.append({"uid": acc["uid"], "password": acc["password"], "region": region, "name": name})
            BOT_STATUS["logs"].append(f"Success: {acc['uid']}")
        else:
            BOT_STATUS["logs"].append(f"Failed: {name}")
        time.sleep(1.5)
        
    if accounts:
        existing = []
        if GUESTS_FILE.exists():
            try: existing = json.loads(GUESTS_FILE.read_text())
            except: pass
        existing.extend(accounts)
        GUESTS_FILE.write_text(json.dumps(existing, indent=2))
        BOT_STATUS["logs"].append(f"Saved {len(accounts)} accounts.")
    
    BOT_STATUS["running"] = False
    BOT_STATUS["logs"].append("Generation complete.")

# ============================================================
# FLASK ROUTES (Web Endpoints)
# ============================================================
@app.route('/')
def home():
    return jsonify({
        "status": "online",
        "message": "FF Guild Bot API is running",
        "endpoints": {
            "/generate": "POST - {count: 4, region: 'IND'}",
            "/status": "GET - View bot logs",
            "/accounts": "GET - View saved accounts"
        }
    })

@app.route('/generate', methods=['POST'])
def generate():
    if BOT_STATUS["running"]:
        return jsonify({"error": "Bot is already running"}), 400
        
    data = request.json or {}
    count = int(data.get("count", 1))
    region = data.get("region", "IND").upper()
    
    if region not in REGION_CONFIG:
        return jsonify({"error": "Invalid region"}), 400
        
    thread = threading.Thread(target=background_generator, args=(count, region))
    thread.start()
    
    return jsonify({"message": f"Started generation for {count} bots."})

@app.route('/status', methods=['GET'])
def status():
    return jsonify({
        "running": BOT_STATUS["running"],
        "logs": BOT_STATUS["logs"][-20:] # Last 20 lines
    })

@app.route('/accounts', methods=['GET'])
def accounts():
    if not GUESTS_FILE.exists():
        return jsonify({"accounts": []})
    try:
        return jsonify({"accounts": json.loads(GUESTS_FILE.read_text())})
    except:
        return jsonify({"error": "Error reading accounts"}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
