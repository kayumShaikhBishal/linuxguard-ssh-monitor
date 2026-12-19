import os
import time
from collections import defaultdict
from datetime import datetime

import config
import db
import geo
import guard
from notifier import send_telegram

recent = defaultdict(list)


class LogTail:
    """Follows one log file like tail -f and survives log rotation."""

    def __init__(self, path):
        self.path = path
        self.file = None
        self.inode = None
        self.open_file(at_end=True)

    def open_file(self, at_end):
        try:
            self.file = open(self.path)
            self.inode = os.fstat(self.file.fileno()).st_ino
            if at_end:
                self.file.seek(0, os.SEEK_END)
        except OSError:
            self.file = None
            self.inode = None

    def read_lines(self):
        if self.file is None:
            self.open_file(at_end=True)
            return []
        try:
            stat = os.stat(self.path)
        except OSError:
            return []
        if stat.st_ino != self.inode:
            # The file was rotated: a new file took its place, read it from the start
            self.file.close()
            self.open_file(at_end=False)
            print("log rotated, reopened:", self.path, flush=True)
        elif stat.st_size < self.file.tell():
            # The file was truncated
            self.file.seek(0)
        lines = []
        while True:
            pos = self.file.tell()
            line = self.file.readline()
            if not line:
                break
            if not line.endswith("\n"):
                self.file.seek(pos)
                break
            lines.append(line)
        return lines


def handle_attack(ip, count):
    if ip in config.SAFE_IPS:
        print("safe list, skipped:", ip)
        return
    if db.is_blocked(ip):
        return

    country = geo.country_for(ip)
    db.add_attack(ip, count, country)
    db.block_ip(ip, config.BLOCK_HOURS)
    guard.firewall_block(ip)

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    message = (
        "LINUXGUARD ALERT\n"
        f"Attacker IP: {ip}\n"
        f"Country: {country}\n"
        f"Failed tries: {count}\n"
        f"Blocked for: {config.BLOCK_HOURS} hours\n"
        f"Time: {now}"
    )
    status = "sent" if send_telegram(message) else "failed"
    print("ATTACK from", ip, f"({country}) - blocked, Telegram alert", status)


def unblock_expired():
    for ip in db.get_expired():
        guard.firewall_unblock(ip)
        db.unblock_ip(ip)
        print("unblocked (time over):", ip)


def process_line(line):
    m = guard.pattern.search(line)
    if not m:
        return
    when = datetime.fromisoformat(m.group(1))
    ip = m.group(2)
    recent[ip].append(when)
    recent[ip] = [
        t for t in recent[ip]
        if (when - t).total_seconds() <= config.WINDOW_SECONDS
    ]
    if len(recent[ip]) >= config.MAX_TRIES:
        handle_attack(ip, len(recent[ip]))
        recent[ip] = []


def watch():
    db.init_db()
    for row in db.list_blocked():
        guard.firewall_block(row["ip"])
    tails = [LogTail(path) for path in config.WATCH_LOGS]
    print("Linuxguard is watching:", ", ".join(config.WATCH_LOGS), "- press Ctrl+C to stop", flush=True)
    while True:
        busy = False
        for tail in tails:
            for line in tail.read_lines():
                busy = True
                process_line(line)
        if not busy:
            unblock_expired()
            time.sleep(1)


if __name__ == "__main__":
    watch()
