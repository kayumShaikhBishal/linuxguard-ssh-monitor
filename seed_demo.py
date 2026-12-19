import random
from datetime import datetime, timedelta

import db

COUNTRIES = ["China", "Russia", "United States", "Brazil", "India", "Germany", "Vietnam", "Iran"]

db.init_db()
now = datetime.now()

with db.get_conn() as conn:
    for _ in range(40):
        ip = f"203.0.113.{random.randint(2, 250)}"
        when = now - timedelta(minutes=random.randint(0, 11 * 60))
        conn.execute(
            "INSERT INTO attacks (ip, country, tries, detected_at) VALUES (?, ?, ?, ?)",
            (ip, random.choice(COUNTRIES), random.randint(5, 40), when.isoformat(timespec="seconds")),
        )

for _ in range(5):
    db.block_ip(f"203.0.113.{random.randint(2, 250)}", hours=24)

print("demo data added")
