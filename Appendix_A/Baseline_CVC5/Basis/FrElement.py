from itertools import count

from cvc5.pythonic import *


_fresh_ids = count()

class FrElement:
    P_int = IntVal(0x30644e72e131a029b85045b68181585d2833e84879b9709143e1f593f0000001)
    R_int = IntVal(0x0e0a77c19a07df2f666ea36f7879462e36fc76959f60cd29ac96341c4ffffffb)
    R2_int = IntVal(0x0216d0b17f4e44a58c49833d53bb808553fe3ab1e35c59e31bb8e645ae216da7)

    P_bv = BitVecVal(0x30644e72e131a029b85045b68181585d2833e84879b9709143e1f593f0000001, 256)
    R_bv = BitVecVal(0x0e0a77c19a07df2f666ea36f7879462e36fc76959f60cd29ac96341c4ffffffb, 256)
    R_INV_bv = BitVecVal(0x15ebf95182c5551cc8260de4aeb85d5d090ef5a9e111ec87dc5ba0056db1194e, 256)
    R2_bv = BitVecVal(0x0216d0b17f4e44a58c49833d53bb808553fe3ab1e35c59e31bb8e645ae216da7, 256)

    Fr_SHORT = 0x00
    Fr_LONG = 0x80
    Fr_SHORTMONTGOMERY = 0x40
    Fr_LONGMONTGOMERY = 0xC0

    def __init__(self, name_prefix: str):

        self.shortVal = BitVec(f'{name_prefix}_shortVal', 32)
        self.longVal = BitVec(f'{name_prefix}_longVal', 256)
        self.type = BitVec(f'{name_prefix}_type', 32)

    @classmethod
    def fresh(cls, name_prefix: str = "fr_tmp"):
        """Create an FrElement whose SMT symbols cannot alias another expansion."""
        return cls(f"{name_prefix}_{next(_fresh_ids)}")

    def get_dict(self):
        """Return a dict for convenient field access."""
        return {
            'shortVal': self.shortVal,
            'longVal': self.longVal,
            'type': self.type
        }

    def equals_int_constraint(self, v) -> ExprRef:
        """
        v: Int sort (Int("x"))
        Generate mathematically equivalent constraints for self == v
        """

        d = self.get_dict()

        p = FrElement.P_bv
        R_inv = FrElement.R_INV_bv


        long_int = BV2Int(d["longVal"], False)
        short_int = BV2Int(SignExt(224, d["shortVal"]), True)


        montgomery_normal = URem(
            ZeroExt(256, d["longVal"]) * ZeroExt(256, R_inv),
            ZeroExt(256, p),
        )
        longmont_int = BV2Int(montgomery_normal, False)
        shortmont_int = BV2Int(montgomery_normal, False)

        return Or(And(d["type"] == FrElement.Fr_SHORT, short_int == v),
                  And(d["type"] == FrElement.Fr_LONG, long_int == v),
                  And(d["type"] == FrElement.Fr_LONGMONTGOMERY, longmont_int == v),
                  And(d["type"] == FrElement.Fr_SHORTMONTGOMERY, shortmont_int == v))


class CircuitConstants(FrElement):
    def __init__(self, shortVal: int, longVal: int, typeVal: int):
        self.shortVal = BitVecVal(shortVal, 32)
        self.longVal = BitVecVal(longVal, 256)
        self.type = BitVecVal(typeVal, 32)


if __name__ == '__main__':
    P = 0x30644e72e131a029b85045b68181585d2833e84879b9709143e1f593f0000001
    R = 0x0e0a77c19a07df2f666ea36f7879462e36fc76959f60cd29ac96341c4ffffffb

    print(hex((2*R)% P))
