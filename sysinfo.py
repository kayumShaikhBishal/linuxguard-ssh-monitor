import os

_last = {"total": 0, "idle": 0}
WATCH = {"watcher.py": "watcher", "app.py": "dashboard", "cloudflared": "tunnel"}


def cpu_percent():
    with open("/proc/stat") as f:
        parts = f.readline().split()[1:]
    values = [int(x) for x in parts]
    idle = values[3] + values[4]
    total = sum(values)
    d_total = total - _last["total"]
    d_idle = idle - _last["idle"]
    _last["total"], _last["idle"] = total, idle
    if d_total <= 0:
        return 0.0
    return round(100.0 * (d_total - d_idle) / d_total, 1)


def memory():
    info = {}
    with open("/proc/meminfo") as f:
        for line in f:
            key, value = line.split(":")
            info[key] = int(value.split()[0])
    total = info["MemTotal"]
    used = total - info["MemAvailable"]
    return {
        "total_mb": total // 1024,
        "used_mb": used // 1024,
        "percent": round(100.0 * used / total, 1),
    }


def uptime_seconds():
    with open("/proc/uptime") as f:
        return int(float(f.read().split()[0]))


def our_processes():
    found = []
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                cmd = f.read().replace(b"\0", b" ").decode(errors="ignore")
            for needle, name in WATCH.items():
                if needle in cmd:
                    rss = 0
                    with open(f"/proc/{pid}/status") as f:
                        for line in f:
                            if line.startswith("VmRSS"):
                                rss = int(line.split()[1]) // 1024
                    found.append({"name": name, "pid": int(pid), "mem_mb": rss})
                    break
        except (OSError, ValueError):
            continue
    return sorted(found, key=lambda p: p["pid"])
