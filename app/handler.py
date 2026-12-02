"""AWS Lambda entrypoint (API Gateway HTTP API, payload v2)."""
import json
import logging

import requests

from . import config, proxy, tmview

logging.getLogger().setLevel(logging.INFO)


def _resp(status: int, body: dict, headers=None):
    h = {"Content-Type": "application/json; charset=utf-8"}
    h.update(headers or {})
    return {"statusCode": status, "headers": h, "body": json.dumps(body, ensure_ascii=False)}


def lambda_handler(event, context):
    cfg = config.load()
    path = (event.get("rawPath") or "").rstrip("/")
    try:
        if path.endswith("/health"):
            return _resp(200, {"status": "ok", "egress_ip": tmview.health_ip(cfg)})
        if path.endswith("/search"):
            qs = event.get("queryStringParameters") or {}
            q = (qs.get("q") or "").strip()
            if not q or len(q) > cfg.max_query_len:
                return _resp(400, {"error": f"q is required (max {cfg.max_query_len} chars)"})
            try:
                page = int(qs.get("page", 1))
            except ValueError:
                return _resp(400, {"error": "page must be an integer"})
            if not 1 <= page <= cfg.max_page:
                return _resp(400, {"error": f"page must be between 1 and {cfg.max_page}"})
            return _resp(200, tmview.search(cfg, q, page))
        return _resp(404, {"error": "not found"})
    except proxy.ProxyNotConfigured as e:
        return _resp(500, {"error": str(e)})
    except tmview.UpstreamError as e:
        extra = {"Retry-After": "30"} if e.status == 429 else {}
        return _resp(e.status, {"error": e.message}, extra)
    except requests.RequestException as e:
        return _resp(502, {"error": f"proxy/network error: {type(e).__name__}"})
