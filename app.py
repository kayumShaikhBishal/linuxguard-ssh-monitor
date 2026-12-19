import hmac
import os
from datetime import datetime
from functools import wraps

from flask import Flask, jsonify, redirect, request, session

import db
import events
import sysinfo
from notifier import load_env
from trap import trap

BASE = os.path.dirname(os.path.abspath(__file__))
ENV = load_env()

app = Flask(__name__)
app.register_blueprint(trap)
app.secret_key = ENV["SECRET_KEY"]
PASSWORD = ENV["DASHBOARD_PASSWORD"]


def read_file(name):
    with open(os.path.join(BASE, name)) as f:
        return f.read()


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("ok"):
            if request.path.startswith("/api/"):
                return jsonify(error="login required"), 401
            return redirect("/login")
        return view(*args, **kwargs)
    return wrapper


def threat_level(last_text):
    if not last_text:
        return "SECURE"
    age = (datetime.now() - datetime.fromisoformat(last_text)).total_seconds()
    if age <= 120:
        return "UNDER ATTACK"
    if age <= 1800:
        return "ELEVATED"
    return "SECURE"


@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        given = request.form.get("password", "").encode()
        if hmac.compare_digest(given, PASSWORD.encode()):
            session["ok"] = True
            return redirect("/")
        error = "Wrong password"
    return read_file("login.html").replace("ERROR_TEXT", error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/")
@login_required
def index():
    return read_file("dashboard.html")


@app.route("/api/stats")
@login_required
def stats():
    db.init_db()
    with db.get_conn() as conn:
        total = conn.execute("SELECT COUNT(*) FROM attacks").fetchone()[0]
        unique_ips = conn.execute("SELECT COUNT(DISTINCT ip) FROM attacks").fetchone()[0]
        blocked_count = conn.execute("SELECT COUNT(*) FROM blocked").fetchone()[0]
        per_hour = conn.execute(
            "SELECT substr(detected_at, 1, 13) AS hour, COUNT(*) AS n "
            "FROM attacks GROUP BY hour ORDER BY hour DESC LIMIT 12"
        ).fetchall()
        countries = conn.execute(
            "SELECT country, COUNT(*) AS n FROM attacks GROUP BY country ORDER BY n DESC LIMIT 6"
        ).fetchall()
        latest = conn.execute(
            "SELECT ip, country, tries, detected_at FROM attacks ORDER BY id DESC LIMIT 8"
        ).fetchall()
        blocked = conn.execute(
            "SELECT ip, expires_at FROM blocked ORDER BY blocked_at DESC"
        ).fetchall()
        last = conn.execute(
            "SELECT detected_at FROM attacks ORDER BY id DESC LIMIT 1"
        ).fetchone()
    return jsonify(
        total=total,
        unique_ips=unique_ips,
        blocked_count=blocked_count,
        level=threat_level(last["detected_at"] if last else None),
        per_hour=[dict(r) for r in reversed(per_hour)],
        countries=[dict(r) for r in countries],
        latest=[dict(r) for r in latest],
        blocked=[dict(r) for r in blocked],
        events=events.recent_events(),
        system=dict(
            cpu=sysinfo.cpu_percent(),
            memory=sysinfo.memory(),
            uptime=sysinfo.uptime_seconds(),
            processes=sysinfo.our_processes(),
        ),
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
