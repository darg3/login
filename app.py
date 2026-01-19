import os
import datetime
import sqlite3
from flask import Flask, flash, redirect, render_template, request, session, url_for
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash

# from helpers import apology, login_required, lookup

app = Flask(__name__)

# session config
app.config["SESSION_TYPE"] = "filesystem"
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret")
Session(app)

DB_PATH = os.path.join(os.path.dirname(__file__), "users.db")

def get_db():
    conn = sqlite3.connect(DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                hash TEXT NOT NULL,
                created DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

# Initialize database at import time to avoid using the decorator
try:
    init_db()
except Exception:
    # ignore errors during import-time init (e.g. permissions); the DB will be created on first write
    pass

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            flash("Username and password required")
            return render_template("register.html")
        hashed = generate_password_hash(password)
        try:
            with get_db() as conn:
                cur = conn.execute("INSERT INTO users (username, hash) VALUES (?, ?)", (username, hashed))
                user_id = cur.lastrowid
        except sqlite3.IntegrityError:
            flash("Username already taken")
            return render_template("register.html")
        session.clear()
        session["user_id"] = user_id
        return redirect(url_for("index"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            flash("Username and password required")
            return render_template("login.html")
        with get_db() as conn:
            cur = conn.execute("SELECT * FROM users WHERE username = ?", (username,))
            user = cur.fetchone()
        if not user or not check_password_hash(user["hash"], password):
            flash("Invalid username or password")
            return render_template("login.html")
        session.clear()
        session["user_id"] = user["id"]
        return redirect(url_for("index"))
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)

