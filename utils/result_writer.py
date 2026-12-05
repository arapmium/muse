"""utils/result_writer.py - Split output ke 2 file"""
import os, threading, urllib.parse

_lock = threading.Lock()
_ROOT = os.path.join(os.path.dirname(__file__), "..")

# File 1: Muse AI accounts - JS cookie command siap paste
_ACCOUNT_FILE = os.path.abspath(os.path.join(_ROOT, "result_account.txt"))
# File 2: Outlook credentials backup
_RESULT_FILE  = os.path.abspath(os.path.join(_ROOT, "result.txt"))
_FAILED_FILE  = os.path.abspath(os.path.join(_ROOT, "failed.txt"))
_USED_FILE    = os.path.abspath(os.path.join(_ROOT, "emails_used.txt"))


def _append(filepath: str, line: str):
    with _lock:
        with open(filepath, "a", encoding="utf-8") as f:
            f.write(line)


def _mark_used(email: str):
    _append(_USED_FILE, f"{email}\n")


def _make_cookie_cmd(session_token: str) -> str:
    """Buat JS command siap paste di browser console."""
    # Decode URL-encoding jika ada (%3A -> :, dll)
    token_decoded = urllib.parse.unquote(session_token)
    return (
        f'document.cookie = "session={token_decoded}; path=/; domain=muse.ai"'
    )


def write_success(email: str, session_token: str, outlook_credentials: str):
    """
    outlook_credentials = baris dari emails.txt:
      email|pass|refresh_token|client_id

    OUTPUT:
      result_account.txt  -> email|JS_COOKIE_COMMAND  (siap paste di console)
      result.txt          -> email|pass|refresh_token|client_id
    """
    # Parse outlook credentials
    parts = outlook_credentials.strip().split("|")
    out_email   = parts[0] if len(parts) > 0 else email
    out_pass    = parts[1] if len(parts) > 1 else ""
    out_refresh = parts[2] if len(parts) > 2 else ""
    out_cid     = parts[3] if len(parts) > 3 else ""

    # Buat JS cookie command
    cookie_cmd = _make_cookie_cmd(session_token)

    # File 1: email|JS_COOKIE_COMMAND
    _append(_ACCOUNT_FILE, f"{email}|{cookie_cmd}\n")

    # File 2: Outlook credentials backup
    _append(_RESULT_FILE, f"{out_email}|{out_pass}|{out_refresh}|{out_cid}\n")

    _mark_used(email)


def write_failed(email: str, reason: str):
    reason_clean = str(reason).replace("\n", " ")[:200]
    _append(_FAILED_FILE, f"{email}:{reason_clean}\n")


def load_used_emails(filepath=None) -> set:
    target = filepath or _USED_FILE
    used = set()
    if not os.path.exists(target): return used
    with open(target, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            e = line.strip().lower()
            if e and "@" in e: used.add(e)
    return used
