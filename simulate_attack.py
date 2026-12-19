import random
import sys
import time
from datetime import datetime

import config

ip = sys.argv[1] if len(sys.argv) > 1 else f"203.0.113.{random.randint(2, 250)}"
users = ["root", "admin", "test", "ubuntu", "oracle"]

with open(config.LIVE_LOG, "a") as f:
    for i in range(config.MAX_TRIES):
        stamp = datetime.now().astimezone().isoformat(timespec="seconds")
        port = random.randint(30000, 60000)
        pid = random.randint(1000, 9999)
        user = random.choice(users)
        f.write(f"{stamp} server sshd[{pid}]: Failed password for {user} from {ip} port {port} ssh2\n")
        f.flush()
        print("failed login", i + 1, "from", ip)
        time.sleep(1)
