import re
from datetime import datetime
from collections import defaultdict

LOG_FILE = "sample_auth.log"
MAX_TRIES = 5
WINDOW_SECONDS = 120

# Pattern to pull the time and IP out of a failed-login line
pattern = re.compile(r"^(\S+) .*Failed password for .* from (\d+\.\d+\.\d+\.\d+)")

# All failed-attempt times for each IP are collected here
attempts = defaultdict(list)

with open(LOG_FILE) as f:
    for line in f:
        m = pattern.search(line)
        if m:
            time = datetime.fromisoformat(m.group(1))
            ip = m.group(2)
            attempts[ip].append(time)

# For each IP, count how many tries happened inside the time window
for ip, times in attempts.items():
    times.sort()
    for i in range(len(times)):
        count = 0
        for t in times[i:]:
            if (t - times[i]).total_seconds() <= WINDOW_SECONDS:
                count += 1
        if count >= MAX_TRIES:
            print("ATTACK:", ip, "tries:", count)
            break
    else:
        print("ok:", ip, "tries:", len(times))
