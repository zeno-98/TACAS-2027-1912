from z3 import *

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

def split256(x):
    return (Extract(63,0,x), Extract(127,64,x), Extract(191,128,x), Extract(255,192,x))


def ADCX64(A, B, CF):
    Ap = ZeroExt(64, A)
    Bp = ZeroExt(64, B)
    CFp = ZeroExt(64, CF)
    result = Ap + Bp + CFp
    return Extract(63,0, result), Extract(127, 64, result)

def ADOX64(A, B, OF):
    Ap = ZeroExt(64, A)
    Bp = ZeroExt(64, B)
    CFp = ZeroExt(64, OF)
    result = Ap + Bp + CFp
    return Extract(63,0, result), Extract(127, 64, result)

