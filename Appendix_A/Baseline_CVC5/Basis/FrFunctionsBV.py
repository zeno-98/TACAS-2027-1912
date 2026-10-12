from cvc5.pythonic import *
from Basis.FrElement import FrElement


def _bv_mul_mod(a, b):
    """Full-width multiplication followed by reduction in the BN254 field."""
    product = ZeroExt(256, a) * ZeroExt(256, b)
    reduced = URem(product, ZeroExt(256, FrElement.P_bv))
    return Extract(255, 0, reduced)


def _bv_montgomery_mul(a, b):
    return _bv_mul_mod(_bv_mul_mod(a, b), FrElement.R_INV_bv)


def fr_copy_constraint(r: FrElement, a: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()


    copy_short = (r_dict['shortVal'] == a_dict['shortVal'])
    copy_long = (r_dict['longVal'] == a_dict['longVal'])
    copy_type = (r_dict['type'] == a_dict['type'])

    return And(copy_short, copy_long, copy_type)


def fr_to_montgomery_constraint(r: FrElement, a: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()

    p = FrElement.P_bv
    R = FrElement.R_bv


    condition1 = Or(
        a_dict['type'] == FrElement.Fr_LONGMONTGOMERY,
        a_dict['type'] == FrElement.Fr_SHORTMONTGOMERY
    )
    action1 = And(
        r_dict['shortVal'] == a_dict['shortVal'],
        r_dict['longVal'] == a_dict['longVal'],
        r_dict['type'] == a_dict['type']
    )


    condition2 = (a_dict['type'] == FrElement.Fr_LONG)
    action2 = And(
        r_dict['shortVal'] == a_dict['shortVal'],
        r_dict['longVal'] == URem(a_dict['longVal'] * R, p),
        r_dict['type'] == FrElement.Fr_LONGMONTGOMERY
    )


    condition3 = (a_dict['shortVal'] < 0)


    neg_a = -SignExt(480, a_dict['shortVal'])


    tmp = URem(neg_a * ZeroExt(256, R), ZeroExt(256, p))


    result = Extract(255, 0, tmp)


    neg_longVal = If(result == 0, 0, p - result)

    action3 = And(
        r_dict['longVal'] == neg_longVal,
        r_dict['type'] == FrElement.Fr_SHORTMONTGOMERY
    )


    tmp_pos = URem(
        ZeroExt(480, a_dict['shortVal']) * ZeroExt(256, R),
        ZeroExt(256, p)
    )
    action4 = And(
        r_dict['longVal'] == Extract(255, 0, tmp_pos),
        r_dict['type'] == FrElement.Fr_SHORTMONTGOMERY
    )


    return If(condition1, action1,
              If(condition2, action2,
                 If(condition3, action3, action4)))


def fr_to_long_normal_constraint(r: FrElement, a: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()

    p = FrElement.P_bv
    R_inv = FrElement.R_INV_bv


    case_long_mont = And(
        r_dict['longVal'] == _bv_mul_mod(a_dict['longVal'], R_inv),
        r_dict['type'] == FrElement.Fr_LONG,
        r_dict['shortVal'] == 0
    )


    case_long = fr_copy_constraint(r, a)


    case_short = And(
        r_dict['longVal'] == SignExt(224, a_dict['shortVal']),
        r_dict['type'] == FrElement.Fr_LONG,
        r_dict['shortVal'] == 0
    )


    case_short_mont = And(
        r_dict['longVal'] == _bv_mul_mod(a_dict['longVal'], R_inv),
        r_dict['type'] == FrElement.Fr_LONG,
        r_dict['shortVal'] == 0
    )

    return And(
        Implies(a_dict['type'] == FrElement.Fr_LONGMONTGOMERY, case_long_mont),
        Implies(a_dict['type'] == FrElement.Fr_LONG, case_long),
        Implies(a_dict['type'] == FrElement.Fr_SHORT, case_short),
        Implies(a_dict['type'] == FrElement.Fr_SHORTMONTGOMERY, case_short_mont)
    )

def fr_mul_l1ml2m_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()
    b_dict = b.get_dict()

    p = FrElement.P_bv
    R = FrElement.R_bv


    product = _bv_montgomery_mul(a_dict["longVal"], b_dict["longVal"])

    return And(
        r_dict["longVal"] == product,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_mul_l1ml2n_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()

    p = FrElement.P_bv
    R = FrElement.R_bv


    b_mont = FrElement.fresh("temp_montgomery")
    b_mont_dict = b_mont.get_dict()
    b_mont_c = fr_to_montgomery_constraint(b_mont, b)

    product = _bv_montgomery_mul(a_dict["longVal"], b_mont_dict["longVal"])

    return And(
        b_mont_c,
        r_dict["longVal"] == product,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_mul_l1nl2m_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    b_dict = b.get_dict()

    p = FrElement.P_bv
    R = FrElement.R_bv


    a_mont = FrElement.fresh("temp_montgomery")
    a_mont_dict = a_mont.get_dict()
    a_mont_c = fr_to_montgomery_constraint(a_mont, a)

    product = _bv_montgomery_mul(a_mont_dict["longVal"], b_dict["longVal"])

    return And(
        a_mont_c,
        r_dict["longVal"] == product,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_mul_l1nl2n_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()
    b_dict = b.get_dict()

    p = FrElement.P_bv


    product = _bv_mul_mod(a_dict["longVal"], b_dict["longVal"])

    return And(
        r_dict["longVal"] == product,
        r_dict["type"] == FrElement.Fr_LONG,
        r_dict["shortVal"] == 0
    )


def fr_mul_l1ms2m_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()

    p = FrElement.P_bv
    R = FrElement.R_bv


    b_mont = FrElement.fresh("temp_montgomery")
    b_mont_dict = b_mont.get_dict()
    b_mont_c = fr_to_montgomery_constraint(b_mont, b)

    product = _bv_montgomery_mul(a_dict["longVal"], b_mont_dict["longVal"])

    return And(
        b_mont_c,
        r_dict["longVal"] == product,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_mul_l1ms2n_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:

    r_dict = r.get_dict()
    a_dict = a.get_dict()

    p = FrElement.P_bv
    R = FrElement.R_bv

    b_mont = FrElement.fresh("temp_montgomery")
    b_mont_dict = b_mont.get_dict()
    b_mont_c = fr_to_montgomery_constraint(b_mont, b)

    product = _bv_montgomery_mul(a_dict["longVal"], b_mont_dict["longVal"])

    return And(
        b_mont_c,
        r_dict["longVal"] == product,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_mul_l1ns2m_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()

    p = FrElement.P_bv
    R = FrElement.R_bv


    a_mont = FrElement.fresh("temp_montgomery")
    a_mont_dict = a_mont.get_dict()
    a_mont_c = fr_to_montgomery_constraint(a_mont, a)


    b_mont = FrElement.fresh("temp_montgomery")
    b_mont_dict = b_mont.get_dict()
    b_mont_c = fr_to_montgomery_constraint(b_mont, b)

    product = _bv_montgomery_mul(a_mont_dict["longVal"], b_mont_dict["longVal"])

    return And(
        a_mont_c,
        b_mont_c,
        r_dict["longVal"] == product,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_mul_l1ns2n_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()

    p = FrElement.P_bv


    b_ln = FrElement.fresh("temp_long_normal")
    b_ln_dict = b_ln.get_dict()
    b_ln_c = fr_to_long_normal_constraint(b_ln, b)

    product = _bv_mul_mod(a_dict["longVal"], b_ln_dict["longVal"])

    return And(
        b_ln_c,
        r_dict["longVal"] == product,
        r_dict["type"] == FrElement.Fr_LONG,
        r_dict["shortVal"] == 0
    )


def fr_mul_s1ml2m_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    b_dict = b.get_dict()

    p = FrElement.P_bv
    R = FrElement.R_bv


    a_mont = FrElement.fresh("temp_montgomery")
    a_mont_dict = a_mont.get_dict()
    a_mont_c = fr_to_montgomery_constraint(a_mont, a)

    product = _bv_montgomery_mul(a_mont_dict["longVal"], b_dict["longVal"])

    return And(
        a_mont_c,
        r_dict["longVal"] == product,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_mul_s1ml2n_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()

    p = FrElement.P_bv
    R = FrElement.R_bv


    a_mont = FrElement.fresh("temp_montgomery")
    a_mont_dict = a_mont.get_dict()
    a_mont_c = fr_to_montgomery_constraint(a_mont, a)


    b_mont = FrElement.fresh("temp_montgomery")
    b_mont_dict = b_mont.get_dict()
    b_mont_c = fr_to_montgomery_constraint(b_mont, b)

    product = _bv_montgomery_mul(a_mont_dict["longVal"], b_mont_dict["longVal"])

    return And(
        a_mont_c,
        b_mont_c,
        r_dict["longVal"] == product,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_mul_s1nl2m_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    b_dict = b.get_dict()

    p = FrElement.P_bv
    R = FrElement.R_bv


    a_mont = FrElement.fresh("temp_montgomery")
    a_mont_dict = a_mont.get_dict()
    a_mont_c = fr_to_montgomery_constraint(a_mont, a)

    product = _bv_montgomery_mul(a_mont_dict["longVal"], b_dict["longVal"])

    return And(
        a_mont_c,
        r_dict["longVal"] == product,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_mul_s1nl2n_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    b_dict = b.get_dict()

    p = FrElement.P_bv


    a_ln = FrElement.fresh("temp_long_normal")
    a_ln_dict = a_ln.get_dict()
    a_ln_c = fr_to_long_normal_constraint(a_ln, a)

    product = _bv_mul_mod(a_ln_dict["longVal"], b_dict["longVal"])

    return And(
        a_ln_c,
        r_dict["longVal"] == product,
        r_dict["type"] == FrElement.Fr_LONG,
        r_dict["shortVal"] == 0
    )


def fr_mul_s1s2_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()
    b_dict = b.get_dict()

    product_short = a_dict["shortVal"] * b_dict["shortVal"]
    overflow = product_short >= BitVecVal(2 ** 31, 32)

    return If(
        overflow,
        And(
            r_dict["longVal"] == SignExt(224, product_short),
            r_dict["type"] == FrElement.Fr_LONG,
            r_dict["shortVal"] == 0
        ),
        And(
            r_dict["longVal"] == 0,
            r_dict["type"] == FrElement.Fr_SHORT,
            r_dict["shortVal"] == product_short
        )
    )


def fr_mul_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    a_dict = a.get_dict()
    b_dict = b.get_dict()


    a_l = (a_dict["type"] & BitVecVal(FrElement.Fr_LONG, 32)) != 0
    a_s = Not(a_l)
    a_m = (a_dict["type"] & BitVecVal(FrElement.Fr_SHORTMONTGOMERY, 32)) != 0
    a_n = Not(a_m)

    b_l = (b_dict["type"] & BitVecVal(FrElement.Fr_LONG, 32)) != 0
    b_s = Not(b_l)
    b_m = (b_dict["type"] & BitVecVal(FrElement.Fr_SHORTMONTGOMERY, 32)) != 0
    b_n = Not(b_m)

    mul_l1ml2m = And(a_l, a_m, b_l, b_m)
    mul_l1ml2n = And(a_l, a_m, b_l, b_n)
    mul_l1nl2m = And(a_l, a_n, b_l, b_m)
    mul_l1nl2n = And(a_l, a_n, b_l, b_n)
    mul_l1ms2m = And(a_l, a_m, b_s, b_m)
    mul_l1ms2n = And(a_l, a_m, b_s, b_n)
    mul_l1ns2m = And(a_l, a_n, b_s, b_m)
    mul_l1ns2n = And(a_l, a_n, b_s, b_n)
    mul_s1ml2m = And(a_s, a_m, b_l, b_m)
    mul_s1ml2n = And(a_s, a_m, b_l, b_n)
    mul_s1nl2m = And(a_s, a_n, b_l, b_m)
    mul_s1nl2n = And(a_s, a_n, b_l, b_n)
    mul_s1s2 = And(a_s, b_s)

    return And(
        Implies(mul_l1ml2m, fr_mul_l1ml2m_constraint(r, a, b)),
        Implies(mul_l1ml2n, fr_mul_l1ml2n_constraint(r, a, b)),
        Implies(mul_l1nl2m, fr_mul_l1nl2m_constraint(r, a, b)),
        Implies(mul_l1nl2n, fr_mul_l1nl2n_constraint(r, a, b)),
        Implies(mul_l1ms2m, fr_mul_l1ms2m_constraint(r, a, b)),
        Implies(mul_l1ms2n, fr_mul_l1ms2n_constraint(r, a, b)),
        Implies(mul_l1ns2m, fr_mul_l1ns2m_constraint(r, a, b)),
        Implies(mul_l1ns2n, fr_mul_l1ns2n_constraint(r, a, b)),
        Implies(mul_s1ml2m, fr_mul_s1ml2m_constraint(r, a, b)),
        Implies(mul_s1ml2n, fr_mul_s1ml2n_constraint(r, a, b)),
        Implies(mul_s1nl2m, fr_mul_s1nl2m_constraint(r, a, b)),
        Implies(mul_s1nl2n, fr_mul_s1nl2n_constraint(r, a, b)),
        Implies(mul_s1s2, fr_mul_s1s2_constraint(r, a, b))
    )

def fr_add_l1ml2m_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()
    b_dict = b.get_dict()

    p = FrElement.P_bv


    sum_val = URem(a_dict["longVal"] + b_dict["longVal"], p)

    return And(
        r_dict["longVal"] == sum_val,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_add_l1ml2n_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()

    p = FrElement.P_bv


    b_m = FrElement.fresh("temp_montgomery")
    b_m_dict = b_m.get_dict()
    b_m_c = fr_to_montgomery_constraint(b_m, b)

    sum_val = URem(a_dict["longVal"] + b_m_dict["longVal"], p)

    return And(
        b_m_c,
        r_dict["longVal"] == sum_val,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_add_l1nl2m_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    b_dict = b.get_dict()

    p = FrElement.P_bv


    a_m = FrElement.fresh("temp_montgomery")
    a_m_dict = a_m.get_dict()
    a_m_c = fr_to_montgomery_constraint(a_m, a)

    sum_val = URem(a_m_dict["longVal"] + b_dict["longVal"], p)

    return And(
        a_m_c,
        r_dict["longVal"] == sum_val,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_add_l1nl2n_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()
    b_dict = b.get_dict()

    p = FrElement.P_bv


    sum_val = URem(a_dict["longVal"] + b_dict["longVal"], p)

    return And(
        r_dict["longVal"] == sum_val,
        r_dict["type"] == FrElement.Fr_LONG,
        r_dict["shortVal"] == 0
    )


def fr_add_l1ms2m_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()

    p = FrElement.P_bv


    b_m = FrElement.fresh("temp_montgomery")
    b_m_dict = b_m.get_dict()
    b_m_c = fr_to_montgomery_constraint(b_m, b)

    sum_val = URem(a_dict["longVal"] + b_m_dict["longVal"], p)

    return And(
        b_m_c,
        r_dict["longVal"] == sum_val,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_add_l1ms2n_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()

    p = FrElement.P_bv


    b_m = FrElement.fresh("temp_montgomery")
    b_m_dict = b_m.get_dict()
    b_m_c = fr_to_montgomery_constraint(b_m, b)

    sum_val = URem(a_dict["longVal"] + b_m_dict["longVal"], p)

    return And(
        b_m_c,
        r_dict["longVal"] == sum_val,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_add_l1ns2_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()

    p = FrElement.P_bv


    b_ln = FrElement.fresh("temp_long_normal")
    b_ln_dict = b_ln.get_dict()
    b_ln_c = fr_to_long_normal_constraint(b_ln, b)

    sum_val = URem(a_dict["longVal"] + b_ln_dict["longVal"], p)

    return And(
        b_ln_c,
        r_dict["longVal"] == sum_val,
        r_dict["type"] == FrElement.Fr_LONG,
        r_dict["shortVal"] == 0
    )


def fr_add_s1ml2m_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    b_dict = b.get_dict()

    p = FrElement.P_bv


    a_m = FrElement.fresh("temp_montgomery")
    a_m_dict = a_m.get_dict()
    a_m_c = fr_to_montgomery_constraint(a_m, a)

    sum_val = URem(a_m_dict["longVal"] + b_dict["longVal"], p)

    return And(
        a_m_c,
        r_dict["longVal"] == sum_val,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_add_s1nl2m_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    b_dict = b.get_dict()

    p = FrElement.P_bv


    a_m = FrElement.fresh("temp_montgomery")
    a_m_dict = a_m.get_dict()
    a_m_c = fr_to_montgomery_constraint(a_m, a)

    sum_val = URem(a_m_dict["longVal"] + b_dict["longVal"], p)

    return And(
        a_m_c,
        r_dict["longVal"] == sum_val,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_add_s1l2n_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    b_dict = b.get_dict()

    p = FrElement.P_bv


    a_ln = FrElement.fresh("temp_long_normal")
    a_ln_dict = a_ln.get_dict()
    a_ln_c = fr_to_long_normal_constraint(a_ln, a)

    sum_val = URem(a_ln_dict["longVal"] + b_dict["longVal"], p)

    return And(
        a_ln_c,
        r_dict["longVal"] == sum_val,
        r_dict["type"] == FrElement.Fr_LONG,
        r_dict["shortVal"] == 0
    )


def fr_add_s1s2_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()
    b_dict = b.get_dict()

    sum_short = a_dict["shortVal"] + b_dict["shortVal"]
    overflow = sum_short >= BitVecVal(2 ** 31, 32)

    return If(
        overflow,
        And(
            r_dict["longVal"] == SignExt(224, sum_short),
            r_dict["type"] == FrElement.Fr_LONG,
            r_dict["shortVal"] == 0
        ),
        And(
            r_dict["longVal"] == 0,
            r_dict["type"] == FrElement.Fr_SHORT,
            r_dict["shortVal"] == sum_short
        )
    )


def fr_add_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    a_dict = a.get_dict()
    b_dict = b.get_dict()


    a_l = (a_dict["type"] & BitVecVal(FrElement.Fr_LONG, 32)) != 0
    a_s = Not(a_l)
    a_m = (a_dict["type"] & BitVecVal(FrElement.Fr_SHORTMONTGOMERY, 32)) != 0
    a_n = Not(a_m)

    b_l = (b_dict["type"] & BitVecVal(FrElement.Fr_LONG, 32)) != 0
    b_s = Not(b_l)
    b_m = (b_dict["type"] & BitVecVal(FrElement.Fr_SHORTMONTGOMERY, 32)) != 0
    b_n = Not(b_m)

    add_l1ml2m = And(a_l, a_m, b_l, b_m)
    add_l1ml2n = And(a_l, a_m, b_l, b_n)
    add_l1nl2m = And(a_l, a_n, b_l, b_m)
    add_l1nl2n = And(a_l, a_n, b_l, b_n)
    add_l1ms2m = And(a_l, a_m, b_s, b_m)
    add_l1ms2n = And(a_l, a_m, b_s, b_n)
    add_l1ns2 = And(a_l, a_n, b_s)
    add_s1ml2m = And(a_s, a_m, b_l, b_m)
    add_s1nl2m = And(a_s, a_n, b_l, b_m)
    add_s1l2n = And(a_s, b_l, b_n)
    add_s1s2 = And(a_s, b_s)

    return And(
        Implies(add_l1ml2m, fr_add_l1ml2m_constraint(r, a, b)),
        Implies(add_l1ml2n, fr_add_l1ml2n_constraint(r, a, b)),
        Implies(add_l1nl2m, fr_add_l1nl2m_constraint(r, a, b)),
        Implies(add_l1nl2n, fr_add_l1nl2n_constraint(r, a, b)),
        Implies(add_l1ms2m, fr_add_l1ms2m_constraint(r, a, b)),
        Implies(add_l1ms2n, fr_add_l1ms2n_constraint(r, a, b)),
        Implies(add_l1ns2, fr_add_l1ns2_constraint(r, a, b)),
        Implies(add_s1ml2m, fr_add_s1ml2m_constraint(r, a, b)),
        Implies(add_s1nl2m, fr_add_s1nl2m_constraint(r, a, b)),
        Implies(add_s1l2n, fr_add_s1l2n_constraint(r, a, b)),
        Implies(add_s1s2, fr_add_s1s2_constraint(r, a, b))
    )


def fr_sub_l1ml2m_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()
    b_dict = b.get_dict()

    p = FrElement.P_bv


    diff_val = URem(a_dict["longVal"] - b_dict["longVal"], p)

    return And(
        r_dict["longVal"] == diff_val,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_sub_l1ml2n_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()

    p = FrElement.P_bv


    b_m = FrElement.fresh("temp_montgomery")
    b_m_dict = b_m.get_dict()
    b_m_c = fr_to_montgomery_constraint(b_m, b)

    diff_val = URem(a_dict["longVal"] - b_m_dict["longVal"], p)

    return And(
        b_m_c,
        r_dict["longVal"] == diff_val,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_sub_l1nl2m_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    b_dict = b.get_dict()

    p = FrElement.P_bv


    a_m = FrElement.fresh("temp_montgomery")
    a_m_dict = a_m.get_dict()
    a_m_c = fr_to_montgomery_constraint(a_m, a)

    diff_val = URem(a_m_dict["longVal"] - b_dict["longVal"], p)

    return And(
        a_m_c,
        r_dict["longVal"] == diff_val,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_sub_l1nl2n_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()
    b_dict = b.get_dict()

    p = FrElement.P_bv


    diff_val = URem(a_dict["longVal"] - b_dict["longVal"], p)

    return And(
        r_dict["longVal"] == diff_val,
        r_dict["type"] == FrElement.Fr_LONG,
        r_dict["shortVal"] == 0
    )


def fr_sub_l1ms2m_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()

    p = FrElement.P_bv


    b_m = FrElement.fresh("temp_montgomery")
    b_m_dict = b_m.get_dict()
    b_m_c = fr_to_montgomery_constraint(b_m, b)

    diff_val = URem(a_dict["longVal"] - b_m_dict["longVal"], p)

    return And(
        b_m_c,
        r_dict["longVal"] == diff_val,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_sub_l1ms2n_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()

    p = FrElement.P_bv


    b_m = FrElement.fresh("temp_montgomery")
    b_m_dict = b_m.get_dict()
    b_m_c = fr_to_montgomery_constraint(b_m, b)

    diff_val = URem(a_dict["longVal"] - b_m_dict["longVal"], p)

    return And(
        b_m_c,
        r_dict["longVal"] == diff_val,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_sub_l1ns2_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()

    p = FrElement.P_bv


    b_ln = FrElement.fresh("temp_long_normal")
    b_ln_dict = b_ln.get_dict()
    b_ln_c = fr_to_long_normal_constraint(b_ln, b)

    diff_val = URem(a_dict["longVal"] - b_ln_dict["longVal"], p)

    return And(
        b_ln_c,
        r_dict["longVal"] == diff_val,
        r_dict["type"] == FrElement.Fr_LONG,
        r_dict["shortVal"] == 0
    )


def fr_sub_s1ml2m_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    b_dict = b.get_dict()

    p = FrElement.P_bv


    a_m = FrElement.fresh("temp_montgomery")
    a_m_dict = a_m.get_dict()
    a_m_c = fr_to_montgomery_constraint(a_m, a)

    diff_val = URem(a_m_dict["longVal"] - b_dict["longVal"], p)

    return And(
        a_m_c,
        r_dict["longVal"] == diff_val,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_sub_s1nl2m_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    b_dict = b.get_dict()

    p = FrElement.P_bv


    a_m = FrElement.fresh("temp_montgomery")
    a_m_dict = a_m.get_dict()
    a_m_c = fr_to_montgomery_constraint(a_m, a)

    diff_val = URem(a_m_dict["longVal"] - b_dict["longVal"], p)

    return And(
        a_m_c,
        r_dict["longVal"] == diff_val,
        r_dict["type"] == FrElement.Fr_LONGMONTGOMERY,
        r_dict["shortVal"] == 0
    )


def fr_sub_s1l2n_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    b_dict = b.get_dict()

    p = FrElement.P_bv


    a_ln = FrElement.fresh("temp_long_normal")
    a_ln_dict = a_ln.get_dict()
    a_ln_c = fr_to_long_normal_constraint(a_ln, a)

    diff_val = URem(a_ln_dict["longVal"] - b_dict["longVal"], p)

    return And(
        a_ln_c,
        r_dict["longVal"] == diff_val,
        r_dict["type"] == FrElement.Fr_LONG,
        r_dict["shortVal"] == 0
    )


def fr_sub_s1s2_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    r_dict = r.get_dict()
    a_dict = a.get_dict()
    b_dict = b.get_dict()

    diff_short = a_dict["shortVal"] - b_dict["shortVal"]

    overflow = Or(
        diff_short < BitVecVal(-(2 ** 31), 32),
        diff_short >= BitVecVal(2 ** 31, 32)
    )

    return If(
        overflow,
        And(
            r_dict["longVal"] == SignExt(224, diff_short),
            r_dict["type"] == FrElement.Fr_LONG,
            r_dict["shortVal"] == 0
        ),
        And(
            r_dict["longVal"] == 0,
            r_dict["type"] == FrElement.Fr_SHORT,
            r_dict["shortVal"] == diff_short
        )
    )


def fr_sub_constraint(r: FrElement, a: FrElement, b: FrElement) -> ExprRef:
    a_dict = a.get_dict()
    b_dict = b.get_dict()

    a_l = (a_dict["type"] & BitVecVal(FrElement.Fr_LONG, 32)) != 0
    a_s = Not(a_l)
    a_m = (a_dict["type"] & BitVecVal(FrElement.Fr_SHORTMONTGOMERY, 32)) != 0
    a_n = Not(a_m)

    b_l = (b_dict["type"] & BitVecVal(FrElement.Fr_LONG, 32)) != 0
    b_s = Not(b_l)
    b_m = (b_dict["type"] & BitVecVal(FrElement.Fr_SHORTMONTGOMERY, 32)) != 0
    b_n = Not(b_m)

    sub_l1ml2m = And(a_l, a_m, b_l, b_m)
    sub_l1ml2n = And(a_l, a_m, b_l, b_n)
    sub_l1nl2m = And(a_l, a_n, b_l, b_m)
    sub_l1nl2n = And(a_l, a_n, b_l, b_n)
    sub_l1ms2m = And(a_l, a_m, b_s, b_m)
    sub_l1ms2n = And(a_l, a_m, b_s, b_n)
    sub_l1ns2 = And(a_l, a_n, b_s)
    sub_s1ml2m = And(a_s, a_m, b_l, b_m)
    sub_s1nl2m = And(a_s, a_n, b_l, b_m)
    sub_s1l2n = And(a_s, b_l, b_n)
    sub_s1s2 = And(a_s, b_s)

    return And(
        Implies(sub_l1ml2m, fr_sub_l1ml2m_constraint(r, a, b)),
        Implies(sub_l1ml2n, fr_sub_l1ml2n_constraint(r, a, b)),
        Implies(sub_l1nl2m, fr_sub_l1nl2m_constraint(r, a, b)),
        Implies(sub_l1nl2n, fr_sub_l1nl2n_constraint(r, a, b)),
        Implies(sub_l1ms2m, fr_sub_l1ms2m_constraint(r, a, b)),
        Implies(sub_l1ms2n, fr_sub_l1ms2n_constraint(r, a, b)),
        Implies(sub_l1ns2, fr_sub_l1ns2_constraint(r, a, b)),
        Implies(sub_s1ml2m, fr_sub_s1ml2m_constraint(r, a, b)),
        Implies(sub_s1nl2m, fr_sub_s1nl2m_constraint(r, a, b)),
        Implies(sub_s1l2n, fr_sub_s1l2n_constraint(r, a, b)),
        Implies(sub_s1s2, fr_sub_s1s2_constraint(r, a, b))
    )
