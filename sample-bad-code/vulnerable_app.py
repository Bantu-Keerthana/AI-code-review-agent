"""Sample vulnerable web app — DO NOT use in production.

This file contains intentional security, performance, reliability,
and style issues for testing the AI Code Review Agent.
"""

import os
import sqlite3
import pickle
import subprocess
from flask import Flask, request, jsonify

app = Flask(__name__)

# ❌ SECURITY: Hardcoded credentials
DATABASE_PASSWORD = "admin123"
API_SECRET_KEY = "sk-live-abc123def456ghi789"
ADMIN_TOKEN = "super_secret_token_do_not_share"


def get_db():
    return sqlite3.connect("app.db")


# ❌ SECURITY: SQL injection via string concatenation
@app.route("/users")
def search_users():
    name = request.args.get("name", "")
    db = get_db()
    query = "SELECT * FROM users WHERE name = '" + name + "'"
    results = db.execute(query).fetchall()
    return jsonify(results)


# ❌ SECURITY: Command injection
@app.route("/ping")
def ping_host():
    host = request.args.get("host")
    result = subprocess.run(f"ping -c 1 {host}", shell=True, capture_output=True)
    return result.stdout.decode()


# ❌ SECURITY: XSS — unescaped user input
@app.route("/greet")
def greet():
    name = request.args.get("name", "World")
    return f"<h1>Hello, {name}!</h1>"


# ❌ SECURITY: Insecure deserialization
@app.route("/load", methods=["POST"])
def load_data():
    data = pickle.loads(request.data)
    return jsonify({"status": "loaded", "keys": list(data.keys())})


# ❌ PERFORMANCE: N+1 query inside loop
@app.route("/reports")
def generate_reports():
    db = get_db()
    users = db.execute("SELECT id FROM users").fetchall()
    reports = []
    for user in users:
        orders = db.execute(
            f"SELECT * FROM orders WHERE user_id = {user[0]}"
        ).fetchall()
        reports.append({"user": user[0], "orders": len(orders)})
    return jsonify(reports)


# ❌ PERFORMANCE: O(n²) when a set lookup would work
def find_duplicates(items):
    duplicates = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if items[i] == items[j] and items[i] not in duplicates:
                duplicates.append(items[i])
    return duplicates


# ❌ RELIABILITY: Bare except swallows all errors
def process_payment(amount, card_number):
    try:
        charge = external_payment_api(amount, card_number)
        return charge
    except:
        return None


# ❌ RELIABILITY: No timeout on external call
def fetch_exchange_rate(currency):
    import requests
    resp = requests.get(f"https://api.rates.com/{currency}")
    return resp.json()["rate"]


# ❌ RELIABILITY: Resource leak — connection never closed
def get_all_products():
    conn = sqlite3.connect("products.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products")
    return cursor.fetchall()


# ❌ RELIABILITY: Division by zero not handled
def calculate_average(scores):
    total = sum(scores)
    return total / len(scores)


# ❌ STYLE: Magic numbers, unclear naming
def calc(x):
    if x > 86400:
        return x * 0.0328 + 17.5
    return x * 0.0411


# ❌ STYLE: Dead code
def deprecated_login(user, pw):
    # TODO: remove this
    pass

def also_unused():
    return 42


def external_payment_api(amount, card):
    """Stub for external API."""
    return {"status": "ok", "amount": amount}


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0")
