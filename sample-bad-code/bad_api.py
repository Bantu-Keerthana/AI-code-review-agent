"""Sample poorly written REST API — DO NOT use in production.

Contains intentional security, reliability, performance, and style issues
for testing the AI Code Review Agent.
"""

import json
import requests
from flask import Flask, request, jsonify, make_response

app = Flask(__name__)

# ❌ SECURITY: Hardcoded database credentials
DB_HOST = "prod-db.internal.company.com"
DB_USER = "root"
DB_PASS = "P@ssw0rd!2024"

# ❌ SECURITY: No authentication on admin endpoints
@app.route("/admin/delete-user/<user_id>", methods=["DELETE"])
def delete_user(user_id):
    # Anyone can delete any user — no auth check
    db = get_db()
    db.execute(f"DELETE FROM users WHERE id = {user_id}")
    db.commit()
    return jsonify({"deleted": user_id})


@app.route("/admin/config", methods=["POST"])
def update_config():
    # No authorization, no input validation
    new_config = request.json
    save_config(new_config)
    return jsonify({"status": "updated"})


# ❌ RELIABILITY: No error handling at all
@app.route("/api/weather/<city>")
def get_weather(city):
    resp = requests.get(f"https://weather-api.example.com/v1/{city}")
    data = resp.json()
    return jsonify({
        "temp": data["main"]["temp"],
        "desc": data["weather"][0]["description"],
    })


# ❌ RELIABILITY: No timeout, no retry
@app.route("/api/translate", methods=["POST"])
def translate():
    text = request.json["text"]
    target = request.json["lang"]
    resp = requests.post(
        "https://translate-api.example.com/v2/translate",
        json={"q": text, "target": target},
    )
    return jsonify(resp.json())


# ❌ PERFORMANCE: Returns entire table, no pagination
@app.route("/api/logs")
def get_logs():
    db = get_db()
    all_logs = db.execute("SELECT * FROM audit_logs").fetchall()
    return jsonify(all_logs)


# ❌ PERFORMANCE: Fetches all then filters in Python
@app.route("/api/users/active")
def get_active_users():
    db = get_db()
    all_users = db.execute("SELECT * FROM users").fetchall()
    active = [u for u in all_users if u["status"] == "active"]
    return jsonify(active)


# ❌ STYLE: Terrible naming
@app.route("/api/p", methods=["POST"])
def p():
    d = request.json
    r = proc(d)
    return jsonify(r)


def proc(d):
    x = d.get("v", 0)
    y = d.get("q", 1)
    return {"a": x * y, "b": x + y}


# ❌ RELIABILITY: Swallows errors silently, logs nothing
@app.route("/api/webhook", methods=["POST"])
def handle_webhook():
    try:
        payload = request.json
        process_event(payload["event_type"], payload["data"])
    except Exception:
        pass
    return "", 200


def process_event(event_type, data):
    # Stub
    pass


def get_db():
    """Stub database connection."""
    return None


def save_config(config):
    """Stub config saver."""
    with open("/etc/app/config.json", "w") as f:
        json.dump(config, f)


if __name__ == "__main__":
    app.run(debug=True)
