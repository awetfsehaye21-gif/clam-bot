
import sqlite3
from datetime import datetime

DB = "enbla.db"

def conn():
    c = sqlite3.connect(DB, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c

def now():
    return datetime.now().isoformat()

def init_db():
    c = conn()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(
        tg_id INTEGER PRIMARY KEY,
        username TEXT,
        first_name TEXT,
        phone TEXT,
        bet_id TEXT UNIQUE,
        balance REAL DEFAULT 0,
        referrals INTEGER DEFAULT 0,
        invited_by INTEGER,
        approved INTEGER DEFAULT 0,
        welcome_msg TEXT,
        created_at TEXT
    );

    CREATE TABLE IF NOT EXISTS transactions(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tg_id INTEGER,
        type TEXT,
        amount REAL,
        method TEXT,
        agent TEXT,
        agent_id TEXT,
        phone TEXT,
        status TEXT DEFAULT 'pending',
        created_at TEXT,
        processed_at TEXT
    );

    CREATE TABLE IF NOT EXISTS agents(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        agent_id TEXT UNIQUE,
        name TEXT,
        created_at TEXT
    );

    CREATE TABLE IF NOT EXISTS tickets(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tg_id INTEGER,
        message TEXT,
        status TEXT DEFAULT 'open',
        reply TEXT,
        created_at TEXT,
        replied_at TEXT
    );
    """)
    agents = [
        ('@awetfsehaye1', 'AG001', 'Agent A'),
        ('@awetfsehaye', 'AG002', 'Agent B'),
        ('@Enblabet', 'AG003', 'Agent C'),
        ('@Aaron_The_KV', 'AG004', 'Agent D')
    ]
    for a in agents:
        c.execute("INSERT OR IGNORE INTO agents(username, agent_id, name, created_at) VALUES(?,?,?,?)",
                  (a[0], a[1], a[2], now()))
    c.commit()
    c.close()

def get_user(tg_id):
    c = conn()
    r = c.execute("SELECT * FROM users WHERE tg_id=?", (tg_id,)).fetchone()
    c.close()
    return r

def create_user(tg_id, username, first_name):
    c = conn()
    r = c.execute("SELECT * FROM users WHERE tg_id=?", (tg_id,)).fetchone()
    if r:
        c.close()
        return r
    bet_id = "BT" + str(tg_id)[-5:]
    c.execute(
        "INSERT INTO users(tg_id, username, first_name, bet_id, created_at) VALUES(?,?,?,?,?)",
        (tg_id, username or "", first_name or "", bet_id, now())
    )
    c.commit()
    r = c.execute("SELECT * FROM users WHERE tg_id=?", (tg_id,)).fetchone()
    c.close()
    return r

def update_phone(tg_id, phone):
    c = conn()
    c.execute("UPDATE users SET phone=? WHERE tg_id=?", (phone, tg_id))
    c.commit()
    c.close()

def approve_user(tg_id):
    c = conn()
    c.execute("UPDATE users SET approved=1 WHERE tg_id=?", (tg_id,))
    c.commit()
    c.close()

def reject_user(tg_id):
    c = conn()
    c.execute("DELETE FROM users WHERE tg_id=?", (tg_id,))
    c.commit()
    c.close()

def set_welcome(tg_id, msg):
    c = conn()
    c.execute("UPDATE users SET welcome_msg=? WHERE tg_id=?", (msg, tg_id))
    c.commit()
    c.close()

def add_balance(tg_id, amount):
    c = conn()
    c.execute("UPDATE users SET balance = balance + ? WHERE tg_id=?", (amount, tg_id))
    c.commit()
    c.close()

def deduct_balance(tg_id, amount):
    c = conn()
    c.execute("UPDATE users SET balance = balance - ? WHERE tg_id=?", (amount, tg_id))
    c.commit()
    c.close()

def get_agents():
    c = conn()
    r = c.execute("SELECT * FROM agents").fetchall()
    c.close()
    return r

def add_transaction(tg_id, type_, amount, method, agent, agent_id, phone):
    c = conn()
    c.execute(
        "INSERT INTO transactions(tg_id, type, amount, method, agent, agent_id, phone, status, created_at) VALUES(?,?,?,?,?,?,?,?,?)",
        (tg_id, type_, amount, method, agent, agent_id, phone, 'pending', now())
    )
    tid = c.execute("SELECT last_insert_rowid()").fetchone()[0]
    c.commit()
    c.close()
    return tid

def approve_transaction(tid):
    c = conn()
    t = c.execute("SELECT * FROM transactions WHERE id=?", (tid,)).fetchone()
    if not t or t["status"] != "pending":
        c.close()
        return None
    c.execute("UPDATE transactions SET status='approved', processed_at=? WHERE id=?", (now(), tid))
    if t["type"] == "deposit":
        c.execute("UPDATE users SET balance = balance + ? WHERE tg_id=?", (t["amount"], t["tg_id"]))
    c.commit()
    c.close()
    return t

def reject_transaction(tid):
    c = conn()
    t = c.execute("SELECT * FROM transactions WHERE id=?", (tid,)).fetchone()
    if not t or t["status"] != "pending":
        c.close()
        return None
    c.execute("UPDATE transactions SET status='rejected', processed_at=? WHERE id=?", (now(), tid))
    c.commit()
    c.close()
    return t

def get_user_transactions(tg_id, limit=20):
    c = conn()
    r = c.execute("SELECT * FROM transactions WHERE tg_id=? ORDER BY id DESC LIMIT ?", (tg_id, limit)).fetchall()
    c.close()
    return r

def get_pending_users():
    c = conn()
    r = c.execute("SELECT * FROM users WHERE approved=0 ORDER BY created_at DESC").fetchall()
    c.close()
    return r

def get_all_users():
    c = conn()
    r = c.execute("SELECT * FROM users WHERE approved=1 ORDER BY created_at DESC").fetchall()
    c.close()
    return r

def add_ticket(tg_id, message):
    c = conn()
    c.execute("INSERT INTO tickets(tg_id, message, created_at) VALUES(?,?,?)", (tg_id, message, now()))
    tid = c.execute("SELECT last_insert_rowid()").fetchone()[0]
    c.commit()
    c.close()
    return tid

def get_open_tickets():
    c = conn()
    r = c.execute("SELECT * FROM tickets WHERE status='open' ORDER BY id DESC").fetchall()
    c.close()
    return r

def reply_ticket(tid, reply):
    c = conn()
    t = c.execute("SELECT * FROM tickets WHERE id=?", (tid,)).fetchone()
    if not t:
        c.close()
        return None
    c.execute("UPDATE tickets SET reply=?, status='closed', replied_at=? WHERE id=?", (reply, now(), tid))
    c.commit()
    c.close()
    return t

def get_stats():
    c = conn()
    total = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    approved = c.execute("SELECT COUNT(*) FROM users WHERE approved=1").fetchone()[0]
    pending = c.execute("SELECT COUNT(*) FROM users WHERE approved=0").fetchone()[0]
    balance = c.execute("SELECT COALESCE(SUM(balance),0) FROM users").fetchone()[0]
    tx = c.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
    tickets = c.execute("SELECT COUNT(*) FROM tickets WHERE status='open'").fetchone()[0]
    c.close()
    return {"total":total, "approved":approved, "pending":pending, "balance":balance, "tx":tx, "tickets":tickets}
