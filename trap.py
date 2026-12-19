import ipaddress
import os
import time
from collections import defaultdict
from datetime import datetime

from flask import Blueprint, request

import config
import db
import geo
from notifier import send_telegram

trap = Blueprint("trap", __name__)
BASE = os.path.dirname(os.path.abspath(__file__))
failures = defaultdict(list)


def client_ip():
    if config.TRAP_FORCE_IP:
        return config.TRAP_FORCE_IP
    candidates = [
        request.headers.get("CF-Connecting-IP"),
        (request.headers.get("X-Forwarded-For") or "").split(",")[0].strip(),
        request.remote_addr,
    ]
    for value in candidates:
        try:
            return str(ipaddress.ip_address(value))
        except (ValueError, TypeError):
            continue
    return "0.0.0.0"


def page(message, locked=False):
    with open(os.path.join(BASE, "trap.html")) as f:
        html = f.read()
    html = html.replace("MESSAGE_TEXT", message)
    return html.replace("DISABLED_ATTR", "disabled" if locked else "")


def block(ip, count):
    country = geo.country_for(ip)
    db.add_attack(ip, count, country)
    db.block_ip(ip, config.TRAP_BLOCK_HOURS)
    seconds = round(config.TRAP_BLOCK_HOURS * 3600)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    send_telegram(
        "LINUXGUARD ALERT\n"
        f"Attacker IP: {ip}\n"
        f"Country: {country}\n"
        f"Failed tries: {count}\n"
        f"Blocked for: {seconds} seconds\n"
        "Source: demo Hack me page\n"
        f"Time: {now}"
    )


@trap.route("/try", methods=["GET", "POST"])
def try_page():
    db.init_db()
    for old_ip in db.get_expired():
        db.unblock_ip(old_ip)

    ip = client_ip()

    if db.is_blocked(ip):
        return page("Blocked by Linuxguard. Come back in a minute.", locked=True), 403

    if request.method == "GET":
        return page("Guess the password. 5 wrong tries in 2 minutes and you get blocked.")

    # Every password is wrong on this demo page
    if ip in config.SAFE_IPS:
        return page("Wrong password. Your IP is on the safe list, so you will never be blocked.")

    now = time.time()
    failures[ip] = [t for t in failures[ip] if now - t <= config.WINDOW_SECONDS]
    failures[ip].append(now)
    count = len(failures[ip])

    if count >= config.MAX_TRIES:
        failures[ip] = []
        block(ip, count)
        return page("Too many wrong passwords. Linuxguard has blocked you.", locked=True), 403

    left = config.MAX_TRIES - count
    return page(f"Wrong password. {left} tries left before you are blocked.")
