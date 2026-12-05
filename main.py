"""
main.py - Muse AI Account Creator Bot
Usage:
  python main.py                    -> Interactive menu (batch)
  python main.py --test EMAIL_LINE  -> Test 1 email
  python main.py --no-proxy         -> Tanpa proxy (pasti 403)
  python main.py --resume           -> Skip email yang sudah diproses
  python main.py --threads 5        -> Custom thread count
"""
import sys, os, io
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utils.logger import get_logger
log = get_logger("main")

BANNER = """
========================================================
   Muse AI - Account Creator Bot
   Output: email|session|email_outlook|pass|refresh|cid
   Invite: B6OMPD (1 BILLION tokens)
========================================================"""

def parse_args():
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--test",      "-t", metavar="EMAIL_LINE")
    p.add_argument("--threads",   "-n", type=int, default=None)
    p.add_argument("--limit",     "-l", type=int, default=None)
    p.add_argument("--no-proxy",        action="store_true")
    p.add_argument("--resume",          action="store_true")
    p.add_argument("--yes",       "-y", action="store_true")
    return p.parse_args()

def interactive_menu(total, threads, use_proxy):
    print(f"\n  Total email tersedia : {total}")
    print(f"  Proxy USA            : {'ON' if use_proxy else 'OFF (AKAN 403!)'}")
    print(f"  Threads              : {threads}")
    print(f"  Invite code          : B6OMPD")
    print()
    while True:
        try:
            jawab = input(f"  Berapa akun mau dibuat? [Enter = semua {total}]: ").strip()
            limit = total if jawab == "" else int(jawab)
            if limit > total: limit = total
            break
        except (ValueError, EOFError, KeyboardInterrupt):
            if jawab == "": return None
    while True:
        try:
            jawab = input(f"  Jumlah thread? [Enter = {threads}]: ").strip()
            thr   = threads if jawab == "" else max(1, min(20, int(jawab)))
            break
        except (ValueError, EOFError, KeyboardInterrupt):
            return None
    print(f"\n  >> Proses {limit} akun dengan {thr} thread")
    try:
        if input("  Mulai? [Y/n]: ").strip().lower() in ("n","no"): return None
    except (EOFError, KeyboardInterrupt): return None
    return {"limit": limit, "threads": thr}

def main():
    args = parse_args()
    use_proxy = not args.no_proxy
    print(BANNER); print()

    if args.test:
        log.info(f"[Main] TEST MODE: {args.test} (proxy={'ON' if use_proxy else 'OFF'})")
        from core.account_creator import AccountCreator
        r = AccountCreator(use_proxy=use_proxy).create(args.test)
        print("\n" + "="*60)
        print(r.summary())
        print("="*60)
        return

    from utils.email_parser import load_emails, load_remaining_emails
    from core.runner import run_batch
    from config import settings

    try:
        emails = load_remaining_emails() if args.resume else load_emails()
    except FileNotFoundError as e:
        log.error(f"[Main] {e} — buat emails.txt dulu"); sys.exit(1)
    if not emails:
        log.warning("[Main] Tidak ada email. Cek emails.txt / emails_used.txt"); sys.exit(0)

    threads = args.threads or settings.MAX_THREADS
    if args.yes:
        limit, thr = args.limit or len(emails), threads
    else:
        cfg = interactive_menu(len(emails), threads, use_proxy)
        if cfg is None: print("\n  Dibatalkan."); sys.exit(0)
        limit, thr = cfg["limit"], cfg["threads"]

    run_batch(emails=emails[:limit], max_threads=thr, use_proxy=use_proxy)

if __name__ == "__main__":
    main()
