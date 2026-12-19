import ipaddress

import requests

import config

_cache = {}


def country_for(ip):
    if ip in config.DEMO_COUNTRIES:
        return config.DEMO_COUNTRIES[ip]
    if ip in _cache:
        return _cache[ip]

    country = "Unknown"
    try:
        addr = ipaddress.ip_address(ip)
        if addr.is_private or addr.is_reserved or addr.is_loopback:
            country = "Local/Test network"
        else:
            r = requests.get(
                f"http://ip-api.com/json/{ip}",
                params={"fields": "status,country"},
                timeout=3,
            )
            data = r.json()
            if data.get("status") == "success":
                country = data["country"]
    except Exception:
        pass

    _cache[ip] = country
    return country
