"""All configuration comes from environment variables (no secrets in the repo)."""
import os
from dataclasses import dataclass, field


def _secret_from_arn(arn: str) -> str:
    import boto3  # available in the Lambda runtime
    return boto3.client("secretsmanager").get_secret_value(SecretId=arn)["SecretString"].strip()


@dataclass
class Config:
    # Proxy: URL template with {session}, e.g. http://user-session-{session}:pass@host:port
    # Either given directly (local dev) or fetched from Secrets Manager (deployed).
    proxy_template: str = ""
    # Fallback for providers that rotate per connection: comma-separated plain proxy URLs.
    proxy_pool: list = field(default_factory=list)
    tmview_base: str = "https://www.tmdn.org/tmview"
    ip_echo_url: str = "https://api.ipify.org?format=json"
    user_agent: str = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36")
    page_size: int = 30
    max_page: int = 100            # refuse deep paging; be gentle
    max_query_len: int = 100
    min_delay: float = 1.5         # min seconds between any two TMview requests per container
    prime_session: bool = True     # GET /tmview/ first to collect cookies
    timeout: float = 15.0
    allow_direct: bool = False     # dev only: run without a proxy


_cached = None


def load() -> Config:
    global _cached
    if _cached:
        return _cached
    c = Config()
    arn = os.getenv("PROXY_SECRET_ARN")
    c.proxy_template = _secret_from_arn(arn) if arn else os.getenv("PROXY_URL_TEMPLATE", "")
    c.proxy_pool = [p.strip() for p in os.getenv("PROXY_POOL", "").split(",") if p.strip()]
    c.tmview_base = os.getenv("TMVIEW_BASE", c.tmview_base)
    c.ip_echo_url = os.getenv("IP_ECHO_URL", c.ip_echo_url)
    c.user_agent = os.getenv("USER_AGENT", c.user_agent)
    c.min_delay = float(os.getenv("MIN_DELAY_SECONDS", c.min_delay))
    c.prime_session = os.getenv("PRIME_SESSION", "true").lower() != "false"
    c.allow_direct = os.getenv("ALLOW_DIRECT", "false").lower() == "true"
    c.max_page = int(os.getenv("MAX_PAGE", c.max_page))
    _cached = c
    return c
