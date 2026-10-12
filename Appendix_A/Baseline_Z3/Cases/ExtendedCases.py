"""Additional direct cross-domain computation-equivalence baselines.

The add/sub/mul calls expand the generated FrElement implementation.  Operations
whose implementation lives outside the original baseline (division, negation,
shift, and bit-and) use their verified finite-field summaries while retaining
the Int/bit-vector representation bridge at their results.
"""

import time

from Basis.FrElement import CircuitConstants
from Basis.FrFunctionsBV import *
from Cases.Case import Case


P = 0x30644E72E131A029B85045B68181585D2833E84879B9709143E1F593F0000001
R = 0x0E0A77C19A07DF2F666EA36F7879462E36FC76959F60CD29AC96341C4FFFFFFB


def _constant(value):
    value %= P
    if value == 0:
        return CircuitConstants(0, 0, FrElement.Fr_SHORT)
    return CircuitConstants(value, (value * R) % P, FrElement.Fr_SHORTMONTGOMERY)


def _field_range(value):
    return And(value >= 0, value < P)


def _report(solver):
    start = time.time()
    result = solver.check()
    elapsed = time.time() - start
    print(f"Computation Equivalence Checking Time: {elapsed:.4f} s")
    if result == unsat:
        print("PASS (UNSAT)")
    elif result == sat:
        print("FAIL (SAT): found counterexample model:")
        print(solver.model())
    else:
        print(f"UNKNOWN: {result}")
    return result, elapsed


class _ComputationOnlyCase(Case):
    def constraint_Check(self):
        print("SKIPPED: Section 5.3 evaluates computation equivalence only")


def _iszero_target(solver, prefix, input_value):
    """Model the generated IsZero witness computation.

    Fr_div and Fr_neg are represented by their already verified field-level
    summaries.  The remaining Fr_mul/Fr_add/Fr_copy calls are expanded in BV.
    """
    inv = Int(f"{prefix}_inv")
    neg = Int(f"{prefix}_neg")
    solver.add(_field_range(inv), _field_range(neg))
    solver.add(If(input_value == 0, inv == 0, (input_value * inv) % P == 1))
    solver.add(neg == (-input_value) % P)

    f_inv = FrElement(f"{prefix}_F_inv")
    f_neg = FrElement(f"{prefix}_F_neg")
    solver.add(f_inv.equals_int_constraint(inv))
    solver.add(f_neg.equals_int_constraint(neg))

    product = FrElement(f"{prefix}_product")
    summed = FrElement(f"{prefix}_summed")
    output = FrElement(f"{prefix}_output")
    solver.add(fr_mul_constraint(product, f_neg, f_inv))
    solver.add(fr_add_constraint(summed, product, _constant(1)))
    solver.add(fr_copy_constraint(output, summed))
    return output


class IsZero(_ComputationOnlyCase):
    def computation_Check(self):
        solver = Solver()
        value = Int("in")
        source_out = Int("out")
        field_input = FrElement("F_in")
        solver.add(_field_range(value), _field_range(source_out))
        solver.add(field_input.equals_int_constraint(value))
        solver.add(source_out == If(value == 0, 1, 0))
        target_out = _iszero_target(solver, "isz", value)
        solver.add(Not(target_out.equals_int_constraint(source_out)))
        return _report(solver)


class IsEqual(_ComputationOnlyCase):
    def computation_Check(self):
        solver = Solver()
        left, right, source_out = Ints("left right out")
        f_left, f_right = FrElement("F_left"), FrElement("F_right")
        solver.add(_field_range(left), _field_range(right), _field_range(source_out))
        solver.add(f_left.equals_int_constraint(left), f_right.equals_int_constraint(right))
        solver.add(source_out == If(left == right, 1, 0))


        difference = Int("difference")
        f_difference = FrElement("F_difference")
        solver.add(_field_range(difference), difference == (right - left) % P)
        solver.add(fr_sub_constraint(f_difference, f_right, f_left))
        solver.add(f_difference.equals_int_constraint(difference))
        target_out = _iszero_target(solver, "iseq_isz", difference)
        solver.add(Not(target_out.equals_int_constraint(source_out)))
        return _report(solver)


class _Comparator4(_ComputationOnlyCase):
    swap_inputs = False

    def computation_Check(self):
        solver = Solver()
        left, right, source_out = Ints("left right out")
        f_left, f_right = FrElement("F_left"), FrElement("F_right")
        solver.add(left >= 0, left < 16, right >= 0, right < 16)
        solver.add(_field_range(source_out))
        solver.add(f_left.equals_int_constraint(left), f_right.equals_int_constraint(right))

        first, second = (right, left) if self.swap_inputs else (left, right)
        f_first, f_second = (f_right, f_left) if self.swap_inputs else (f_left, f_right)
        solver.add(source_out == If(first < second, 1, 0))


        added = FrElement("F_cmp_added")
        encoded_f = FrElement("F_cmp_encoded")
        encoded = Int("cmp_encoded")
        solver.add(encoded == first + 16 - second, encoded >= 0, encoded < 32)
        solver.add(fr_add_constraint(added, f_first, _constant(16)))
        solver.add(fr_sub_constraint(encoded_f, added, f_second))
        solver.add(encoded_f.equals_int_constraint(encoded))

        bits = []
        for index in range(5):
            bit = Int(f"cmp_bit_{index}")
            f_bit = FrElement(f"F_cmp_bit_{index}")
            solver.add(bit == (encoded / (1 << index)) % 2)
            solver.add(f_bit.equals_int_constraint(bit))
            bits.append((bit, f_bit))
        solver.add(encoded == Sum([bit * (1 << i) for i, (bit, _) in enumerate(bits)]))

        target_expr = FrElement("F_cmp_target_expr")
        target_out = FrElement("F_cmp_target_out")
        solver.add(fr_sub_constraint(target_expr, _constant(1), bits[4][1]))
        solver.add(fr_copy_constraint(target_out, target_expr))
        solver.add(Not(target_out.equals_int_constraint(source_out)))
        return _report(solver)


class LessThan4(_Comparator4):
    pass


class GreaterThan4(_Comparator4):

    swap_inputs = True


class Bits2Num4(_ComputationOnlyCase):
    def computation_Check(self):
        solver = Solver()
        values = [Int(f"in_{i}") for i in range(4)]
        field_values = [FrElement(f"F_in_{i}") for i in range(4)]
        source_out = Int("out")
        for value, field_value in zip(values, field_values):
            solver.add(_field_range(value), field_value.equals_int_constraint(value))
        solver.add(_field_range(source_out))
        solver.add(source_out == Sum([value * (1 << i) for i, value in enumerate(values)]) % P)

        accumulator = _constant(0)
        weight = _constant(1)
        for index, field_value in enumerate(field_values):
            product = FrElement(f"F_b2n_product_{index}")
            next_accumulator = FrElement(f"F_b2n_acc_{index}")
            next_weight = FrElement(f"F_b2n_weight_{index}")
            solver.add(fr_mul_constraint(product, field_value, weight))
            solver.add(fr_add_constraint(next_accumulator, accumulator, product))
            solver.add(fr_add_constraint(next_weight, weight, weight))
            accumulator, weight = next_accumulator, next_weight

        target_out = FrElement("F_b2n_out")
        solver.add(fr_copy_constraint(target_out, accumulator))
        solver.add(Not(target_out.equals_int_constraint(source_out)))
        return _report(solver)


class Mux1(_ComputationOnlyCase):
    def computation_Check(self):
        solver = Solver()
        c0, c1, selector, source_out = Ints("c0 c1 selector out")
        f_c0, f_c1, f_selector = (
            FrElement("F_c0"), FrElement("F_c1"), FrElement("F_selector")
        )
        for value, field_value in ((c0, f_c0), (c1, f_c1), (selector, f_selector)):
            solver.add(_field_range(value), field_value.equals_int_constraint(value))
        solver.add(_field_range(source_out))
        solver.add(source_out == ((c1 - c0) * selector + c0) % P)

        difference = FrElement("F_mux_difference")
        selected_delta = FrElement("F_mux_selected_delta")
        target_expr = FrElement("F_mux_target_expr")
        target_out = FrElement("F_mux_out")
        solver.add(fr_sub_constraint(difference, f_c1, f_c0))
        solver.add(fr_mul_constraint(selected_delta, difference, f_selector))
        solver.add(fr_add_constraint(target_expr, selected_delta, f_c0))
        solver.add(fr_copy_constraint(target_out, target_expr))
        solver.add(Not(target_out.equals_int_constraint(source_out)))
        return _report(solver)


class Switcher(_ComputationOnlyCase):
    def computation_Check(self):
        solver = Solver()
        selector, left, right, source_left, source_right = Ints(
            "selector left right out_left out_right"
        )
        f_selector, f_left, f_right = (
            FrElement("F_selector"), FrElement("F_left"), FrElement("F_right")
        )
        for value, field_value in (
            (selector, f_selector), (left, f_left), (right, f_right)
        ):
            solver.add(_field_range(value), field_value.equals_int_constraint(value))
        solver.add(_field_range(source_left), _field_range(source_right))

        aux = Int("switcher_aux")
        neg_aux = Int("switcher_neg_aux")
        solver.add(_field_range(aux), _field_range(neg_aux))
        solver.add(aux == ((right - left) * selector) % P)
        solver.add(neg_aux == (-aux) % P)
        solver.add(source_left == (aux + left) % P)
        solver.add(source_right == (neg_aux + right) % P)

        difference = FrElement("F_switcher_difference")
        f_aux = FrElement("F_switcher_aux")
        f_neg_aux = FrElement("F_switcher_neg_aux")
        left_expr = FrElement("F_switcher_left_expr")
        right_expr = FrElement("F_switcher_right_expr")
        target_left = FrElement("F_switcher_out_left")
        target_right = FrElement("F_switcher_out_right")
        solver.add(fr_sub_constraint(difference, f_right, f_left))
        solver.add(fr_mul_constraint(f_aux, difference, f_selector))
        solver.add(f_aux.equals_int_constraint(aux))

        solver.add(f_neg_aux.equals_int_constraint(neg_aux))
        solver.add(fr_add_constraint(left_expr, f_aux, f_left))
        solver.add(fr_add_constraint(right_expr, f_neg_aux, f_right))
        solver.add(fr_copy_constraint(target_left, left_expr))
        solver.add(fr_copy_constraint(target_right, right_expr))
        solver.add(
            Or(
                Not(target_left.equals_int_constraint(source_left)),
                Not(target_right.equals_int_constraint(source_right)),
            )
        )
        return _report(solver)


class MultiAND4(_ComputationOnlyCase):
    def computation_Check(self):
        solver = Solver()
        values = [Int(f"in_{index}") for index in range(4)]
        field_values = [FrElement(f"F_in_{index}") for index in range(4)]
        source_out = Int("out")
        for value, field_value in zip(values, field_values):
            solver.add(_field_range(value), field_value.equals_int_constraint(value))
        solver.add(_field_range(source_out))
        solver.add(source_out == (values[0] * values[1] * values[2] * values[3]) % P)


        left_product = FrElement("F_multiand_left")
        right_product = FrElement("F_multiand_right")
        target_expr = FrElement("F_multiand_target_expr")
        target_out = FrElement("F_multiand_out")
        solver.add(fr_mul_constraint(left_product, field_values[0], field_values[1]))
        solver.add(fr_mul_constraint(right_product, field_values[2], field_values[3]))
        solver.add(fr_mul_constraint(target_expr, left_product, right_product))
        solver.add(fr_copy_constraint(target_out, target_expr))
        solver.add(Not(target_out.equals_int_constraint(source_out)))
        return _report(solver)
