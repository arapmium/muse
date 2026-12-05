"""services/otp/outlook_reader.py - Dengan timestamp filtering"""
import time, requests
from datetime import datetime, timezone
from config import settings
from utils.logger import get_logger
log = get_logger("otp")
BASE_URL = "https://outlookreader.my.id/api/v1"
_credentials_cache: dict = {}

def load_credentials_from_emailsfile(filepath=None):
    import os
    if filepath is None:
        filepath = os.path.join(os.path.dirname(__file__), "..", "..", "emails.txt")
    filepath = os.path.abspath(filepath)
    if not os.path.exists(filepath): return
    count = 0
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"): continue
            if "|" in line:
                email = line.split("|")[0].strip().lower()
                _credentials_cache[email] = line
                count += 1
    log.debug(f"[OTP] Loaded {count} credentials dari emails.txt")

def get_credentials(email: str):
    if not _credentials_cache: load_credentials_from_emailsfile()
    return _credentials_cache.get(email.lower())

class OutlookOTPReader:
    def __init__(self):
        self.api_key  = settings.OUTLOOK_API_KEY
        self.timeout  = settings.OTP_TIMEOUT_SECONDS
        self.interval = settings.OTP_POLL_INTERVAL

    def _headers(self):
        return {"Content-Type":"application/json","Accept":"application/json","X-API-Key":self.api_key}

    def _post_otp(self, credentials: str) -> dict | None:
        try:
            r = requests.post(f"{BASE_URL}/otp",
                              json={"credentials":credentials,"mode":"oauth2"},
                              headers=self._headers(), timeout=25)
            if r.status_code == 429:
                time.sleep(int(r.headers.get("Retry-After",5))); return None
            if r.status_code not in (200,201): return None
            return r.json()
        except Exception as e:
            log.warning(f"[OTP] Error: {e}"); return None

    def prime(self, email: str) -> bool:
        creds = get_credentials(email)
        if not creds: return False
        log.info(f"[OTP] Priming inbox {email}...")
        data = self._post_otp(creds)
        if data is not None:
            log.info("[OTP] Prime OK")
            return True
        log.warning("[OTP] Prime gagal")
        return False

    def wait_for_otp(self, email: str, after_ts: float = None) -> str:
        """
        Poll OTP. Jika after_ts diberikan, hanya terima OTP yang diterima
        SETELAH timestamp tersebut (UTC). Ini mencegah OTP lama terbaca.

        Args:
            email:    Email target
            after_ts: Unix timestamp (time.time()) minimal waktu email OTP diterima
        """
        creds = get_credentials(email)
        if not creds: raise ValueError(f"No credentials for {email}")
        log.info(f"[OTP] Polling {email} (max {self.timeout}s, after={after_ts})")
        elapsed, attempt = 0, 0

        while elapsed < self.timeout:
            attempt += 1
            data = self._post_otp(creds)
            if data and data.get("success"):
                otp = data.get("code")
                if otp and str(otp).strip().isdigit():
                    # Filter by timestamp jika after_ts diberikan
                    if after_ts:
                        received_at_str = data.get("codeSource", {}).get("receivedAt", "")
                        if received_at_str:
                            try:
                                received_dt = datetime.fromisoformat(
                                    received_at_str.replace("Z", "+00:00"))
                                received_ts = received_dt.timestamp()
                                if received_ts < after_ts - 5:  # toleransi 5 detik
                                    log.debug(f"[OTP] OTP={otp} terlalu lama "
                                              f"(received={received_at_str}) — skip")
                                    log.debug(f"[OTP] Belum ada OTP baru #{attempt} elapsed={elapsed}s")
                                    time.sleep(self.interval)
                                    elapsed += self.interval
                                    continue
                            except Exception as ts_err:
                                log.debug(f"[OTP] Parse timestamp gagal: {ts_err}")
                    log.info(f"[OTP] OTP={otp} (attempt #{attempt}, elapsed={elapsed}s)")
                    return str(otp).strip()
            log.debug(f"[OTP] Belum ada #{attempt} elapsed={elapsed}s")
            time.sleep(self.interval)
            elapsed += self.interval
        raise TimeoutError(f"OTP timeout {self.timeout}s untuk {email}")

otp_reader = OutlookOTPReader()
load_credentials_from_emailsfile()
