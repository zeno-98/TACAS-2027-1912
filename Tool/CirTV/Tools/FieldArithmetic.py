"""Concrete field bit operations shared by model construction and refinement."""


def shift_left(x, k, p):
    x, k = x % p, k % p
    width = (p - 1).bit_length()
    distance = min(k, p - k)

    if distance >= width:
        return 0
    if k <= p // 2:
        return ((x << distance) & ((1 << width) - 1)) % p
    return x >> distance


def shift_right(x, k, p):
    return shift_left(x, -k, p)


def concrete_bit_operation(op, left, right, prime):
    left, right = left % prime, right % prime
    if op == "ShiftL":
        return shift_left(left, right, prime)
    if op == "ShiftR":
        return shift_right(left, right, prime)
    if op == "BitAnd":
        return (left & right) % prime
    if op == "BitOr":
        return (left | right) % prime
    if op == "BitXor":
        return (left ^ right) % prime
    raise ValueError(f"Unsupported concrete bit operation: {op}")
