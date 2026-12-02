"""Local smoke test: PROXY_URL_TEMPLATE=... python local.py nike 1"""
import json, sys
from app.handler import lambda_handler

q, page = (sys.argv[1] if len(sys.argv) > 1 else "nike"), (sys.argv[2] if len(sys.argv) > 2 else "1")
ev = {"rawPath": "/search", "queryStringParameters": {"q": q, "page": page}}
res = lambda_handler(ev, None)
print(res["statusCode"]); print(json.dumps(json.loads(res["body"]), indent=2, ensure_ascii=False)[:3000])
