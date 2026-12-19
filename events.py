import os
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
EVENTS_FILE = os.path.join(BASE, "events.log")


def log_event(kind, message):
    stamp = datetime.now().strftime("%H:%M:%S")
    with open(EVENTS_FILE, "a") as f:
        f.write(f"{stamp}|{kind}|{message}\n")


def recent_events(limit=14):
    try:
        with open(EVENTS_FILE) as f:
            lines = f.read().splitlines()[-limit:]
    except FileNotFoundError:
        return []
    events = []
    for line in lines:
        parts = line.split("|", 2)
        if len(parts) == 3:
            events.append({"time": parts[0], "kind": parts[1], "message": parts[2]})
    return events
