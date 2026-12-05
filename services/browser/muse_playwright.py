"""
services/browser/muse_playwright.py
Muse AI registration via Playwright - berdasarkan screenshot actual UI
"""
import time
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
from config import settings
from utils.logger import get_logger

log = get_logger("playwright")
BASE    = settings.MUSE_BASE_URL
TIMEOUT = 30_000


def _proxy_dict(proxy_url: str) -> dict:
    import urllib.parse
    p = urllib.parse.urlparse(proxy_url)
    return {
        "server":   f"{p.scheme}://{p.hostname}:{p.port}",
        "username": p.username or "",
        "password": p.password or "",
    }


class MusePlaywright:
    def __init__(self, proxy_url: str = None, headless: bool = True):
        self.proxy_url = proxy_url
        self.headless  = headless

    def register(self, email: str, otp_fn, first_name: str,
                  last_name: str, date_of_birth: str) -> dict:
        result = {"success": False, "session_token": "", "cookies": {}, "error": ""}
        proxy  = _proxy_dict(self.proxy_url) if self.proxy_url else None

        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=self.headless,
                args=["--no-sandbox", "--disable-blink-features=AutomationControlled",
                      "--disable-dev-shm-usage", "--lang=en-US"],
                proxy=proxy,
            )
            context = browser.new_context(
                locale="en-US", timezone_id="America/New_York",
                viewport={"width": 1280, "height": 720},
                user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                            "AppleWebKit/537.36 (KHTML, like Gecko) "
                            "Chrome/136.0.0.0 Safari/537.36"),
            )
            page = context.new_page()

            try:
                def ss(name=""):
                    try:
                        import time as t
                        path = f"d:/Muse AI Creator/logs/pw_{name}_{int(t.time())}.png"
                        page.screenshot(path=path)
                        log.info(f"[PW] Screenshot: {path}")
                    except Exception: pass

                # ── 1. Buka homepage ─────────────────────────────────────
                log.info(f"[PW] Opening {BASE}")
                for _att in range(3):
                    try:
                        page.goto(BASE, timeout=TIMEOUT, wait_until="domcontentloaded")
                        break
                    except Exception as te:
                        log.warning(f"[PW] Load attempt {_att+1} failed: {str(te)[:60]}")
                        if _att == 2: raise
                        time.sleep(5)
                time.sleep(2)
                ss("homepage")

                # ── 2. Klik "Use phone or email" ─────────────────────────
                log.info("[PW] Clicking 'Use phone or email'...")
                for sel in [
                    "text=Use phone or email",
                    "a:has-text('Use phone or email')",
                    "button:has-text('Use phone or email')",
                    "[data-testid='use-phone-or-email']",
                ]:
                    try:
                        el = page.locator(sel).first
                        if el.is_visible(timeout=3000):
                            el.click(); log.info(f"[PW] Clicked: {sel}"); time.sleep(2); break
                    except Exception: continue

                ss("after_use_email_click")

                # ── 3. Pilih "Create new account" jika ada ───────────────
                log.info("[PW] Looking for 'Create account' or 'Sign up'...")
                for sel in [
                    "text=Create new account",
                    "text=Create account",
                    "text=Sign up",
                    "button:has-text('Create')",
                    "a:has-text('Create')",
                    "[data-testid='signup']",
                ]:
                    try:
                        el = page.locator(sel).first
                        if el.is_visible(timeout=2000):
                            el.click(); log.info(f"[PW] Clicked: {sel}"); time.sleep(2); break
                    except Exception: continue

                ss("after_create_click")

                # ── 4. Masukkan email ─────────────────────────────────────
                log.info(f"[PW] Looking for email input...")
                email_input = None
                for sel in [
                    "input[type='email']",
                    "input[name='email']",
                    "input[autocomplete='email']",
                    "input[name='emailOrPhone']",
                    "input[placeholder*='email' i]",
                    "input[placeholder*='Email' i]",
                    "input[type='text']",  # fallback
                ]:
                    try:
                        el = page.locator(sel).first
                        if el.is_visible(timeout=4000):
                            email_input = el; log.info(f"[PW] Email input: {sel}"); break
                    except Exception: continue

                if email_input is None:
                    ss("no_email_input")
                    raise RuntimeError("[PW] Email input tidak ditemukan setelah klik")

                email_input.click()
                time.sleep(0.3)
                email_input.fill("")  # clear first
                email_input.type(email, delay=50)  # type slowly like human
                time.sleep(0.5)
                # Verify email was actually typed
                actual_val = email_input.input_value()
                log.info(f"[PW] Email entered: {actual_val}")
                if actual_val != email:
                    log.warning(f"[PW] Email mismatch! Retrying fill...")
                    email_input.fill(email)
                    time.sleep(0.5)

                # Submit email
                for sel in ["button[type='submit']", "button:has-text('Next')",
                             "button:has-text('Continue')", "button:has-text('Send')"]:
                    try:
                        btn = page.locator(sel).first
                        if btn.is_visible(timeout=2000):
                            btn.click(); log.info(f"[PW] Submit via {sel}"); break
                    except Exception: continue
                else:
                    email_input.press("Enter")

                time.sleep(3); ss("after_email_submit")

                # ── 5. Ambil OTP ──────────────────────────────────────────
                log.info("[PW] Getting OTP...")
                otp_send_ts = time.time()
                otp_code    = otp_fn(after_ts=otp_send_ts)
                log.info(f"[PW] OTP={otp_code}")

                # Masukkan OTP (coba split fields dulu)
                split_inputs = page.locator("input[maxlength='1']").all()
                if len(split_inputs) >= 4:
                    log.info(f"[PW] OTP: {len(split_inputs)} split fields")
                    for i, digit in enumerate(otp_code[:len(split_inputs)]):
                        split_inputs[i].click(); split_inputs[i].fill(digit); time.sleep(0.1)
                else:
                    otp_input = None
                    for sel in ["input[name='otp']", "input[name='code']",
                                 "input[autocomplete='one-time-code']",
                                 "input[inputmode='numeric']", "input[type='tel']",
                                 "input[placeholder*='code' i]"]:
                        try:
                            el = page.locator(sel).first
                            if el.is_visible(timeout=4000):
                                otp_input = el; break
                        except Exception: continue

                    if otp_input:
                        otp_input.fill(otp_code); otp_input.press("Enter")
                        log.info("[PW] OTP entered (single field)")
                    else:
                        ss("no_otp_input")
                        raise RuntimeError("[PW] OTP input tidak ditemukan!")

                time.sleep(4); ss("after_otp")

                # ── 6. Isi nama + DOB ─────────────────────────────────────
                log.info(f"[PW] Filling: {first_name} {last_name} | DOB={date_of_birth}")
                year, month, day = date_of_birth.split("-")

                # First name
                for sel in ["input[name='first_name']", "input[name='firstName']",
                             "input[autocomplete='given-name']", "input[placeholder*='first' i]"]:
                    try:
                        el = page.locator(sel).first
                        if el.is_visible(timeout=3000):
                            el.fill(first_name); log.info(f"[PW] first_name via {sel}"); break
                    except Exception: continue

                # Last name
                for sel in ["input[name='last_name']", "input[name='lastName']",
                             "input[autocomplete='family-name']", "input[placeholder*='last' i]"]:
                    try:
                        el = page.locator(sel).first
                        if el.is_visible(timeout=2000):
                            el.fill(last_name); log.info(f"[PW] last_name entered"); break
                    except Exception: continue

                # DOB
                for sel in ["input[type='date']", "input[name='date_of_birth']",
                             "input[name='birthday']", "input[name='dob']"]:
                    try:
                        el = page.locator(sel).first
                        if el.is_visible(timeout=2000):
                            el.fill(date_of_birth); log.info("[PW] DOB entered"); break
                    except Exception: continue
                else:
                    # Coba select dropdowns (Meta style: Month/Day/Year selects)
                    try:
                        selects = page.locator("select").all()
                        if len(selects) >= 3:
                            selects[0].select_option(value=month.lstrip("0"))  # month
                            selects[1].select_option(value=day.lstrip("0"))    # day
                            selects[2].select_option(value=year)                # year
                            log.info("[PW] DOB via select dropdowns")
                    except Exception as e:
                        log.warning(f"[PW] DOB select failed: {e}")

                ss("before_submit")
                time.sleep(1)

                # Submit
                for sel in ["button:has-text('Confirm')",
                             "button[type='submit']", "button:has-text('Continue')",
                             "button:has-text('Done')", "button:has-text('Create account')",
                             "button:has-text('Sign up')", "button:has-text('Finish')"]:
                    try:
                        btn = page.locator(sel).first
                        if btn.is_visible(timeout=3000):
                            btn.click(); log.info(f"[PW] Final submit via {sel}"); break
                    except Exception: continue

                time.sleep(8); ss("after_submit")

                # NOTE: Do NOT click "Get started" on /access/disclosure
                # Clicking it triggers credit card age verification ($1 charge)
                # The hatch_sess cookie at /access/disclosure is already valid for login
                # Users see "Create password" page (not credit card) when they first open app
                log.info(f"[PW] Staying at disclosure page (no credit card needed): {page.url}")
                ss("at_disclosure")
                time.sleep(1)

                # STEP 2: Join waitlist via UI click (if still showing)
                try:
                    wl = page.locator("button:has-text('Join waitlist'), a:has-text('Join waitlist')").first
                    if wl.is_visible(timeout=5000):
                        log.info("[PW] Clicking Join waitlist...")
                        wl.click(); time.sleep(4)
                except Exception: pass

                # STEP 3: Join waitlist via API (now session is valid)
                waitlist_js = """
                    (async () => {
                        const r = await fetch("/api/hatch/waitlist", {
                            method: "POST",
                            headers: {"Content-Type": "application/json"},
                            body: JSON.stringify({source: "geogated_web"})
                        });
                        return {status: r.status, ok: r.ok};
                    })()
                """
                try:
                    wl_r = page.evaluate(waitlist_js)
                    log.info(f"[PW] Waitlist API: {wl_r}")
                    time.sleep(2); ss("after_waitlist")
                except Exception as we:
                    log.debug(f"[PW] Waitlist API err: {we}")

                # Set password via API (new accounts have no password)
                muse_password = "Akunlama@123"
                setpwd_js = f"""
                    (async () => {{
                        const r = await fetch("/api/auth/native/recovery-complete", {{
                            method: "POST",
                            headers: {{"Content-Type": "application/json"}},
                            body: JSON.stringify({{password: "{muse_password}", logout_other_sessions: false}})
                        }});
                        return {{status: r.status, ok: r.ok}};
                    }})()
                """
                try:
                    pwd_r = page.evaluate(setpwd_js)
                    log.info(f"[PW] Set password: {pwd_r}")
                except Exception as pe:
                    log.debug(f"[PW] Set password err: {pe}")

                # Redeem invite code B6OMPD
                invite_code = settings.MUSE_INVITE_CODE
                log.info(f"[PW] Redeeming {invite_code}")
                redeemed = False
                # Try settings page (gear icon) for redeem code
                for rpath in ["/settings/redeem", "/settings", "/redeem", "/invite", "/access"]:
                    if redeemed: break
                    try:
                        page.goto(BASE + rpath, timeout=10000, wait_until="domcontentloaded")
                        time.sleep(2)
                        # Look for any redeem-related text/input
                        for isel in ["input[placeholder*='code' i]", "input[name*='redeem' i]",
                                     "input[name*='invite' i]", "input[name*='token' i]",
                                     "input[placeholder*='invite' i]", "input[type='text']"]:
                            try:
                                inp = page.locator(isel).first
                                if inp.is_visible(timeout=2000):
                                    inp.fill(invite_code)
                                    for bsel in ["button:has-text('Redeem')", "button:has-text('Apply')",
                                                 "button:has-text('Submit')", "button[type='submit']"]:
                                        try:
                                            b = page.locator(bsel).first
                                            if b.is_visible(timeout=2000):
                                                b.click(); redeemed=True
                                                log.info(f"[PW] B6OMPD redeemed via {rpath}"); break
                                        except Exception: continue
                                    if redeemed: break
                            except Exception: continue
                    except Exception: continue
                if not redeemed: log.warning("[PW] B6OMPD redeem failed - do manually")
                ss("after_redeem")

                # ── 7. Ambil cookies ──────────────────────────────────────
                log.info("[PW] Extracting cookies...")
                cookies = {c["name"]: c["value"] for c in context.cookies()}
                log.info(f"[PW] Cookies: {list(cookies.keys())}")
                current_url = page.url
                log.info(f"[PW] Final URL: {current_url}")

                session_token = ""
                for key in ("hatch_sess", "muse_session", "sessionid", "session",
                            "hatch_native_auth_temp", "hatch_token", "access_token"):
                    if key in cookies:
                        session_token = cookies[key]; log.info(f"[PW] Session key: {key}"); break
                if not session_token and cookies:
                    session_token = "; ".join(f"{k}={v}" for k, v in list(cookies.items())[:8])

                on_valid = any(x in current_url for x in ["/access", "/home", "/feed", "/create"])
                has_sess = bool(session_token)
                success  = on_valid or has_sess

                result.update({
                    "success":       success,
                    "session_token": session_token,
                    "cookies":       cookies,
                    "final_url":     current_url,
                })
                log.info(f"[PW] Result: success={success} | url={current_url}")

            except Exception as e:
                result["error"] = str(e)
                log.error(f"[PW] Error: {e}")
                ss("pw_error")
            finally:
                browser.close()

        return result
