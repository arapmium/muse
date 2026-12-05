"""
core/account_creator.py
Hybrid Muse AI account creator:
  - Step 1-5 : API (curl_cffi) — cepat, tidak ada browser
  - Step 6+  : Playwright (real Chrome) — bypass Meta bot detection
"""
import time as _time_mod
from config import settings
from core.models import Result
from services.otp.outlook_reader import otp_reader, get_credentials, _credentials_cache
from services.proxy.usa_proxy import get_usa_proxy
from services.browser.muse_playwright import MusePlaywright
from utils.fake_data import random_name, random_dob
from utils.result_writer import write_success, write_failed, _mark_used
from utils.logger import get_logger

log = get_logger("creator")


class AccountCreator:
    def __init__(self, use_proxy: bool = True):
        self.use_proxy = use_proxy

    def create(self, email_line: str) -> Result:
        """
        email_line: email|pass|refresh_token|client_id
        """
        parts  = email_line.strip().split("|")
        email  = parts[0].strip()
        result = Result(email=email)

        log.info("=" * 60)
        log.info(f"[Creator] Starting: {email}")
        log.info("=" * 60)

        # Inject credentials ke cache (penting untuk --test)
        if email.lower() not in _credentials_cache:
            _credentials_cache[email.lower()] = email_line
            log.debug(f"[Creator] Injected credentials for {email}")

        try:
            # ── Setup proxy ───────────────────────────────────────────
            proxy_url = None
            if self.use_proxy:
                proxy_data = get_usa_proxy()
                proxy_url  = proxy_data.get("https") or proxy_data.get("http")
                log.info(f"[Creator] USA Proxy session={proxy_data.get('_session_id')}")
            else:
                log.warning("[Creator] No proxy — bisa kena 403 registrationBlocked!")

            # ── PRE: Prime inbox SEBELUM request apa pun ke Muse AI ──
            log.info(f"[Creator] PRE — prime inbox {email}")
            otp_reader.prime(email)

            # ── Buat data registrasi ──────────────────────────────────
            first, last = random_name()
            dob         = random_dob(min_age=25, max_age=40)
            result.first_name    = first
            result.last_name     = last
            result.date_of_birth = dob
            log.info(f"[Creator] Identity: {first} {last} | DOB={dob}")

            # ── Playwright full-browser registration ──────────────────
            log.info(f"[Creator] Starting Playwright (headless Chrome + USA proxy)...")
            pw = MusePlaywright(proxy_url=proxy_url, headless=True)

            # OTP callable: dipanggil dari dalam Playwright setelah browser request OTP
            def get_otp_for_browser(after_ts: float = None):
                return otp_reader.wait_for_otp(email, after_ts=after_ts)

            pw_result = pw.register(
                email         = email,
                otp_fn        = get_otp_for_browser,
                first_name    = first,
                last_name     = last,
                date_of_birth = dob,
            )

            if pw_result.get("success"):
                session_token = pw_result.get("session_token", "")
                result.session_token = session_token
                result.steps_completed.append("playwright_register")
                result.success = True

                write_success(
                    email=email,
                    session_token=session_token or "NO_SESSION",
                    outlook_credentials=email_line,
                )
                log.info(f"[Creator] SUCCESS: {email} | session={'OK' if session_token else 'EMPTY'}")
            else:
                err = pw_result.get("error", "Playwright registration failed")
                raise RuntimeError(err)

        except Exception as e:
            err_str = str(e)
            result.error = err_str
            log.error(f"[Creator] FAILED: {email} — {err_str[:200]}")
            if "already" in err_str.lower() or "alreadyRegistered" in err_str:
                _mark_used(email)
            else:
                write_failed(email=email, reason=err_str)

        return result
