"""core/runner.py - Thread runner dengan graceful Ctrl+C"""
import signal, time, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List
from config import settings
from core.account_creator import AccountCreator
from core.models import Result
from utils.logger import get_logger
log = get_logger("runner")
try:
    from tqdm import tqdm
    _HAS_TQDM = True
except ImportError:
    _HAS_TQDM = False
_print_lock = threading.Lock()
_stop_event = threading.Event()

def _safe_print(msg):
    with _print_lock: print(msg, flush=True)

def run_single(email_line: str, use_proxy: bool = True) -> Result:
    if _stop_event.is_set():
        return Result(email=email_line.split("|")[0], success=False, error="Dibatalkan")
    return AccountCreator(use_proxy=use_proxy).create(email_line)

def run_batch(emails: List[str], max_threads: int = None,
              use_proxy: bool = True, delay_between: float = 1.5) -> List[Result]:
    global _stop_event
    _stop_event = threading.Event()
    max_threads = max_threads or settings.MAX_THREADS
    total = len(emails)
    log.info(f"[Runner] {total} email | {max_threads} threads | proxy={'ON' if use_proxy else 'OFF'}")
    log.info("[Runner] Ctrl+C sekali = graceful | dua kali = force quit")
    pbar = tqdm(total=total, desc="Progress", unit="akun") if _HAS_TQDM else None
    orig_sig = signal.getsignal(signal.SIGINT)
    def _on_ctrl_c(sig, frame):
        if not _stop_event.is_set():
            _safe_print("\n[!] Ctrl+C - menunggu thread aktif selesai...")
            _stop_event.set()
        else:
            signal.signal(signal.SIGINT, orig_sig)
            raise KeyboardInterrupt
    signal.signal(signal.SIGINT, _on_ctrl_c)
    results = []
    done = 0
    try:
        with ThreadPoolExecutor(max_workers=max_threads, thread_name_prefix="muse") as ex:
            futures = {}
            for el in emails:
                if _stop_event.is_set(): break
                f = ex.submit(run_single, el, use_proxy)
                futures[f] = el
                for _ in range(int(delay_between / 0.1)):
                    if _stop_event.is_set(): break
                    time.sleep(0.1)
            for f in as_completed(futures):
                done += 1
                el = futures[f]
                email = el.split("|")[0]
                try:
                    r = f.result()
                    _safe_print(f"[{done}/{total}] {'OK' if r.success else 'FAIL'} {email}")
                    results.append(r)
                except Exception as e:
                    log.error(f"[Runner] Exception {email}: {e}")
                    results.append(Result(email=email, success=False, error=str(e)))
                finally:
                    if pbar: pbar.update(1)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, orig_sig)
        if pbar: pbar.close()
    ok   = sum(1 for r in results if r.success)
    fail = len(results) - ok
    log.info(f"[Runner] SELESAI: {ok} sukses | {fail} gagal | {total-len(results)} diskip")
    return results
