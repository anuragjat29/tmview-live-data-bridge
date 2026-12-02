"""Proxy selection + egress IP lookup. One sticky proxy session per /search call."""
import random
import uuid

import requests


class ProxyNotConfigured(Exception):
    pass


def new_session_id() -> str:
    return uuid.uuid4().hex[:10]


def proxies_for(cfg, session_id: str) -> dict:
    """Rotation: every call gets a fresh session id -> provider assigns a new exit IP.
    Within one call, priming GET + POST reuse it, so cookies stay valid for that IP."""
    if cfg.proxy_template:
        url = cfg.proxy_template.replace("{session}", session_id)
    elif cfg.proxy_pool:
        url = random.choice(cfg.proxy_pool)
    elif cfg.allow_direct:
        return {}
    else:
        raise ProxyNotConfigured("No proxy configured (set PROXY_URL_TEMPLATE or PROXY_SECRET_ARN)")
    return {"http": url, "https": url}


def get_egress_ip(session: requests.Session, cfg) -> str:
    """Ask an IP-echo service through the SAME session/proxy the TMview calls use."""
    r = session.get(cfg.ip_echo_url, timeout=cfg.timeout)
    r.raise_for_status()
    return r.json()["ip"]
