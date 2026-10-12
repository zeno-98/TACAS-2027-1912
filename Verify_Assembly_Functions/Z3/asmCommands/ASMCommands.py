from z3 import *


BV8  = BitVecSort(8)
BV64 = BitVecSort(64)

p_dec = int("21888242871839275222246405745257275088548364400416034343698204186575808495617")
p256  = BitVecVal(p_dec, 256)
p512 = ZeroExt(256, p256)

np_hex = int("0xc2e1f593efffffff", 16)
np64  = BitVecVal(np_hex, 64)

r_dec = int("6350874878119819312338956282401532410528162663560392320966563075034087161851")
r256  = BitVecVal(r_dec, 256)
r512 = ZeroExt(256, r256)

r_inv_dec = int("9915499612839321149637521777990102151350674507940716049588462388200839649614")
r_inv_256 = BitVecVal(r_inv_dec, 256)
r_inv_512 = ZeroExt(256, r_inv_256)

bit_zero = BitVecVal(0, 1)
bit_one  = BitVecVal(1, 1)

def uext(x, k):
    return ZeroExt(k, x)

def sext(x, k):
    return SignExt(k, x)

def msb(x):
    return Extract(x.size()-1, x.size()-1, x)


def mem_init(name='mem'):
    return Array(name, BV64, BV8)

def load64(mem, addr):
    bs = [Select(mem, addr + BitVecVal(i, 64)) for i in range(8)]
    out = uext(bs[7], 56)
    for i in range(6, -1, -1):
        out = Concat(out, bs[i])
    return out

def store64(mem, addr, x):
    bs = [Extract(8*(i+1)-1, 8*i, x) for i in range(8)]
    for i in range(8):
        mem = Store(mem, addr + BitVecVal(i, 64), bs[i])
    return mem

def rep_movsq(mem, rsi, rdi, rcx):
    pass
    i = BitVec('i_rep', 64)
    src = rsi + (i << 3)
    dst = rdi + (i << 3)


    return mem


class Flags:
    def __init__(self, CF=False, OF=False, ZF=False, SF=False):
        self.CF = BoolVal(CF) if isinstance(CF, bool) else CF
        self.OF = BoolVal(OF) if isinstance(OF, bool) else OF
        self.ZF = BoolVal(ZF) if isinstance(ZF, bool) else ZF
        self.SF = BoolVal(SF) if isinstance(SF, bool) else SF


def ADD64(x, y):
    pass
    res = x + y
    CF  = ULT(res, x)
    sx  = msb(x); sy = msb(y); sr = msb(res)
    OF  = And(sx == sy, sr != sx)
    ZF  = (res == BitVecVal(0, 64))
    SF  = (sr == BitVecVal(1,1))
    return res, CF, OF, ZF, SF

def ADD32(x, y):
    res = x + y
    CF  = ULT(res, x)
    sx  = msb(x); sy = msb(y); sr = msb(res)
    OF  = And(sx == sy, sr != sx)
    ZF  = (res == BitVecVal(0, 32))
    SF  = (sr == BitVecVal(1,1))
    return res, CF, OF, ZF, SF

def ADC64(x, y, CF_in):
    pass
    cin = If(CF_in, BitVecVal(1,64), BitVecVal(0,64))
    s1, c1, o1, _, _ = ADD64(x, y)
    s2, c2, o2, z2, sgn = ADD64(s1, cin)

    res = s2
    CF  = Or(c1, c2)
    sx, sy, sc = msb(x), msb(y), msb(cin)
    sr = msb(res)
    OF  = And(sx == sy, sr != sx) if is_true(simplify(cin == BitVecVal(0,64))) else And(sx == sy, sr != sx)
    ZF  = (res == BitVecVal(0,64))
    SF  = (sr == BitVecVal(1,1))
    return res, CF, OF, ZF, SF

def SUB64(x, y):
    pass
    res = x - y
    CF  = UGT(y, x)
    sx, sy, sr = msb(x), msb(y), msb(res)
    OF  = And(sx != sy, sr != sx)
    ZF  = (res == BitVecVal(0,64))
    SF  = (sr == BitVecVal(1,1))
    return res, CF, OF, ZF, SF

def SBB64(x, y, CF_in):
    pass
    cin = If(CF_in, BitVecVal(1,64), BitVecVal(0,64))
    d1, b1, o1, _, _ = SUB64(x, y)
    d2, b2, o2, z2, sgn = SUB64(d1, cin)
    res = d2
    CF  = Or(b1, b2)
    sx, sy = msb(x), msb(y)
    sr = msb(res)
    OF  = And(sx != sy, sr != sx)
    ZF  = (res == BitVecVal(0,64))
    SF  = (sr == BitVecVal(1,1))
    return res, CF, OF, ZF, SF

def NEG64(x):
    pass
    res = -x
    CF  = (x != BitVecVal(0,64))
    OF  = (x == BitVecVal(1,64) << 63)
    ZF  = (res == BitVecVal(0,64))
    SF  = (msb(res) == BitVecVal(1,1))
    return res, CF, OF, ZF, SF

def AND64(x, y):
    res = x & y
    ZF  = (res == BitVecVal(0,64))
    SF  = (msb(res) == BitVecVal(1,1))
    CF  = BoolVal(False)
    OF  = BoolVal(False)
    return res, CF, OF, ZF, SF

def OR64(x, y):
    res = x | y
    ZF  = (res == BitVecVal(0,64))
    SF  = (msb(res) == BitVecVal(1,1))
    CF  = BoolVal(False)
    OF  = BoolVal(False)
    return res, CF, OF, ZF, SF

def XOR64(x, y):
    res = x ^ y
    ZF  = (res == BitVecVal(0,64))
    SF  = (msb(res) == BitVecVal(1,1))
    CF  = BoolVal(False)
    OF  = BoolVal(False)
    return res, CF, OF, ZF, SF


def CMP64(x, y):
    pass
    return SUB64(x, y)

def TEST64(x, y):
    """res = x & y；ZF=(res==0)，CF=OF=0；SF=sign(res)"""
    return AND64(x, y)

def BT64(x, imm_or_bv):
    pass
    if isinstance(imm_or_bv, int):
        bit = Extract(imm_or_bv, imm_or_bv, x)
    else:

        idx = Extract(5,0, imm_or_bv)
        bit = Extract(0,0, LShR(x, ZeroExt(x.size()-idx.size(), idx)))
    CF = (bit == BitVecVal(1,1))
    return CF

def SHL64(x, count):
    pass
    if isinstance(count, int):
        c = count & 0x3f
        if c == 0:
            return x, None, None
        res = x << c

        CF = Extract(64 - c, 64 - c, x)
        OF = None
        if c == 1:
            OF = (msb(res) != msb(x))
        return res, CF == BitVecVal(1,1), OF
    else:

        return x << ZeroExt(58, Extract(5,0,count)), None, None

def SHR64(x, count):
    if isinstance(count, int):
        c = count & 0x3f
        if c == 0:
            return x, None, None
        res = LShR(x, c)
        CF = Extract(c-1, c-1, x)
        OF = None
        if c == 1:
            OF = (msb(x) == BitVecVal(1,1))
        return res, CF == BitVecVal(1,1), OF
    else:
        return LShR(x, ZeroExt(58, Extract(5,0,count))), None, None

def SAR64(x, count):
    if isinstance(count, int):
        c = count & 0x3f
        if c == 0:
            return x, None, None
        res = x >> c
        CF = Extract(c-1, c-1, x)
        OF = None
        if c == 1:
            OF = BoolVal(False)
        return res, CF == BitVecVal(1,1), OF
    else:
        return x >> ZeroExt(58, Extract(5,0,count)), None, None


def MULX64(rdx_val, src):
    pass

    lo = Extract(63, 0, uext(rdx_val, 64) * uext(src, 64))
    hi = Extract(127, 64, uext(rdx_val, 64) * uext(src, 64))
    return lo, hi

def MUL64_rax_x(x):
    prod = uext(x,64) * uext(BitVec('RAX_in',64), 64)
    lo = Extract(63,0, prod)
    hi = Extract(127,64, prod)

    cf_of = (hi != BitVecVal(0,64))
    return lo, hi, cf_of, cf_of

def IMUL32_1(eax):
    pass
    a64 = sext(Extract(31,0,eax), 32)
    prod = a64 * a64
    lo = Extract(31,0, prod)
    full64 = prod

    signext_ok = (Extract(63,32, full64) == (Concat(RepeatBitVec(msb(lo), 32), BitVecVal(0,0)) if False else SignExt(32, ZeroExt(0, lo))))
    OF = Not(Extract(63,32, full64) == SignExt(32, lo))
    CF = OF
    return full64, OF, CF

def IMUL64_1(rax):
    pass
    a128 = sext(rax, 64)
    prod = a128 * a128
    lo = Extract(63,0, prod)
    hi = Extract(127,64, prod)

    OF = (hi != SignExt(64, lo))
    CF = OF
    return lo, hi, OF, CF


def ADCX64(dst, src, CF_in):
    pass
    res, CF, _, ZF, SF = ADC64(dst, src, CF_in)

    return res, CF, ZF, SF

def ADOX64(dst, src, OF_in):
    pass
    cin = If(OF_in, BitVecVal(1,64), BitVecVal(0,64))
    s1 = dst + src
    c1 = ULT(s1, dst)
    s2 = s1 + cin
    c2 = ULT(s2, s1)
    res = s2

    OF = Or(c1, c2)
    ZF = (res == BitVecVal(0,64))
    SF = (msb(res) == BitVecVal(1,1))
    return res, OF, ZF, SF


def SETcc_byte(cond):
    pass
    return If(cond, BitVecVal(1,8), BitVecVal(0,8))


def SETC(CF):  return SETcc_byte(CF)
def SETO(OF):  return SETcc_byte(OF)
def SETZ(ZF):  return SETcc_byte(ZF)
def SETS(SF):  return SETcc_byte(SF)


def ulex_ge_4x64(r3,r2,r1,r0, q3,q2,q1,q0):
    pass

    c3 = UGT(r3, q3); e3 = (r3 == q3)
    c2 = UGT(r2, q2); e2 = (r2 == q2)
    c1 = UGT(r1, q1); e1 = (r1 == q1)
    ge0 = Or(UGT(r0,q0), r0==q0)
    return Or(c3, And(e3, c2), And(e3,e2, c1), And(e3,e2,e1, ge0))


def mk256(l0,l1,l2,l3):
    return Concat(l3,l2,l1,l0)

def mk64(l, h):
    return Concat(h, l)

def split256(x):
    return (Extract(63,0,x), Extract(127,64,x), Extract(191,128,x), Extract(255,192,x))

def split64(x):
    return (Extract(31,0,x), Extract(63,32,x))

def split512(x):
    return (Extract(63,0,x), Extract(127,64,x), Extract(191,128,x), Extract(255,192,x),
            Extract(319,256,x), Extract(383,320,x), Extract(447,384,x), Extract(511,448,x))

def MULX64(rdx_val, src):
    pass
    prod = ZeroExt(64, rdx_val) * ZeroExt(64, src)
    lo = Extract(63, 0, prod)
    hi = Extract(127, 64, prod)
    return lo, hi

def ADCX64(dst, src, CF_in):
    pass
    cin  = If(CF_in, BitVecVal(1,64), BitVecVal(0,64))
    s1   = dst + src
    c1   = ULT(s1, dst)
    s2   = s1 + cin
    c2   = ULT(s2, s1)
    res  = s2
    CF   = Or(c1, c2)
    return res, CF

def ADOX64(dst, src, OF_in):
    pass
    cin  = If(OF_in, BitVecVal(1,64), BitVecVal(0,64))
    s1   = dst + src
    c1   = ULT(s1, dst)
    s2   = s1 + cin
    c2   = ULT(s2, s1)
    res  = s2
    OF   = Or(c1, c2)
    return res, OF


def example_dual_chain_step(r11,r12,r13,r14, a,b,c,d, CF_in, OF_in):
    pass


    r11_, CF1, _, _ = ADCX64(r11, a, CF_in)
    r12_, OF1, _, _ = ADOX64(r12, b, OF_in)
    r13_, CF2, _, _ = ADCX64(r13, c, CF1)
    r14_, OF2, _, _ = ADOX64(r14, d, OF1)
    return (r11_, r12_, r13_, r14_, CF2, OF2)
