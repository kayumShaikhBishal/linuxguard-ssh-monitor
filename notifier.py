import requests


def load_env(path=".env"):
    values = {}
    with open(path) as f:
        for line in f:
            line = line.strip()
            if "=" in line:
                key, value = line.split("=", 1)
                values[key] = value
    return values


def send_telegram(text):
    env = load_env()
    token = env["TELEGRAM_TOKEN"]
    chat_id = env["TELEGRAM_CHAT_ID"]
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    r = requests.post(url, data={"chat_id": chat_id, "text": text}, timeout=10)
    return r.ok


if __name__ == "__main__":
    ok = send_telegram("Linuxguard test: hello from the server!")
    print("sent" if ok else "failed")
