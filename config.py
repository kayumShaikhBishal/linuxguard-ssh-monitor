LOG_FILE = "sample_auth.log"
MAX_TRIES = 5
WINDOW_SECONDS = 120
BLOCK_HOURS = 24

# IPs that must never be blocked
SAFE_IPS = ["127.0.0.1", "192.168.1.10"]

# True = only print what would be blocked, do not touch the firewall
DRY_RUN = False
LIVE_LOG = "live_auth.log"

# Demo attackers: made-up IPs with a country label, used only for the live demo
DEMO_COUNTRIES = {
    "198.51.100.77": "Russia",
    "198.51.100.88": "China",
    "198.51.100.99": "Brazil",
}

# Demo "hack me" page
TRAP_BLOCK_HOURS = 0.02
TRAP_FORCE_IP = ""

# Log files the watcher follows (real system log + demo log)
WATCH_LOGS = ["/var/log/auth.log", "live_auth.log"]
FIREWALL_CMD = "/usr/local/sbin/linuxguard-fw"
