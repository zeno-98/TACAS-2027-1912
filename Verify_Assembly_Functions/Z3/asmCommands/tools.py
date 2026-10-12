from z3 import *


REGISTER_SIZE = 64


def byte2bit(byte_num):
    return byte_num * 8


def extract_8_bytes(vec, start_add):
    return Extract(start_add * 8 + 63, start_add * 8, vec)


def extract_n_bytes(vec, start_add, num):
    assert num > 0
    return Extract(start_add * 8 + num * 8 - 1, start_add * 8, vec)


def extract_highest_bit(vec):
    return Extract(vec.size() - 1, vec.size() - 1, vec)


def extract_nst_bit(vec, n):
    assert 0 <= n < vec.size()
    return Extract(n, n, vec)


def extract_8_bits(vec, start_add):
    return Extract(start_add + 7, start_add, vec)


def extract_n_bits(vec, start_add, num):
    return Extract(start_add + num - 1, start_add, vec)


def print_model(model):
    for d in model.decls():
        print(d.name(), '=', hex(model[d].as_long()))
