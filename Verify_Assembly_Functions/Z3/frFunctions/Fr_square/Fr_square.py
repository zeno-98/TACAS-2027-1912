import time
from z3 import unsat

from verify_square_l1m import verify_square_l1m_consistency
from verify_square_l1n import verify_square_l1n_consistency
from verify_square_s1 import verify_square_s1_consistency


if __name__ == "__main__":
    start_time = time.time()


    result_l1m = verify_square_l1m_consistency()
    result_l1n = verify_square_l1n_consistency()
    result_s1 = verify_square_s1_consistency()


    all_passed = (result_l1m == unsat and result_l1n == unsat and result_s1 == unsat)

    end_time = time.time()

    print(f"\n=== Verifying Fr_square ===", flush=True)
    print(f"Fr_square: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
