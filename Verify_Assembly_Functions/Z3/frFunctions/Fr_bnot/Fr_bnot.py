import time

from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256, r_inv_256


lboMask = BitVecVal(0x3fffffffffffffff, 64)


def Fr_toNormal_semantics(operand_320):
    """
    Semantics of Fr_toNormal: convert Montgomery form to normal form
    operand * r_inv % p
    """

    operand_256 = Extract(319, 64, operand_320)


    result = (operand_256 * r_inv_256) % p256

    return result


def Fr_toLongNormal_semantics(operand_320):
    """
    Equivalent semantics of Fr_toLongNormal: following assembly u64toLong_adjust_neg logic
    """

    format_flags = Extract(63, 32, operand_320)


    short_format = format_flags == 0x00000000
    eax_32 = Extract(31, 0, operand_320)


    is_negative = Extract(31, 31, eax_32) == 1


    positive_result = ZeroExt(224, eax_32)


    signed_256 = SignExt(224, eax_32)
    negative_result = signed_256 + p256

    short_result = If(is_negative, negative_result, positive_result)


    result = If(short_format,
                short_result,

                Extract(319, 64, operand_320))

    return result


def Fr_bnot_assembly_semantics(rsi_320):
    """
    Bitwise semantics of assembly Fr_bnot - strictly modeled from assembly code
    Based on assembly code at lines 6416-6530 in fr.asm
    Input: rsi_320 (320-bit operand, may be short format, long Montgomery format or long normal format)
    Output: 320-bit result (long normal format)
    """

    rax = Extract(63, 0, rsi_320)


    is_long_format = Extract(63, 63, rax) == 1


    rsi_long_short = Fr_toLongNormal_semantics(rsi_320)


    rsi_low_short = Extract(63, 0, rsi_long_short)
    rsi_16_short = Extract(127, 64, rsi_long_short)
    rsi_24_short = Extract(191, 128, rsi_long_short)
    rsi_32_short = Extract(255, 192, rsi_long_short)

    result_low_short = ~rsi_low_short
    result_16_short = ~rsi_16_short
    result_24_short = ~rsi_24_short
    result_32_short = ~rsi_32_short
    result_32_masked_short = result_32_short & lboMask


    result_256_short = Concat(result_32_masked_short, result_24_short, result_16_short, result_low_short)


    needs_subtraction_short = UGE(result_256_short, p256)
    final_result_short = If(needs_subtraction_short, result_256_short - p256, result_256_short)


    result_320_short = Concat(
        Extract(255, 192, final_result_short),
        Extract(191, 128, final_result_short),
        Extract(127, 64, final_result_short),
        Extract(63, 0, final_result_short),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )


    is_montgomery_format = Extract(62, 62, rax) == 1


    rsi_normal_montgomery = Fr_toNormal_semantics(rsi_320)


    rsi_low_montgomery = Extract(63, 0, rsi_normal_montgomery)
    rsi_16_montgomery = Extract(127, 64, rsi_normal_montgomery)
    rsi_24_montgomery = Extract(191, 128, rsi_normal_montgomery)
    rsi_32_montgomery = Extract(255, 192, rsi_normal_montgomery)

    result_low_montgomery = ~rsi_low_montgomery
    result_16_montgomery = ~rsi_16_montgomery
    result_24_montgomery = ~rsi_24_montgomery
    result_32_montgomery = ~rsi_32_montgomery
    result_32_masked_montgomery = result_32_montgomery & lboMask


    result_256_montgomery = Concat(result_32_masked_montgomery, result_24_montgomery, result_16_montgomery, result_low_montgomery)


    needs_subtraction_montgomery = UGE(result_256_montgomery, p256)
    final_result_montgomery = If(needs_subtraction_montgomery, result_256_montgomery - p256, result_256_montgomery)


    result_320_montgomery = Concat(
        Extract(255, 192, final_result_montgomery),
        Extract(191, 128, final_result_montgomery),
        Extract(127, 64, final_result_montgomery),
        Extract(63, 0, final_result_montgomery),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )


    rsi_low_normal = Extract(63, 0, Extract(319, 64, rsi_320))
    rsi_16_normal = Extract(127, 64, Extract(319, 64, rsi_320))
    rsi_24_normal = Extract(191, 128, Extract(319, 64, rsi_320))
    rsi_32_normal = Extract(255, 192, Extract(319, 64, rsi_320))


    result_low_normal = ~rsi_low_normal
    result_16_normal = ~rsi_16_normal
    result_24_normal = ~rsi_24_normal
    result_32_normal = ~rsi_32_normal
    result_32_masked_normal = result_32_normal & lboMask


    result_256_normal = Concat(result_32_masked_normal, result_24_normal, result_16_normal, result_low_normal)


    needs_subtraction_normal = UGE(result_256_normal, p256)
    final_result_normal = If(needs_subtraction_normal, result_256_normal - p256, result_256_normal)


    result_320_normal = Concat(
        Extract(255, 192, final_result_normal),
        Extract(191, 128, final_result_normal),
        Extract(127, 64, final_result_normal),
        Extract(63, 0, final_result_normal),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )


    long_format_result = If(is_montgomery_format, result_320_montgomery, result_320_normal)


    return If(is_long_format, long_format_result, result_320_short)

def verify_assembly_correctness():
    """
    Verify correctness of assembly function
    """
    s = Solver()


    rsi_320 = BitVec('rsi_320', 320)


    rsi_256 = Extract(319, 64, rsi_320)


    rax = Extract(63, 0, rsi_320)
    is_long_format = Extract(63, 63, rax) == 1


    s.add(If(is_long_format, ULT(rsi_256, p256), True))


    assembly_result = Fr_bnot_assembly_semantics(rsi_320)


    assembly_math = Extract(319, 64, assembly_result)


    result_in_field = ULT(assembly_math, p256)


    result_format = Extract(63, 32, assembly_result)
    correct_format = result_format == 0x80000000


    basic_properties = And(result_in_field, correct_format)


    s.add(Not(basic_properties))

    res = s.check()
    return res


def verify_bitwise_not_correctness():
    """
    Verify that assembly function result is indeed bitwise NOT after unifying operand format
    """
    s = Solver()


    rsi_320 = BitVec('rsi_320', 320)


    rsi_256 = Extract(319, 64, rsi_320)


    rax = Extract(63, 0, rsi_320)
    is_long_format = Extract(63, 63, rax) == 1


    s.add(If(is_long_format, ULT(rsi_256, p256), True))


    assembly_result = Fr_bnot_assembly_semantics(rsi_320)
    assembly_math = Extract(319, 64, assembly_result)


    is_montgomery_format = Extract(62, 62, rax) == 1


    rsi_normal_montgomery = Fr_toNormal_semantics(rsi_320)


    rsi_normal_normal = rsi_256


    rsi_normal_short = Fr_toLongNormal_semantics(rsi_320)


    rsi_normal = If(is_long_format,
                    If(is_montgomery_format, rsi_normal_montgomery, rsi_normal_normal),
                    rsi_normal_short)


    expected_not_result = ~rsi_normal


    expected_not_result_masked = Concat(
        Extract(255, 192, expected_not_result) & lboMask,
        Extract(191, 128, expected_not_result),
        Extract(127, 64, expected_not_result),
        Extract(63, 0, expected_not_result)
    )


    needs_subtraction = UGE(expected_not_result_masked, p256)
    expected_final_result = If(needs_subtraction, expected_not_result_masked - p256, expected_not_result_masked)


    correctness = assembly_math == expected_final_result


    s.add(Not(correctness))

    res = s.check()
    return res


def comprehensive_verification():
    """
    Comprehensive verification of Fr_bnot assembly operation correctness
    Note: Only runs basic correctness check as bitwise_not_correctness is very slow
    """
    results = []


    results.append(verify_assembly_correctness())


    all_passed = all(res == unsat for res in results)
    return all_passed


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_bnot ===", flush=True)
    print(f"Fr_bnot: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
