"""config/settings.py"""
import os
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", ".env"))

def _get(key, default=""):
    return os.getenv(key, default)

OUTLOOK_API_URL  = _get("outlook_api_url", "https://outlookreader.my.id/api/v1/otp")
OUTLOOK_API_KEY  = _get("outlook_api_key")
PROXY_HOST       = _get("PROXY_HOST")
PROXY_PORT_HTTP  = int(_get("PROXY_PORT_HTTP", "893"))
PROXY_PORT_SOCKS = int(_get("PROXY_PORT_SOCKS", "1080"))
PROXY_USER       = _get("PROXY_USER")
PROXY_PASS       = _get("PROXY_PASS")
PROXY_COUNTRY    = _get("PROXY_COUNTRY", "us")
MUSE_BASE_URL    = _get("MUSE_BASE_URL", "https://muse.ai")
MUSE_INVITE_CODE = _get("MUSE_INVITE_CODE", "B6OMPD")
MAX_THREADS           = int(_get("MAX_THREADS", "3"))
OTP_TIMEOUT_SECONDS   = int(_get("OTP_TIMEOUT_SECONDS", "180"))
OTP_POLL_INTERVAL     = int(_get("OTP_POLL_INTERVAL", "3"))
REQUEST_TIMEOUT       = int(_get("REQUEST_TIMEOUT", "30"))

# SMS Virtual Number
SMS_PROVIDER       = _get("SMS_PROVIDER", "smsbower")
DEFAULT_COUNTRY    = _get("DEFAULT_COUNTRY", "us")
SMSBOWER_KEY       = _get("SMSBOWER_API_KEY")
SMSBOWER_BASE      = _get("SMSBOWER_BASE", "https://smsbower.com/stubs/handler_api.php")
INSTAGRAM_SERVICE  = _get("INSTAGRAM_SERVICE", "ig")
FIVESIM_TOKEN      = _get("FIVESIM_TOKEN", "")
FIVESIM_BASE       = _get("FIVESIM_BASE", "https://5sim.net/v1")
