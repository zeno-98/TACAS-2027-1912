import time

from setzero import comprehensive_setzero_verification
from verify_Fr_shr_branches_complete import verify_Fr_shr_branches_complete
from verify_do_shr_branches_final_working import verify_do_shr_branches_final_working
from verify_do_shr_final import verify_do_shr_final
from verify_rawShr import verify_rawShr


if __name__ == '__main__':
    start_time = time.time()


    result_setzero = comprehensive_setzero_verification()
    result_do_shr_branches = verify_do_shr_branches_final_working()
    result_do_shr_final = verify_do_shr_final()
    result_Fr_shr_branches = verify_Fr_shr_branches_complete()
    result_rawShr = verify_rawShr()


    all_passed = all([result_setzero, result_do_shr_branches, result_do_shr_final,
                      result_Fr_shr_branches, result_rawShr])

    end_time = time.time()

    print(f"\n=== Verifying Fr_shr ===", flush=True)
    print(f"Fr_shr: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
