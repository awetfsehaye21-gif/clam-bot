import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from db import (
    init_db, get_user, create_user, update_phone,
    add_balance, deduct_balance, get_agents,
    add_transaction, get_user_transactions
)

app = Flask(__name__)
CORS(app)

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({"status": "ok"})

@app.route('/api/user/<int:tg_id>', methods=['GET'])
def api_get_user(tg_id):
    u = get_user(tg_id)
    if not u:
        return jsonify({"error": "not found"}), 404
    return jsonify({
        "tg_id": u["tg_id"],
        "username": u["username"],
        "first_name": u["first_name"],
        "phone": u["phone"],
        "bet_id": u["bet_id"],
        "balance": u["balance"],
        "approved": u["approved"],
        "welcome_msg": u["welcome_msg"]
    })

@app.route('/api/user', methods=['POST'])
def api_create_user():
    d = request.json
    u = create_user(d["tg_id"], d.get("username",""), d.get("first_name",""))
    return jsonify({"tg_id": u["tg_id"], "bet_id": u["bet_id"], "approved": u["approved"]})

@app.route('/api/phone', methods=['POST'])
def api_set_phone():
    d = request.json
    update_phone(d["tg_id"], d["phone"])
    return jsonify({"ok": True})

@app.route('/api/agents', methods=['GET'])
def api_agents():
    a = get_agents()
    return jsonify([{"username": x["username"], "agent_id": x["agent_id"], "name": x["name"]} for x in a])

@app.route('/api/transaction', methods=['POST'])
def api_add_transaction():
    d = request.json
    tid = add_transaction(
        d["tg_id"], d["type"], d["amount"],
        d.get("method",""), d.get("agent",""),
        d.get("agent_id",""), d.get("phone","")
    )
    return jsonify({"transaction_id": tid, "status": "pending"})

@app.route('/api/transactions/<int:tg_id>', methods=['GET'])
def api_transactions(tg_id):
    t = get_user_transactions(tg_id)
    return jsonify([{
        "id": x["id"], "type": x["type"], "amount": x["amount"],
        "method": x["method"], "agent": x["agent"], "status": x["status"],
        "created_at": x["created_at"]
    } for x in t])

@app.route('/api/balance', methods=['POST'])
def api_balance():
    d = request.json
    if d["action"] == "add":
        add_balance(d["tg_id"], d["amount"])
    elif d["action"] == "deduct":
        deduct_balance(d["tg_id"], d["amount"])
    return jsonify({"ok": True})

@app.route('/api/withdraw', methods=['POST'])
def api_withdraw():
    d = request.json
    u = get_user(d["tg_id"])
    if not u:
        return jsonify({"error": "user not found"}), 404
    if d["amount"] > u["balance"]:
        return jsonify({"error": "insufficient balance"}), 400
    deduct_balance(d["tg_id"], d["amount"])
    tid = add_transaction(
        d["tg_id"], "withdraw", d["amount"],
        d.get("method",""), d.get("agent",""),
        d.get("agent_id",""), d.get("phone","")
    )
    return jsonify({"transaction_id": tid, "status": "pending", "new_balance": u["balance"] - d["amount"]})

if __name__ == '__main__':
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
