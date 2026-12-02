"""TMview client: the exact request the site's own front end makes.

POST {base}/api/search/results?translate=true
JSON body: page/pageSize (strings), criteria "C" (= Contains), basicSearch (term),
fields (columns), newPage true. Found in DevTools > Network > Fetch/XHR.
"""
import json
import logging
import random
import threading
import time
from datetime import datetime, timezone

import requests

from . import proxy
from .mapper import map_response

log = logging.getLogger()

FIELDS = ["ST13", "markImageURI", "tmName", "tmOffice", "applicationNumber",
          "applicationDate", "tradeMarkStatus", "niceClass", "applicantName"]

_lock = threading.Lock()
_last_request = 0.0


class UpstreamError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


def _throttle(min_delay: float):
    """Politeness: never send two TMview requests closer than min_delay (+ jitter)
    from this container. Lambda concurrency is also capped in template.yaml."""
    global _last_request
    with _lock:
        wait = _last_request + min_delay + random.uniform(0, 0.5) - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _last_request = time.monotonic()


def _new_session(cfg):
    s = requests.Session()
    s.proxies = proxy.proxies_for(cfg, proxy.new_session_id())
    s.headers.update({"User-Agent": cfg.user_agent, "Accept-Language": "en-GB,en;q=0.9"})
    return s


def _attempt(cfg, q: str, page: int):
    s = _new_session(cfg)
    egress_ip = proxy.get_egress_ip(s, cfg)

    if cfg.prime_session:
        _throttle(cfg.min_delay)
        s.get(cfg.tmview_base + "/", headers={"Accept": "text/html,application/xhtml+xml"},
              timeout=cfg.timeout)
        log.info("primed cookies: %s", sorted(s.cookies.keys()))  # names only, never values

    body = {"page": str(page), "pageSize": str(cfg.page_size), "criteria": "C",
            "basicSearch": q, "fields": FIELDS, "newPage": True}
    _throttle(cfg.min_delay)
    r = s.post(cfg.tmview_base + "/api/search/results?translate=true",
               data=json.dumps(body),
               headers={"Content-Type": "application/json; charset=utf-8",
                        "Accept": "application/json",
                        "Origin": "https://www.tmdn.org",
                        "Referer": cfg.tmview_base + "/"},
               timeout=cfg.timeout)
    return r, egress_ip


def search(cfg, q: str, page: int) -> dict:
    last_exc = None
    for attempt in (1, 2):  # one retry, on a fresh proxy session (new IP), network/5xx only
        try:
            r, egress_ip = _attempt(cfg, q, page)
        except proxy.ProxyNotConfigured:
            raise
        except requests.RequestException as e:
            last_exc = e
            log.warning("attempt %d network error: %s", attempt, type(e).__name__)
            continue
        if r.status_code in (403, 429):  # blocked/rate limited: back off, do NOT retry
            raise UpstreamError(429 if r.status_code == 429 else 502,
                                f"TMview refused the request ({r.status_code})")
        if r.status_code >= 500:
            last_exc = UpstreamError(502, f"TMview returned {r.status_code}")
            continue
        if r.status_code != 200:
            raise UpstreamError(502, f"Unexpected TMview status {r.status_code}")
        try:
            raw = r.json()
        except ValueError:
            raise UpstreamError(502, "TMview returned non-JSON (possible challenge page)")
        fetched = datetime.now(timezone.utc).isoformat(timespec="seconds")
        return map_response(q, page, raw, egress_ip, fetched)
    raise UpstreamError(502, f"Upstream failed after retry: {type(last_exc).__name__}")


def health_ip(cfg) -> str:
    return proxy.get_egress_ip(_new_session(cfg), cfg)
