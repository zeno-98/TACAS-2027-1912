import json

from cvc5 import Kind

from Model.Main.DealSym import SymDataDic
from Tools.ExpandedCVC5 import ExpandedCVC5


class R1CSDealer:
    def __init__(
        self,
        exp_slv: ExpandedCVC5,
        sym_data_dic: SymDataDic,
        constraints_path,
        substitutions_path=None,
    ):
        self.__exp_slv = exp_slv
        self.config = exp_slv.config
        self.__sym_data_dic = sym_data_dic

        file = open(constraints_path, "r")
        constraints_context = json.load(file)
        file.close()
        self.__raw_constraints = constraints_context["constraints"]
        self.__constraint_terms = list()
        self.__constraint_terms_independent = None
        self.__variable_dic = dict()
        self.__substitution_terms = list()

        if self.config.substitutions_enabled():
            file = open(substitutions_path, "r")
            self.__raw_substitutions = json.load(file)
            file.close()

        self.arrange_constraints()

    def get_constraint_terms(self):
        return self.__constraint_terms

    def get_substitution_terms(self):
        return self.__substitution_terms

    def get_constraint_independent_terms(self):
        if self.__constraint_terms_independent is None:
            self.__constraint_terms_independent = [
                self.arrange_one_constraint_independently(c) for c in self.__raw_constraints
            ]
        return (self.__constraint_terms_independent, self.__variable_dic)

    def arrange_constraints(self):
        for const in self.__raw_constraints:
            item = self.arrange_one_constraint(const)
            self.__constraint_terms.append(item)

        if self.config.substitutions_enabled():
            for signal_id, term in self.__raw_substitutions.items():
                signal = self.__sym_data_dic.get_s_item(signal_id)
                linear = self.arrange_linear(term, False)
                if linear is None:
                    pass
                eq = self.__exp_slv.mkFFTerm_Eq(signal, linear)
                self.__substitution_terms.append(eq)
            pass

    def arrange_one_constraint(self, const):
        a = self.arrange_linear(const[0], True)
        b = self.arrange_linear(const[1], True)
        c = self.arrange_linear(const[2], True)
        if a is self.__exp_slv.FF_zero() or b is self.__exp_slv.FF_zero():
            a_times_b = self.__exp_slv.FF_zero()
        else:
            a_times_b = self.__exp_slv.mkTerm(Kind.FINITE_FIELD_MULT, a, b)

        return self.__exp_slv.mkTerm(Kind.EQUAL, a_times_b, c)


    def arrange_linear(self, linear, flag=True):
        items = list()
        for w_add, coe in linear.items():
            if w_add == "0":
                item = self.__exp_slv.FF_number(coe)
            else:
                if flag:
                    variable = self.__sym_data_dic.get_w_item(w_add)
                else:
                    variable = self.__sym_data_dic.get_s_item(w_add)
                ff_coe = self.__exp_slv.FF_number(coe)
                item = self.__exp_slv.mkTerm(Kind.FINITE_FIELD_MULT, ff_coe, variable)
            items.append(item)

        if len(items) == 0:
            return self.__exp_slv.FF_zero()
        elif len(items) == 1:
            return items[0]
        else:
            return self.__exp_slv.mkTerm(Kind.FINITE_FIELD_ADD, *items)

    def arrange_one_constraint_independently(self, const):
        a = self.arrange_linear_independently(const[0])
        b = self.arrange_linear_independently(const[1])
        c = self.arrange_linear_independently(const[2])
        if a is None or b is None:
            a_times_b = self.__exp_slv.FF_zero()
        else:
            a_times_b = self.__exp_slv.mkTerm(Kind.FINITE_FIELD_MULT, a, b)

        if c is None:
            c = self.__exp_slv.FF_zero()

        return self.__exp_slv.mkTerm(Kind.EQUAL, a_times_b, c)

    def arrange_linear_independently(self, linear):
        items = list()
        for w_add, coe in linear.items():
            if w_add == "0":
                item = self.__exp_slv.FF_number(coe)
            else:
                variable = self.__sym_data_dic.get_w_item(w_add)
                witness_smt = self.__exp_slv.FF_const(f"witness_{w_add}")
                self.__variable_dic[variable] = witness_smt
                ff_coe = self.__exp_slv.FF_number(coe)
                item = self.__exp_slv.mkTerm(Kind.FINITE_FIELD_MULT, ff_coe, witness_smt)
            items.append(item)

        if len(items) == 0:
            return None
        elif len(items) == 1:
            return items[0]
        else:
            return self.__exp_slv.mkTerm(Kind.FINITE_FIELD_ADD, *items)
