"""utils/email_parser.py"""
import os
from utils.result_writer import load_used_emails

_ROOT = os.path.join(os.path.dirname(__file__), "..")

def load_emails(filepath=None) -> list:
    path = filepath or os.path.abspath(os.path.join(_ROOT, "emails.txt"))
    emails = []
    used   = load_used_emails()
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"): continue
            email = line.split("|")[0].strip().lower()
            if email and "@" in email:
                emails.append(line)
    return emails

def load_remaining_emails(filepath=None) -> list:
    path = filepath or os.path.abspath(os.path.join(_ROOT, "emails.txt"))
    used = load_used_emails()
    emails = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"): continue
            email = line.split("|")[0].strip().lower()
            if email and "@" in email and email not in used:
                emails.append(line)
    return emails
