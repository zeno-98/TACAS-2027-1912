import time

from setzero import comprehensive_setzero_verification
from verify_Fr_shl_branches_complete import verify_Fr_shl_branches_complete
from verify_do_shl_branches import verify_do_shl_branches
from verify_rawShl import verify_rawShl


if __name__ == '__main__':
    start_time = time.time()


    result_setzero = comprehensive_setzero_verification()
    result_do_shl_branches = verify_do_shl_branches()
    result_Fr_shl_branches = verify_Fr_shl_branches_complete()
    result_rawShl = verify_rawShl()


    all_passed = all([result_setzero, result_do_shl_branches,
                      result_Fr_shl_branches, result_rawShl])

    end_time = time.time()

    print(f"\n=== Verifying Fr_shl ===", flush=True)
    print(f"Fr_shl: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')


