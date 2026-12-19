import re
import subprocess
from datetime import datetime
from collections import defaultdict

import config
import db
from notifier import send_telegram

pattern = re.compile(r"^(\S+) .*Failed password for .* from (\d+\.\d+\.\d+\.\d+)")


def read_attempts(path):
    attempts = defaultdict(list)
    with open(path) as f:
        for line in f:
            m = pattern.search(line)
            if m:
                attempts[m.group(2)].append(datetime.fromisoformat(m.group(1)))
    return attempts


def find_attackers(attempts):
    attackers = {}
    for ip, times in attempts.items():
        times.sort()
        for i in range(len(times)):
            count = sum(
                1 for t in times[i:]
                if (t - times[i]).total_seconds() <= config.WINDOW_SECONDS
            )
            if count >= config.MAX_TRIES:
                attackers[ip] = count
                break
    return attackers


def firewall_block(ip):
    if config.DRY_RUN:
        print(f"[dry run] would block {ip}")
        return
    subprocess.run(["sudo", "-n", config.FIREWALL_CMD, "block", ip], check=False)


def firewall_unblock(ip):
    if config.DRY_RUN:
        print(f"[dry run] would unblock {ip}")
        return
    subprocess.run(["sudo", "-n", config.FIREWALL_CMD, "unblock", ip], check=False)


def run_once():
    db.init_db()

    # Auto unblock: remove blocks whose time is over
    for ip in db.get_expired():
        firewall_unblock(ip)
        db.unblock_ip(ip)
        print("unblocked (time over):", ip)

    attackers = find_attackers(read_attempts(config.LOG_FILE))
    for ip, count in attackers.items():
        if ip in config.SAFE_IPS:
            print("safe list, skipped:", ip)
            continue
        if db.is_blocked(ip):
            print("already blocked:", ip)
            continue

        db.add_attack(ip, count)
        db.block_ip(ip, config.BLOCK_HOURS)
        firewall_block(ip)

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        message = (
            "LINUXGUARD ALERT\n"
            f"Attacker IP: {ip}\n"
            f"Failed tries: {count}\n"
            f"Blocked for: {config.BLOCK_HOURS} hours\n"
            f"Time: {now}"
        )
        print("alert sent" if send_telegram(message) else "alert failed", ip)


if __name__ == "__main__":
    run_once()
