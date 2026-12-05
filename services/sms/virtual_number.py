"""services/sms/virtual_number.py - SMSBower + 5SIM untuk Instagram OTP"""
import re
import time
import requests
from config import settings
from core.logger import log

SMS_PROVIDER      = settings.SMS_PROVIDER
SMSBOWER_KEY      = settings.SMSBOWER_KEY
SMSBOWER_BASE     = settings.SMSBOWER_BASE
INSTAGRAM_SERVICE = settings.INSTAGRAM_SERVICE
FIVESIM_TOKEN     = settings.FIVESIM_TOKEN
FIVESIM_BASE      = settings.FIVESIM_BASE

POLL_INTERVAL    = 4
MAX_WAIT_SECONDS = 180

SUPPORTED_COUNTRIES = {
    "id": {"id": 6,  "prefix": "62", "5sim_country": "indonesia"},
    "us": {"id": 12, "prefix": "1",  "5sim_country": "usa"},
    "ca": {"id": 36, "prefix": "1",  "5sim_country": "canada"},
}

def get_country_info(val="us"):
    return SUPPORTED_COUNTRIES.get(str(val or "us").lower(), SUPPORTED_COUNTRIES["us"])


def smsbower_balance():
    try:
        r = requests.get(SMSBOWER_BASE, params={"api_key": SMSBOWER_KEY, "action": "getBalance"}, timeout=8)
        if r.text.startswith("ACCESS_BALANCE:"):
            return float(r.text.split(":")[1])
    except Exception as e:
        log.warning(f"[SMS] balance err: {e}")
    return 0.0

def smsbower_get_number(service=None, country=12):
    service = service or INSTAGRAM_SERVICE
    try:
        r = requests.get(SMSBOWER_BASE, params={
            "api_key": SMSBOWER_KEY, "action": "getNumber",
            "service": service, "country": country,
        }, timeout=15)
        text = r.text.strip()
        log.debug(f"[SMS] getNumber: {text}")
        if text.startswith("ACCESS_NUMBER:"):
            parts = text.split(":")
            return str(parts[1]), str(parts[2])
        log.warning(f"[SMS] SMSBower err: {text}")
    except Exception as e:
        log.error(f"[SMS] getNumber exc: {e}")
    return None, None

def smsbower_set_status(activation_id, status):
    try:
        r = requests.get(SMSBOWER_BASE, params={
            "api_key": SMSBOWER_KEY, "action": "setStatus",
            "id": str(activation_id), "status": status,
        }, timeout=10)
        return r.text.strip()
    except Exception:
        return ""

def smsbower_get_sms(activation_id):
    try:
        r = requests.get(SMSBOWER_BASE, params={
            "api_key": SMSBOWER_KEY, "action": "getStatus", "id": str(activation_id),
        }, timeout=10)
        text = r.text.strip()
        if text.startswith("STATUS_OK:"):
            val = text.split(":", 1)[1]
            codes = re.findall(r'\b(\d{6})\b', val)
            return codes[0] if codes else val
    except Exception:
        pass
    return ""

def fivesim_buy_number(country="usa", product="instagram"):
    for op in ["virtual65", "virtual58", "any"]:
        url = f"{FIVESIM_BASE}/user/buy/activation/{country}/{op}/{product}"
        try:
            r = requests.get(url, headers={
                "Authorization": f"Bearer {FIVESIM_TOKEN}", "Accept": "application/json"
            }, timeout=15)
            if r.status_code == 200:
                data = r.json()
                return str(data["id"]), str(data["phone"])
        except Exception:
            pass
    return None, None

def fivesim_get_sms(order_id):
    try:
        r = requests.get(f"{FIVESIM_BASE}/user/check/{order_id}",
                         headers={"Authorization": f"Bearer {FIVESIM_TOKEN}", "Accept": "application/json"}, timeout=10)
        if r.status_code == 200:
            for sms in (r.json().get("sms") or []):
                codes = re.findall(r'\b(\d{6})\b', sms.get("text", ""))
                if codes:
                    return codes[0]
    except Exception:
        pass
    return ""

def fivesim_cancel(order_id):
    try:
        requests.get(f"{FIVESIM_BASE}/user/cancel/{order_id}",
                     headers={"Authorization": f"Bearer {FIVESIM_TOKEN}"}, timeout=8)
    except Exception:
        pass

def fivesim_finish(order_id):
    try:
        requests.get(f"{FIVESIM_BASE}/user/finish/{order_id}",
                     headers={"Authorization": f"Bearer {FIVESIM_TOKEN}"}, timeout=8)
    except Exception:
        pass


def get_phone_number(country_key="us"):
    """Ambil nomor virtual. Returns: (phone_e164, activation_id, provider)"""
    cinfo = get_country_info(country_key)

    # SMSBower dulu
    bal = smsbower_balance()
    log.info(f"[SMS] SMSBower saldo: ${bal:.3f}")
    if bal >= 0.01:
        act_id, phone_raw = smsbower_get_number(INSTAGRAM_SERVICE, cinfo["id"])
        if act_id and phone_raw:
            phone = f"+{phone_raw}" if not phone_raw.startswith("+") else phone_raw
            smsbower_set_status(act_id, 1)
            log.info(f"[SMS] SMSBower: {phone} (ID: {act_id})")
            return phone, act_id, "smsbower"

    # Fallback 5SIM
    if FIVESIM_TOKEN:
        act_id, phone_raw = fivesim_buy_number(cinfo["5sim_country"], "instagram")
        if act_id and phone_raw:
            phone = f"+{phone_raw}" if not phone_raw.startswith("+") else phone_raw
            log.info(f"[SMS] 5SIM: {phone} (ID: {act_id})")
            return phone, act_id, "5sim"

    log.error("[SMS] Semua provider SMS gagal!")
    return None, None, None


def wait_for_otp(activation_id, provider="smsbower", max_wait=MAX_WAIT_SECONDS):
    """Poll SMS OTP sampai masuk atau timeout."""
    log.info(f"[SMS] Menunggu OTP dari {provider.upper()} (timeout: {max_wait}s)...")
    elapsed = 0
    while elapsed < max_wait:
        time.sleep(POLL_INTERVAL)
        elapsed += POLL_INTERVAL
        otp = smsbower_get_sms(activation_id) if provider == "smsbower" else fivesim_get_sms(activation_id)
        if otp:
            log.info(f"[SMS] OTP: {otp} ({elapsed}s)")
            if provider == "smsbower":
                smsbower_set_status(activation_id, 6)
            else:
                fivesim_finish(activation_id)
            return otp
        if elapsed % 20 == 0:
            log.debug(f"[SMS] Waiting OTP... {elapsed}s/{max_wait}s")
    log.warning(f"[SMS] Timeout {max_wait}s")
    cancel_number(activation_id, provider)
    return ""


def cancel_number(activation_id, provider="smsbower"):
    if not activation_id:
        return
    if provider == "smsbower":
        smsbower_set_status(activation_id, 8)
    else:
        fivesim_cancel(activation_id)
