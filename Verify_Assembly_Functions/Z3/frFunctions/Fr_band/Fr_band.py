import time
import multiprocessing as mp

from Fr_andl1ml2m import comprehensive_verification_Fr_andl1ml2m
from Fr_andl1ml2n import comprehensive_verification_Fr_andl1ml2n
from Fr_andl1ms2 import comprehensive_verification_Fr_andl1ms2
from Fr_andl1nl2m import comprehensive_verification_Fr_andl1nl2m
from Fr_andl1nl2n import comprehensive_verification_Fr_andl1nl2n
from Fr_andl1ns2 import comprehensive_verification_Fr_andl1ns2
from Fr_ands1l2m import comprehensive_verification_Fr_ands1l2m
from Fr_ands1l2n import comprehensive_verification_Fr_ands1l2n
from Fr_ands1s2 import comprehensive_verification_Fr_ands1s2


TASK_MAP = {
    'comprehensive_verification_Fr_andl1ml2m': comprehensive_verification_Fr_andl1ml2m,
    'comprehensive_verification_Fr_andl1ml2n': comprehensive_verification_Fr_andl1ml2n,
    'comprehensive_verification_Fr_andl1ms2':  comprehensive_verification_Fr_andl1ms2,
    'comprehensive_verification_Fr_andl1nl2m': comprehensive_verification_Fr_andl1nl2m,
    'comprehensive_verification_Fr_andl1nl2n': comprehensive_verification_Fr_andl1nl2n,
    'comprehensive_verification_Fr_andl1ns2':  comprehensive_verification_Fr_andl1ns2,
    'comprehensive_verification_Fr_ands1l2m':  comprehensive_verification_Fr_ands1l2m,
    'comprehensive_verification_Fr_ands1l2n':  comprehensive_verification_Fr_ands1l2n,
    'comprehensive_verification_Fr_ands1s2':   comprehensive_verification_Fr_ands1s2,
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
        'comprehensive_verification_Fr_andl1ml2m',
        'comprehensive_verification_Fr_andl1ml2n',
        'comprehensive_verification_Fr_andl1ms2',
        'comprehensive_verification_Fr_andl1nl2m',
        'comprehensive_verification_Fr_andl1nl2n',
        'comprehensive_verification_Fr_andl1ns2',
        'comprehensive_verification_Fr_ands1l2m',
        'comprehensive_verification_Fr_ands1l2n',
        'comprehensive_verification_Fr_ands1s2',
    ]


    PER_TASK_TIMEOUT = None


    all_passed = True
    for name in task_order:
        res = run_isolated(name, timeout=PER_TASK_TIMEOUT)
        if res['status'] != 'ok' or res.get('error'):
            all_passed = False

    total = time.time() - start_time

    print(f"\n=== Verifying Fr_band ===", flush=True)
    print(f"Fr_band: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {total}s')
