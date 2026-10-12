import time
import multiprocessing as mp

from Fr_subl1ml2m import comprehensive_Fr_subl1ml2m_verification
from Fr_subl1ml2n import comprehensive_Fr_subl1ml2n_verification
from Fr_subl1ms2m import comprehensive_Fr_subl1ms2m_verification
from Fr_subl1ms2n import comprehensive_Fr_subl1ms2n_verification
from Fr_subl1nl2m import comprehensive_Fr_subl1nl2m_verification
from Fr_subl1nl2n import comprehensive_Fr_subl1nl2n_verification
from Fr_subl1ns2 import comprehensive_Fr_subl1ns2_verification
from Fr_subs1l2n import comprehensive_Fr_subs1l2n_verification
from Fr_subs1ml2m import comprehensive_Fr_subs1ml2m_verification
from Fr_subs1nl2m import comprehensive_Fr_subs1nl2m_verification
from Fr_subs1s2 import comprehensive_Fr_subs1s2_verification

TASK_MAP = {
    'comprehensive_Fr_subl1ml2m_verification': comprehensive_Fr_subl1ml2m_verification,
    'comprehensive_Fr_subl1ml2n_verification': comprehensive_Fr_subl1ml2n_verification,
    'comprehensive_Fr_subl1ms2m_verification': comprehensive_Fr_subl1ms2m_verification,
    'comprehensive_Fr_subl1ms2n_verification': comprehensive_Fr_subl1ms2n_verification,
    'comprehensive_Fr_subl1nl2m_verification': comprehensive_Fr_subl1nl2m_verification,
    'comprehensive_Fr_subl1nl2n_verification': comprehensive_Fr_subl1nl2n_verification,
    'comprehensive_Fr_subl1ns2_verification':  comprehensive_Fr_subl1ns2_verification,
    'comprehensive_Fr_subs1l2n_verification':  comprehensive_Fr_subs1l2n_verification,
    'comprehensive_Fr_subs1ml2m_verification': comprehensive_Fr_subs1ml2m_verification,
    'comprehensive_Fr_subs1nl2m_verification': comprehensive_Fr_subs1nl2m_verification,
    'comprehensive_Fr_subs1s2_verification':   comprehensive_Fr_subs1s2_verification,
}


def _worker(fn_name: str, q: mp.Queue):
    """
    Worker function for isolated process execution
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
    Run verification function in isolated process with optional timeout
    """
    ctx = mp.get_context('spawn')
    q = ctx.Queue()
    p = ctx.Process(target=_worker, args=(fn_name, q))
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
        'comprehensive_Fr_subl1ml2m_verification',
        'comprehensive_Fr_subl1ml2n_verification',
        'comprehensive_Fr_subl1ms2m_verification',
        'comprehensive_Fr_subl1ms2n_verification',
        'comprehensive_Fr_subl1nl2m_verification',
        'comprehensive_Fr_subl1nl2n_verification',
        'comprehensive_Fr_subl1ns2_verification',
        'comprehensive_Fr_subs1l2n_verification',
        'comprehensive_Fr_subs1ml2m_verification',
        'comprehensive_Fr_subs1nl2m_verification',
        'comprehensive_Fr_subs1s2_verification',
    ]

    PER_TASK_TIMEOUT = None


    all_passed = True
    for name in task_order:
        res = run_isolated(name, timeout=PER_TASK_TIMEOUT)
        if res['status'] != 'ok' or res.get('error'):
            all_passed = False

    total = time.time() - start_time

    print(f"\n=== Verifying Fr_sub ===", flush=True)
    print(f"Fr_sub: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f"Total run time = {total}s")
