import time
import multiprocessing as mp

from Fr_mul_l1ml2m import comprehensive_Fr_mul_l1ml2m_verification
from Fr_mul_l1ml2n import comprehensive_Fr_mul_l1ml2n_verification
from Fr_mul_l1ms2m import comprehensive_Fr_mul_l1ms2m_verification
from Fr_mul_l1ms2n import comprehensive_Fr_mul_l1ms2n_verification
from Fr_mul_l1nl2m import comprehensive_Fr_mul_l1nl2m_verification
from Fr_mul_l1nl2n import comprehensive_Fr_mul_l1nl2n_verification
from Fr_mul_l1ns2m import comprehensive_Fr_mul_l1ns2m_verification
from Fr_mul_l1ns2n import comprehensive_Fr_mul_l1ns2n_verification
from Fr_mul_s1ml2m import comprehensive_Fr_mul_s1ml2m_verification
from Fr_mul_s1ml2n import comprehensive_Fr_mul_s1ml2n_verification
from Fr_mul_s1nl2m import comprehensive_Fr_mul_s1nl2m_verification
from Fr_mul_s1nl2n import comprehensive_Fr_mul_s1nl2n_verification
from Fr_muls1s2_no_overflow import comprehensive_Fr_mul_s1s2_no_overflow_verification
from Fr_muls1s2_overflow import comprehensive_Fr_mul_s1s2_overflow_verification


TASK_MAP = {
    'comprehensive_Fr_mul_s1nl2m_verification': comprehensive_Fr_mul_s1nl2m_verification,
    'comprehensive_Fr_mul_s1ml2m_verification': comprehensive_Fr_mul_s1ml2m_verification,
    'comprehensive_Fr_mul_s1ml2n_verification': comprehensive_Fr_mul_s1ml2n_verification,
    'comprehensive_Fr_mul_s1nl2n_verification': comprehensive_Fr_mul_s1nl2n_verification,
    'comprehensive_Fr_mul_l1ml2m_verification': comprehensive_Fr_mul_l1ml2m_verification,
    'comprehensive_Fr_mul_l1ml2n_verification': comprehensive_Fr_mul_l1ml2n_verification,
    'comprehensive_Fr_mul_l1ms2m_verification': comprehensive_Fr_mul_l1ms2m_verification,
    'comprehensive_Fr_mul_l1ms2n_verification': comprehensive_Fr_mul_l1ms2n_verification,
    'comprehensive_Fr_mul_l1nl2m_verification': comprehensive_Fr_mul_l1nl2m_verification,
    'comprehensive_Fr_mul_l1nl2n_verification': comprehensive_Fr_mul_l1nl2n_verification,
    'comprehensive_Fr_mul_l1ns2m_verification': comprehensive_Fr_mul_l1ns2m_verification,
    'comprehensive_Fr_mul_l1ns2n_verification': comprehensive_Fr_mul_l1ns2n_verification,
    'comprehensive_Fr_mul_s1s2_no_overflow_verification': comprehensive_Fr_mul_s1s2_no_overflow_verification,
    'comprehensive_Fr_mul_s1s2_overflow_verification': comprehensive_Fr_mul_s1s2_overflow_verification,
}


def _worker(fn_name: str, q: mp.Queue):
    """
    Execute specified task in subprocess, catch exceptions and return results
    """
    start = time.time()
    status, err = 'ok', None
    try:
        TASK_MAP[fn_name]()
    except Exception as e:
        status, err = 'error', repr(e)
    finally:
        q.put({
            'name': fn_name,
            'status': status,
            'error': err,
            'seconds': time.time() - start
        })


def run_isolated(fn_name: str, timeout: float | None = None):
    """
    Run a task in isolated process; supports timeout
    """
    ctx = mp.get_context('spawn')
    q = ctx.Queue()
    p = ctx.Process(target=_worker, args=(fn_name, q), daemon=False)
    p.start()
    p.join(timeout)

    if p.is_alive():
        p.terminate()
        p.join()
        return {'name': fn_name, 'status': 'timeout', 'error': None, 'seconds': None}

    return q.get() if not q.empty() else {'name': fn_name, 'status': 'crashed', 'error': None, 'seconds': None}


if __name__ == '__main__':
    mp.set_start_method('spawn', force=True)
    start_time = time.time()

    task_order = [
        'comprehensive_Fr_mul_s1nl2m_verification',
        'comprehensive_Fr_mul_s1ml2m_verification',
        'comprehensive_Fr_mul_s1ml2n_verification',
        'comprehensive_Fr_mul_s1nl2n_verification',
        'comprehensive_Fr_mul_l1ml2m_verification',
        'comprehensive_Fr_mul_l1ml2n_verification',
        'comprehensive_Fr_mul_l1ms2m_verification',
        'comprehensive_Fr_mul_l1ms2n_verification',
        'comprehensive_Fr_mul_l1nl2m_verification',
        'comprehensive_Fr_mul_l1nl2n_verification',
        'comprehensive_Fr_mul_l1ns2m_verification',
        'comprehensive_Fr_mul_l1ns2n_verification',
        'comprehensive_Fr_mul_s1s2_no_overflow_verification',
        'comprehensive_Fr_mul_s1s2_overflow_verification',
    ]


    PER_TASK_TIMEOUT = None


    all_passed = True
    for name in task_order:
        res = run_isolated(name, timeout=PER_TASK_TIMEOUT)
        if res['status'] != 'ok' or res.get('error'):
            all_passed = False

    total = time.time() - start_time

    print(f"\n=== Verifying Fr_mul ===", flush=True)
    print(f"Fr_mul: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f"Total run time = {total}s")
