import cvc5
from cvc5 import Kind

from Model.Config import VerificationConfig
from Model.Context import VerificationContext
from Tools.Check import require_type
from Tools.Errors import SolverTimeoutError, SolverUnknownError
from Tools.FieldArithmetic import concrete_bit_operation
from Tools.Logging import log_message


class ExpandedCVC5:
    prime_dic = {
        "bn128": 0x30644E72E131A029B85045B68181585D2833E84879B9709143E1F593F0000001,
        "bls12381": 0x73EDA753299D7D483339D80809A1D80553BDA402FFFE5BFEFFFFFFFF00000001,
        "goldilocks": 0xFFFFFFFF00000001,
        "grumpkin": 0x30644E72E131A029B85045B68181585D97816A916871CA8D3C208C16D87CFD47,
        "secq256r1": 0xFFFFFFFF00000001000000000000000000000000FFFFFFFFFFFFFFFFFFFFFFFF,
        "pallas": 0x40000000000000000000000000000000224698FC094CF91B992D30ED00000001,
        "vesta": 0x40000000000000000000000000000000224698FC0994A8DD8C46EB2100000001,
    }

    R_dic = {"bn128": 0xE0A77C19A07DF2F666EA36F7879462E36FC76959F60CD29AC96341C4FFFFFFB}

    Rr_dic = {"bn128": 9915499612839321149637521777990102151350674507940716049588462388200839649614}

    def __init__(self, prime_name, config: VerificationConfig | None = None):
        self.config = config or VerificationConfig(prime_name=prime_name)
        self.context = VerificationContext()
        require_type(str, prime_name)
        prime = ExpandedCVC5.prime_dic[prime_name]
        self.__prime_name = prime_name
        self.__prime = prime
        self.__slv = cvc5.Solver()
        if self.config.solver_timeout_ms:
            self.__slv.setOption("tlimit-per", str(self.config.solver_timeout_ms))
        self.__slv.setLogic("ALL")
        self.__slv.setOption("produce-models", "true" if self.config.produce_models else "false")
        self.__slv.setOption("mbqi", "true")

        self.__F = self.__slv.mkFiniteFieldSort(prime)
        self.__R = self.FF_number(ExpandedCVC5.R_dic[prime_name])
        self.__Rr = self.Rr_dic[prime_name]
        self.__B = self.__slv.getBooleanSort()
        self.__FF_zero = self.FF_number(0)
        self.__FF_one = self.FF_number(1)

        self.__FF2F_binary_operations = self.__slv.mkFunctionSort([self.__F, self.__F], self.__F)
        self.__F2F_unary_bit_operations = self.__slv.mkFunctionSort([self.__F], self.__F)
        self.__FF2B_Compare = self.__slv.mkFunctionSort(
            [self.__F, self.__F], self.__B
        )

        self.init_comparator()
        self.init_bit_operations()
        self.init_other_operations()

    def mkBoolean(self, value):
        return self.__slv.mkBoolean(value)

    def simplify(self, term):
        """Apply native simplification without installing new assumptions."""
        return self.__slv.simplify(term)

    def fold_ground_bit_term(self, term):
        """Instantiate concrete bit semantics; leave symbolic/other UFs intact.

        This is specification-based evaluation, not a theorem about arbitrary
        uninterpreted functions. Match the actual operator objects, not names.
        """
        if term.getKind() != Kind.APPLY_UF or term.getNumChildren() != 3:
            return term
        operators = {
            self.__left_shift: "ShiftL",
            self.__right_shift: "ShiftR",
            self.__bit_and: "BitAnd",
            self.__bit_or: "BitOr",
            self.__bit_xor: "BitXor",
        }
        op = operators.get(term[0])
        if op is None or not all(arg.isFiniteFieldValue() for arg in (term[1], term[2])):
            return term
        value = concrete_bit_operation(
            op,
            int(term[1].getFiniteFieldValue()),
            int(term[2].getFiniteFieldValue()),
            self.prime(),
        )
        return self.FF_number(value)

    def log_message(self):
        log_message(self.__slv)

    def init_comparator(self):

        self.__FFF_Gt = self.__slv.mkConst(self.__FF2B_Compare, "FFF_Gt")


        a = self.__slv.mkVar(self.__F, "a")
        b = self.__slv.mkVar(self.__F, "b")
        c = self.__slv.mkVar(self.__F, "c")


        eq = self.__slv.mkTerm(Kind.EQUAL, a, b)
        not_eq = self.__slv.mkTerm(Kind.NOT, eq)
        gt = self.__slv.mkTerm(Kind.APPLY_UF, self.__FFF_Gt, a, b)
        not_gt = self.__slv.mkTerm(Kind.NOT, gt)
        property = self.__slv.mkTerm(
            Kind.AND,
            self.__slv.mkTerm(Kind.IMPLIES, eq, not_gt),
            self.__slv.mkTerm(Kind.IMPLIES, gt, not_eq),
        )
        property_exp = self.mkTerm(
            Kind.FORALL, self.__slv.mkTerm(Kind.VARIABLE_LIST, a, b), property
        )
        self.__slv.assertFormula(property_exp)


        imply = self.__slv.mkTerm(
            Kind.IMPLIES,
            self.__slv.mkTerm(
                Kind.AND,
                self.__slv.mkTerm(Kind.APPLY_UF, self.__FFF_Gt, a, b),
                self.__slv.mkTerm(Kind.APPLY_UF, self.__FFF_Gt, b, c),
            ),
            self.__slv.mkTerm(Kind.APPLY_UF, self.__FFF_Gt, a, c),
        )

        transitivity = self.__slv.mkTerm(
            Kind.FORALL, self.__slv.mkTerm(Kind.VARIABLE_LIST, a, b, c), imply
        )

        if self.config.assert_operator_properties:
            self.__slv.assertFormula(transitivity)

    def init_bit_operations(self):
        self.__right_shift = self.__slv.mkConst(
            self.__FF2F_binary_operations, "FFF_RST"
        )
        self.__left_shift = self.__slv.mkConst(
            self.__FF2F_binary_operations, "FFF_LST"
        )
        self.__bit_and = self.__slv.mkConst(
            self.__FF2F_binary_operations, "FFF_BIT_AND"
        )
        self.__bit_or = self.__slv.mkConst(
            self.__FF2F_binary_operations, "FFF_BIT_OR"
        )
        self.__bit_xor = self.__slv.mkConst(
            self.__FF2F_binary_operations, "FFF_BIT_XOR"
        )

        self.__bit_not = self.__slv.mkConst(
            self.__F2F_unary_bit_operations, "FFF_BIT_NOT"
        )
        self.__bit_complement = self.__slv.mkConst(
            self.__F2F_unary_bit_operations, "FFF_BIT_COMPLEMENT"
        )


        if self.config.assert_operator_properties:
            self.init_right_shift()
            self.init_left_shift()
            self.init_bit_and()
            self.init_bit_or()
            self.init_bit_xor()
            self.init_bit_not()
            self.init_bit_complement()

    def init_right_shift(self):
        a = self.__slv.mkVar(self.__F, "a")
        b = self.__slv.mkVar(self.__F, "b")
        c = self.__slv.mkVar(self.__F, "c")

        right_shift_P1 = self.__slv.mkTerm(
            Kind.FORALL,
            self.__slv.mkTerm(Kind.VARIABLE_LIST, a, b, c),
            self.__slv.mkTerm(
                Kind.EQUAL,
                self.__slv.mkTerm(
                    Kind.APPLY_UF,
                    self.__right_shift,
                    self.__slv.mkTerm(Kind.APPLY_UF, self.__right_shift, a, b),
                    c,
                ),
                self.__slv.mkTerm(
                    Kind.APPLY_UF,
                    self.__right_shift,
                    a,
                    self.__slv.mkTerm(Kind.FINITE_FIELD_ADD, b, c),
                ),
            ),
        )


        right_shift_P2 = self.__slv.mkTerm(
            Kind.FORALL,
            self.__slv.mkTerm(Kind.VARIABLE_LIST, a),
            self.__slv.mkTerm(
                Kind.EQUAL,
                self.__slv.mkTerm(Kind.APPLY_UF, self.__right_shift, a, self.__FF_zero),
                a,
            ),
        )

        self.__slv.assertFormula(right_shift_P1)
        self.__slv.assertFormula(right_shift_P2)

    def init_left_shift(self):
        a = self.__slv.mkVar(self.__F, "a")
        b = self.__slv.mkVar(self.__F, "b")
        c = self.__slv.mkVar(self.__F, "c")

        left_shift_P1 = self.__slv.mkTerm(
            Kind.FORALL,
            self.__slv.mkTerm(Kind.VARIABLE_LIST, a, b, c),
            self.__slv.mkTerm(
                Kind.EQUAL,
                self.__slv.mkTerm(
                    Kind.APPLY_UF,
                    self.__left_shift,
                    self.__slv.mkTerm(Kind.APPLY_UF, self.__left_shift, a, b),
                    c,
                ),
                self.__slv.mkTerm(
                    Kind.APPLY_UF,
                    self.__left_shift,
                    a,
                    self.__slv.mkTerm(Kind.FINITE_FIELD_ADD, b, c),
                ),
            ),
        )


        left_shift_P2 = self.__slv.mkTerm(
            Kind.FORALL,
            self.__slv.mkTerm(Kind.VARIABLE_LIST, a),
            self.__slv.mkTerm(
                Kind.EQUAL,
                self.__slv.mkTerm(Kind.APPLY_UF, self.__left_shift, a, self.__FF_zero),
                a,
            ),
        )

        self.__slv.assertFormula(left_shift_P1)
        self.__slv.assertFormula(left_shift_P2)

    def init_bit_and(self):
        a = self.__slv.mkVar(self.__F, "a")
        b = self.__slv.mkVar(self.__F, "b")

        bit_and_P1 = self.__slv.mkTerm(
            Kind.FORALL,
            self.__slv.mkTerm(Kind.VARIABLE_LIST, a, b),
            self.__slv.mkTerm(
                Kind.EQUAL,
                self.__slv.mkTerm(Kind.APPLY_UF, self.__bit_and, a, b),
                self.__slv.mkTerm(Kind.APPLY_UF, self.__bit_and, b, a),
            ),
        )


        bit_and_P3 = self.__slv.mkTerm(
            Kind.FORALL,
            self.__slv.mkTerm(Kind.VARIABLE_LIST, a),
            self.__slv.mkTerm(
                Kind.EQUAL, self.__slv.mkTerm(Kind.APPLY_UF, self.__bit_and, a, a), a
            ),
        )


        bit_and_P4 = self.__slv.mkTerm(
            Kind.FORALL,
            self.__slv.mkTerm(Kind.VARIABLE_LIST, a),
            self.__slv.mkTerm(
                Kind.EQUAL,
                self.__slv.mkTerm(Kind.APPLY_UF, self.__bit_and, a, self.__FF_zero),
                self.__FF_zero,
            ),
        )


        bit_and_P5 = self.__slv.mkTerm(
            Kind.FORALL,
            self.__slv.mkTerm(Kind.VARIABLE_LIST, a),
            self.__slv.mkTerm(
                Kind.OR,
                self.__slv.mkTerm(
                    Kind.EQUAL,
                    self.__slv.mkTerm(Kind.APPLY_UF, self.__bit_and, a, self.__FF_one),
                    self.__FF_one,
                ),
                self.__slv.mkTerm(
                    Kind.EQUAL,
                    self.__slv.mkTerm(Kind.APPLY_UF, self.__bit_and, a, self.__FF_one),
                    self.__FF_zero,
                ),
            ),
        )

        self.__slv.assertFormula(bit_and_P1)
        self.__slv.assertFormula(bit_and_P3)
        self.__slv.assertFormula(bit_and_P4)
        self.__slv.assertFormula(bit_and_P5)

    def init_bit_or(self):
        a = self.__slv.mkVar(self.__F, "a")
        b = self.__slv.mkVar(self.__F, "b")

        bit_or_P1 = self.__slv.mkTerm(
            Kind.FORALL,
            self.__slv.mkTerm(Kind.VARIABLE_LIST, a, b),
            self.__slv.mkTerm(
                Kind.EQUAL,
                self.__slv.mkTerm(Kind.APPLY_UF, self.__bit_or, a, b),
                self.__slv.mkTerm(Kind.APPLY_UF, self.__bit_or, b, a),
            ),
        )


        bit_or_P3 = self.__slv.mkTerm(
            Kind.FORALL,
            self.__slv.mkTerm(Kind.VARIABLE_LIST, a),
            self.__slv.mkTerm(Kind.EQUAL, self.__slv.mkTerm(Kind.APPLY_UF, self.__bit_or, a, a), a),
        )


        bit_or_P4 = self.__slv.mkTerm(
            Kind.FORALL,
            self.__slv.mkTerm(Kind.VARIABLE_LIST, a),
            self.__slv.mkTerm(
                Kind.EQUAL, self.__slv.mkTerm(Kind.APPLY_UF, self.__bit_or, a, self.__FF_zero), a
            ),
        )

        self.__slv.assertFormula(bit_or_P1)
        self.__slv.assertFormula(bit_or_P3)
        self.__slv.assertFormula(bit_or_P4)

    def init_bit_xor(self):
        a = self.__slv.mkVar(self.__F, "a")
        b = self.__slv.mkVar(self.__F, "b")

        bit_xor_P1 = self.__slv.mkTerm(
            Kind.FORALL,
            self.__slv.mkTerm(Kind.VARIABLE_LIST, a, b),
            self.__slv.mkTerm(
                Kind.EQUAL,
                self.__slv.mkTerm(Kind.APPLY_UF, self.__bit_xor, a, b),
                self.__slv.mkTerm(Kind.APPLY_UF, self.__bit_xor, b, a),
            ),
        )


        bit_xor_P3 = self.__slv.mkTerm(
            Kind.FORALL,
            self.__slv.mkTerm(Kind.VARIABLE_LIST, a),
            self.__slv.mkTerm(
                Kind.EQUAL, self.__slv.mkTerm(Kind.APPLY_UF, self.__bit_xor, a, a), self.__FF_zero
            ),
        )


        bit_xor_P4 = self.__slv.mkTerm(
            Kind.FORALL,
            self.__slv.mkTerm(Kind.VARIABLE_LIST, a),
            self.__slv.mkTerm(
                Kind.EQUAL, self.__slv.mkTerm(Kind.APPLY_UF, self.__bit_xor, a, self.__FF_zero), a
            ),
        )

        self.__slv.assertFormula(bit_xor_P1)
        self.__slv.assertFormula(bit_xor_P3)
        self.__slv.assertFormula(bit_xor_P4)

    def init_bit_not(self):

        pass

    def init_bit_complement(self):
        pass

    def init_other_operations(self):
        self.__FF_pow = self.__slv.mkConst(self.__FF2F_binary_operations, "FF_pow")
        self.__FF_mod = self.__slv.mkConst(self.__FF2F_binary_operations, "FF_mod")
        self.__FF_int_div = self.__slv.mkConst(self.__FF2F_binary_operations, "FF_int_div")

    def prime(self):
        return self.__prime

    def slv(self):
        return self.__slv

    def F(self):
        return self.__F

    def B(self):
        return self.__B

    def R(self):
        return self.__R

    def Rr(self):
        return self.__Rr

    def FF_number(self, num):
        return self.__slv.mkFiniteFieldElem(num, self.__F)

    def FF_zero(self):
        return self.__FF_zero

    def FF_one(self):
        return self.__FF_one

    def Boolean_True(self):
        return self.__slv.mkTrue()

    def Boolean_False(self):
        return self.__slv.mkFalse()

    def FF_const(self, name):
        require_type(str, name)
        return self.__slv.mkConst(self.__F, name)

    def Bool_const(self, name):
        require_type(str, name)
        return self.__slv.mkConst(self.__B, name)

    def mkTerm(self, kind_or_op, *args):
        return self.__slv.mkTerm(kind_or_op, *args)


    def associativeForm(self, terms):
        if len(terms) == 0:
            return self.Boolean_True()
        elif len(terms) == 1:
            return terms[0]
        else:
            return self.mkTerm(Kind.AND, *terms)

    def mkConst(self, Sort_sort, symbol=None):
        return self.__slv.mkConst(Sort_sort, symbol)

    def mkVar(self, Sort_sort, symbol=None):
        return self.__slv.mkVar(Sort_sort, symbol)

    def mkFiniteFieldElem(self, value, Sort_sort, int_base=10):
        return self.__slv.mkFiniteFieldElem(value, Sort_sort, int_base)

    def assertFormula(self, Term_term):
        self.__slv.assertFormula(Term_term)

    def push(self):
        self.__slv.push()

    def pop(self):
        self.__slv.pop()

    def checkSat(self):
        result = self.__slv.checkSat()
        if result.isUnknown():
            explanation = result.getUnknownExplanation()
            if explanation == cvc5.UnknownExplanation.TIMEOUT:
                raise SolverTimeoutError(explanation)
            raise SolverUnknownError(explanation)
        return result

    def getValue(self, term_or_list):
        return self.__slv.getValue(term_or_list)

    def mkFFTerm_Add(self, a, b):
        return self.mkTerm(Kind.FINITE_FIELD_ADD, a, b)

    def mkFFTerm_Sub(self, a, b):
        mb = self.mkTerm(Kind.FINITE_FIELD_NEG, b)
        return self.mkTerm(Kind.FINITE_FIELD_ADD, a, mb)

    def mkFFTerm_Mul(self, a, b):
        return self.mkTerm(Kind.FINITE_FIELD_MULT, a, b)

    def mkFFTerm_Neg(self, a):
        return self.mkTerm(Kind.FINITE_FIELD_NEG, a)

    def mkFFTerm_Inv(self, a, b):
        result = self.mkConst(self.__F, self.context.fresh_name("inv"))
        mul = self.mkFFTerm_Mul(result, b)
        eq = self.mkFFTerm_Eq(self.FF_one(), mul)
        return self.mkFFTerm_Mul(a, result), eq


    def mkFFTerm_Right_Shift(self, raw, shift_num):
        return self.fold_ground_bit_term(
            self.mkTerm(Kind.APPLY_UF, self.__right_shift, raw, shift_num)
        )


    def mkFFTerm_Left_Shift(self, raw, left_num):
        return self.fold_ground_bit_term(
            self.mkTerm(Kind.APPLY_UF, self.__left_shift, raw, left_num)
        )

    def mkFFTerm_Bit_And(self, a, b):
        return self.fold_ground_bit_term(self.mkTerm(Kind.APPLY_UF, self.__bit_and, a, b))

    def mkFFTerm_Bit_Or(self, a, b):
        return self.fold_ground_bit_term(self.mkTerm(Kind.APPLY_UF, self.__bit_or, a, b))

    def mkFFTerm_Bit_Xor(self, a, b):
        return self.fold_ground_bit_term(self.mkTerm(Kind.APPLY_UF, self.__bit_xor, a, b))

    def mkFFTerm_Bit_Not(self, a):
        return self.mkTerm(Kind.APPLY_UF, self.__bit_not, a)

    def mkFFTerm_bit_Complement(self, a):
        return self.mkFFTerm_Sub(self.FF_number((1 << self.prime().bit_length()) - 1), a)

    def mkFFTerm_Pow(self, a, b):
        return self.mkTerm(Kind.APPLY_UF, self.__FF_pow, a, b)

    def mkFFTerm_Mod(self, a, b):
        return self.mkTerm(Kind.APPLY_UF, self.__FF_mod, a, b)

    def mkFFTerm_IntDiv(self, a, b):
        return self.mkTerm(Kind.APPLY_UF, self.__FF_int_div, a, b)

    def mkFFTerm_Eq(self, a, b):
        return self.mkTerm(Kind.EQUAL, a, b)

    def mkFFTerm_Neq(self, a, b):
        Eq = self.mkFFTerm_Eq(a, b)
        return self.mkTerm(Kind.NOT, Eq)

    def mkFFTerm_Gt(self, a, b):
        raw_gt = self.mkTerm(Kind.APPLY_UF, self.__FFF_Gt, a, b)
        return raw_gt

    def mkFFTerm_Ge(self, a, b):
        Gt = self.mkFFTerm_Gt(a, b)
        Eq = self.mkFFTerm_Eq(a, b)
        return self.mkTerm(Kind.OR, Gt, Eq)

    def mkFFTerm_Lt(self, a, b):
        Ge = self.mkFFTerm_Ge(a, b)
        return self.mkTerm(Kind.NOT, Ge)

    def mkFFTerm_Le(self, a, b):
        Gt = self.mkFFTerm_Gt(a, b)
        return self.mkTerm(Kind.NOT, Gt)

    def mkBool_And(self, a, b):
        return self.mkTerm(Kind.AND, a, b)

    def mkBool_Or(self, a, b):
        return self.mkTerm(Kind.OR, a, b)

    def mkBool_Not(self, a):
        return self.mkTerm(Kind.NOT, a)

    def get_model(self, signals, show=False):
        if not self.config.produce_models:
            if show:
                log_message("SAT")
                log_message("Model generation disabled by self.config.produce_models")
            return list()
        outcome = list()
        if show:
            log_message("SAT")
            log_message(f"P is {self.__prime_name} values {self.__prime}")
        for signal in signals:
            value = self.getValue(signal.toSmt())
            item = f"{signal.id_name} == {value}"
            outcome.append(item)
            if show:
                item = item.replace(f"{self.__prime}", "P")
                log_message(f"{item}")
        return outcome

    def get_model_smt(self, SMTs, show=False):
        if not self.config.produce_models:
            if show:
                log_message("SAT")
                log_message("Model generation disabled by self.config.produce_models")
            return list()
        outcome = list()
        if show:
            log_message("SAT")
            log_message(f"P is {self.__prime_name} values {self.__prime}")
        for smt in SMTs:
            value = self.getValue(smt)
            item = f"{smt} == {value}"
            outcome.append(item)
            if show:
                item = item.replace(f"{self.__prime}", "P")
                log_message(f"{item}")
        return outcome


    def check_equality(self, exp_A, exp_B, signals=None):
        self.push()
        try:
            aim_property = self.mkTerm(
                Kind.AND,
                self.mkTerm(Kind.IMPLIES, exp_A, exp_B),
                self.mkTerm(Kind.IMPLIES, exp_B, exp_A),
            )
            neg_property = self.mkTerm(Kind.NOT, aim_property)
            self.assertFormula(neg_property)
            outcome = self.checkSat().isUnsat()
            if not outcome and signals is not None and self.config.produce_models:
                self.get_model(signals, True)
        finally:
            self.pop()
        return outcome


    def check_implies(self, exp_A, exp_B, signals=None):
        self.push()
        try:
            aim_property = self.mkTerm(Kind.IMPLIES, exp_A, exp_B)
            neg_property = self.mkTerm(Kind.NOT, aim_property)
            self.assertFormula(neg_property)
            outcome = self.checkSat().isUnsat()
            if not outcome and signals is not None and self.config.produce_models:
                self.get_model(signals, True)
        finally:
            self.pop()
        return outcome


    def check_equality_with_settings(self, exp_A, exp_B, settings, signals=None):
        self.push()
        try:
            aim_property = self.mkTerm(
                Kind.AND,
                self.mkTerm(Kind.IMPLIES, exp_A, exp_B),
                self.mkTerm(Kind.IMPLIES, exp_B, exp_A),
            )
            for setting in settings:
                self.assertFormula(setting)
            neg_property = self.mkTerm(Kind.NOT, aim_property)
            self.assertFormula(neg_property)
            outcome = self.checkSat().isUnsat()
            if not outcome and signals is not None and self.config.produce_models:
                self.get_model(signals, True)
        finally:
            self.pop()
        return outcome


    def check_implies_with_settings(self, exp_A, exp_B, settings, signals=None):
        self.push()
        try:
            aim_property = self.mkTerm(Kind.IMPLIES, exp_A, exp_B)
            for setting in settings:
                self.assertFormula(setting)
            neg_property = self.mkTerm(Kind.NOT, aim_property)
            self.assertFormula(neg_property)
            outcome = self.checkSat().isUnsat()
            if not outcome and signals is not None and self.config.produce_models:
                self.get_model(signals, True)
        finally:
            self.pop()
        return outcome

    def check_satisfy(self, exp, SMTs=None):
        self.push()
        try:
            self.assertFormula(exp)
            raw_outcome = self.checkSat()
            outcome = raw_outcome.isSat()
            if outcome and SMTs is not None and self.config.produce_models:
                self.get_model_smt(SMTs, True)
        finally:
            self.pop()
        return outcome

    def check_satisfy_with_settings(self, exp, settings, SMTs=None):
        self.push()
        try:
            for setting in settings:
                self.assertFormula(setting)
            self.assertFormula(exp)
            outcome = self.checkSat().isSat()
            if outcome and SMTs is not None and self.config.produce_models:
                self.get_model_smt(SMTs, True)
        finally:
            self.pop()
        return outcome

    def getAssertions(self):
        return self.__slv.getAssertions()

    def printAssertions(self):
        log_message(self.__slv.getAssertions())

    def mergeIfElseValue(self, if_v, else_v, if_cond, else_cond):
        from Tools.Symbolic import as_field

        if_v, else_v = as_field(if_v, self), as_field(else_v, self)
        result = self.mkConst(self.__F, self.context.fresh_name("branch"))

        if_eq = self.mkFFTerm_Eq(result, if_v)
        else_eq = self.mkFFTerm_Eq(result, else_v)
        if_imply = self.mkTerm(Kind.IMPLIES, if_cond, if_eq)
        else_imply = self.mkTerm(Kind.IMPLIES, else_cond, else_eq)
        term = self.mkTerm(Kind.AND, if_imply, else_imply)
        return result, term
