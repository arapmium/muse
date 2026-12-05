"""
api/muse.py - Muse AI API Client dengan Chrome TLS Fingerprinting

KENAPA curl_cffi:
  Python requests pakai OpenSSL TLS fingerprint (JA3) yang mudah dideteksi.
  Meta/Muse AI block non-browser clients di register-completion berdasarkan JA3.
  curl_cffi impersonate Chrome JA3 secara identik (cipher suites, extensions, HTTP/2).

FLOW:
  1. POST /api/auth/native/restart        -> csrf_token
  2. POST /api/auth/native/aymh-cards     -> check saved accounts
  3. POST /api/auth/native/send-otp       -> kirim OTP ke email (perlu IP USA)
  4. POST /api/auth/native/confirm-otp    -> verifikasi OTP, dapat session cookies
  5. POST /api/auth/native/register-completion -> nama + DOB, perlu Chrome JA3
  6. Ambil session cookies
  7. POST redeem invite code
"""
import uuid, time
from curl_cffi import requests as cffi_requests
from utils.logger import get_logger
from config import settings

log = get_logger("muse_api")
BASE = settings.MUSE_BASE_URL
TOS_VERSION = "ntm_create_account:default_v1_meta_account_v2+docs_v1"
SENTRY_RELEASE    = "63e3eeac422ca2bf8d780ebbff492dc43ac128ff"
SENTRY_PUBLIC_KEY = "1287bc3f888b18f8"


class MuseAPI:
    """
    Muse AI client dengan Chrome TLS fingerprint via curl_cffi.
    Semua request lewat satu session (cookies auto-maintain).
    """

    def __init__(self, proxies: dict = None):
        proxy_url = None
        if proxies:
            proxy_url = proxies.get("https") or proxies.get("http")

        # curl_cffi Session dengan impersonate="chrome136"
        # Ini yang membuat JA3 fingerprint identik dengan Chrome 136
        self.session = cffi_requests.Session(
            impersonate="chrome136",
            proxies={"https": proxy_url, "http": proxy_url} if proxy_url else None,
        )

        self.csrf_token          = ""
        self.waterfall_id        = str(uuid.uuid4())
        self.tos_content_version = TOS_VERSION
        self._trace_id           = uuid.uuid4().hex
        self._span_id            = uuid.uuid4().hex[:16]

        # Base headers identik dengan Chrome dari HAR
        self._base_headers = {
            "User-Agent":         "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                                  "Chrome/136.0.0.0 Safari/537.36",
            "Accept":             "*/*",
            "Accept-Language":    "en-US,en;q=0.9",
            "Accept-Encoding":    "gzip, deflate, br, zstd",
            "Origin":             BASE,
            "Referer":            BASE + "/",
            "Sec-Ch-Ua":          '"Not:A-Brand";v="8", "Chromium";v="136", "Google Chrome";v="136"',
            "Sec-Ch-Ua-Mobile":   "?0",
            "Sec-Ch-Ua-Platform": '"Windows"',
            "Sec-Fetch-Dest":     "empty",
            "Sec-Fetch-Mode":     "cors",
            "Sec-Fetch-Site":     "same-origin",
            "Priority":           "u=1, i",
            "Content-Type":       "application/json",
            "Baggage":            (f"sentry-environment=production,"
                                   f"sentry-release={SENTRY_RELEASE},"
                                   f"sentry-public_key={SENTRY_PUBLIC_KEY}"),
        }

    def _sentry_trace(self) -> str:
        return f"{self._trace_id}-{self._span_id}-0"

    def _hatch_headers(self, include_entry: bool = True) -> dict:
        h = {
            **self._base_headers,
            "X-Hatch-Csrf-Token":   self.csrf_token,
            "X-Hatch-Waterfall-Id": self.waterfall_id,
            "Sentry-Trace":         self._sentry_trace(),
        }
        if include_entry:
            h["X-Hatch-Caa-Reg-Entry-Point"] = "login_home"
        return h

    def _post(self, path: str, body: dict = None, extra_headers: dict = None) -> dict:
        url = f"{BASE}{path}"
        headers = extra_headers or self._base_headers
        log.debug(f"[API] POST {path}")

        if "register-completion" in path:
            log.debug(f"[API] Cookies saat register-completion: "
                      f"{list(dict(self.session.cookies).keys())}")

        resp = self.session.post(
            url, json=body or {},
            headers=headers,
            timeout=settings.REQUEST_TIMEOUT,
        )
        log.debug(f"[API] {path} -> HTTP {resp.status_code}")

        try:
            data = resp.json()
        except Exception:
            data = {"_raw": resp.text}

        if resp.status_code >= 400:
            err_type  = data.get("type", "")
            err_title = data.get("title", "")
            raise RuntimeError(
                f"HTTP {resp.status_code} {err_type}: {err_title} | {resp.text[:200]}"
            )
        return data

    # ── STEP 1 ────────────────────────────────────────────────────────────────
    def restart(self, resume: bool = False) -> dict:
        body = {} if not resume else {"resume": False}
        data = self._post("/api/auth/native/restart", body,
                          extra_headers=self._base_headers)
        self.csrf_token = data.get("csrf_token", "")
        tos = data.get("tos", {}) or {}
        if tos.get("content_version"):
            self.tos_content_version = tos["content_version"]
            log.debug(f"[API] tos_version (restart): {self.tos_content_version}")
        log.info(f"[API] restart OK | csrf={self.csrf_token[:20]}... | state={data.get('flow_state')}")
        return data

    # ── STEP 2 ────────────────────────────────────────────────────────────────
    def aymh_cards(self) -> dict:
        dummy_handle = f"hatchaymh:{uuid.uuid4().hex * 3}"
        data = self._post("/api/auth/native/aymh-cards",
                          body={"handle": dummy_handle},
                          extra_headers=self._hatch_headers(include_entry=False))
        log.debug(f"[API] aymh-cards OK | accounts={len(data.get('accounts', []))}")
        return data

    # ── STEP 3 ────────────────────────────────────────────────────────────────
    def send_otp(self, email: str) -> dict:
        data = self._post("/api/auth/native/send-otp",
                          body={"contact_point": email, "region": "US"},
                          extra_headers=self._hatch_headers())
        state = data.get("registration_state", "")
        log.info(f"[API] send-otp OK | state={state} | flow={data.get('flow')}")
        return data

    # ── STEP 4 ────────────────────────────────────────────────────────────────
    def confirm_otp(self, otp_code: str) -> dict:
        data = self._post("/api/auth/native/confirm-otp",
                          body={"otp_code": otp_code, "remember_device": True},
                          extra_headers=self._hatch_headers())
        state = data.get("registration_state", "")
        tos = data.get("tos", {}) or {}
        if tos.get("content_version"):
            self.tos_content_version = tos["content_version"]
            log.debug(f"[API] tos_version (confirm-otp): {self.tos_content_version}")
        log.debug(f"[API] Cookies setelah confirm-otp: {list(dict(self.session.cookies).keys())}")
        log.info(f"[API] confirm-otp OK | state={state}")
        if state not in ("completion_required", "complete"):
            raise RuntimeError(f"confirm-otp unexpected state: {state}")
        return data

    # ── STEP 5 ────────────────────────────────────────────────────────────────
    def register_completion(self, first_name: str, last_name: str,
                             date_of_birth: str) -> dict:
        """
        Complete registration. Perlu IP USA + Chrome JA3 fingerprint.
        curl_cffi menangani JA3 fingerprint secara otomatis.
        """
        tos_ver = self.tos_content_version
        log.debug(f"[API] Using tos_content_version: {tos_ver}")
        body = {
            "date_of_birth":       date_of_birth,
            "first_name":          first_name,
            "last_name":           last_name,
            "tos_content_version": tos_ver,
            "remember_device":     True,
        }
        headers = {
            **self._hatch_headers(),
            "Sec-Ch-Prefers-Color-Scheme": "dark",
        }
        data = self._post("/api/auth/native/register-completion",
                          body=body, extra_headers=headers)
        state = data.get("registration_state", "")
        log.info(f"[API] register-completion OK | state={state}")
        return data

    # ── STEP 6 ────────────────────────────────────────────────────────────────
    def get_session_token(self) -> str:
        cookie_dict = dict(self.session.cookies)
        log.debug(f"[API] All cookies: {list(cookie_dict.keys())}")
        # Prioritas: token autentikasi
        for key in ("muse_session","sessionid","session","hatch_session",
                    "hatch_token","access_token","hatch_native_auth_temp"):
            if key in cookie_dict:
                return cookie_dict[key]
        if cookie_dict:
            return "; ".join(f"{k}={v}" for k, v in cookie_dict.items())
        return ""

    # ── STEP 7 ────────────────────────────────────────────────────────────────
    def redeem_invite_code(self, code: str = None) -> dict:
        code = code or settings.MUSE_INVITE_CODE
        endpoints = [
            "/api/user/invite-code/redeem",
            "/api/settings/redeem-code",
            "/api/user/redeem",
        ]
        for ep in endpoints:
            try:
                data = self._post(ep, body={"code": code},
                                  extra_headers=self._hatch_headers(include_entry=False))
                log.info(f"[API] redeem OK via {ep}: {data}")
                return data
            except Exception as e:
                log.debug(f"[API] redeem {ep} -> {e}")
        log.warning(f"[API] Semua redeem endpoint gagal")
        return {}
