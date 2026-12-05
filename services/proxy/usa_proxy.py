"""services/proxy/usa_proxy.py - USA sticky proxy via ipnon.com"""
import random, string
from config import settings

def _session_id(n=8):
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=n))

def get_usa_proxy(session_id: str = None) -> dict:
    """
    Bangun proxy dict untuk USA.
    ipnon.com format: PASSWORD_country-US (append ke password)
    Sticky session via _session-XXXX append ke password.
    """
    sid  = session_id or _session_id()
    host = settings.PROXY_HOST
    port = settings.PROXY_PORT_HTTP
    user = settings.PROXY_USER
    # Format ipnon.com: PASS_country-COUNTRY_code_session-SID
    pwd  = f"{settings.PROXY_PASS}_country-{settings.PROXY_COUNTRY.upper()}_session-{sid}"
    url  = f"http://{user}:{pwd}@{host}:{port}"
    return {
        "http":       url,
        "https":      url,
        "_session_id": sid,
    }

def get_proxy_any() -> dict:
    """Proxy tanpa geo-targeting (rotating random country)."""
    sid  = _session_id()
    url  = f"http://{settings.PROXY_USER}:{settings.PROXY_PASS}@{settings.PROXY_HOST}:{settings.PROXY_PORT_HTTP}"
    return {"http": url, "https": url, "_session_id": sid}
