import copy

from Model.CircomSourceCode.CircomBuildinWords import CBW, OP
from Model.Main.OperatorSemantics import (
    arrangeNumber,
    compute_deterministic_infixOp,
    compute_deterministic_prefixOp,
    generate_infix_term,
    generate_prefix_term,
)
from Tools.Errors import ModelingError, ResourceLimitError, UnsupportedSyntaxError
from Tools.Logging import log_message
from Tools.Symbolic import (
    as_bool,
    concrete_condition,
    conditional_value,
    guarded_terms,
    select_value,
)


class F_var:
    def __init__(self, name):
        self.name = name
        self.value = 0

    def type(self):
        return CBW.Var

    def __str__(self):
        return f"{self.name} = {self.value}"


class F_var_array:
    @staticmethod
    def generate_from_list(name, value_list, owner):
        var_list = list()
        var_array = F_var_array(name, None)
        owner.add_var(var_array, name)
        for i in range(len(value_list)):
            item = value_list[i]
            var_name = f"{name}[{i}]"
            if isinstance(item, list):
                var_list.append(F_var_array.generate_from_list(var_name, item, owner))
                var_array.child_type = CBW.VarArray
            else:
                var = F_var(var_name)
                var.value = item
                var_list.append(var)
                var_array.child_type = CBW.Var
                owner.add_var(var, var_name)
        var_array.var_list = var_list

    def __init__(self, name, structure):
        self.name = name
        if structure is None:
            self.child_type = None
            self.var_list = None
        elif len(structure) == 1:
            self.child_type = CBW.Var
            self.var_list = list()
            for i in range(structure[0]):
                var = F_var(f"{name}[{i}]")
                self.var_list.append(var)
        else:
            self.child_type = CBW.VarArray
            self.var_list = list()
            for i in range(structure[0]):
                child_Array = F_var_array(f"{name}[{i}]", structure[1:])
                self.var_list.append(child_Array)

    def get_all_var_dict(self):
        outcome = dict()
        outcome[self.name] = self
        if self.child_type == CBW.VarArray:
            for sub_array in self.var_list:
                outcome.update(sub_array.get_all_var_dict())
        elif self.child_type == CBW.Var:
            for var in self.var_list:
                outcome[var.name] = var
        return outcome

    def get_value_list(self):
        outcome = list()
        if self.child_type == CBW.Var:
            for var in self.var_list:
                outcome.append(var.value)
        elif self.child_type == CBW.VarArray:
            for subArray in self.var_list:
                outcome.append(subArray.get_value_list())
        return outcome

    def type(self):
        return CBW.VarArray

    def set_values(self, value_list):
        if self.child_type == CBW.Var:
            for i in range(len(value_list)):
                self.var_list[i].value = value_list[i]
        elif self.child_type == CBW.VarArray:
            for i in range(len(value_list)):
                self.var_list[i].set_values(value_list[i])

    def __str__(self):
        return self.name


class FunctionFlow:
    """Return/fallthrough paths produced while symbolically executing a function."""

    def __init__(self, return_guard=False, return_value=0, fallthrough_guard=True):
        self.return_guard = return_guard
        self.return_value = return_value
        self.fallthrough_guard = fallthrough_guard

    @classmethod
    def continues(cls):
        return cls()

    @classmethod
    def returns(cls, value):
        return cls(return_guard=True, return_value=value, fallthrough_guard=False)


class FunctionCall:
    def __init__(self, func_name, args_values, exp_slv, circuit_terms):


        self.__func_name = func_name
        self.__variable_dic = dict()
        self.__exp_slv = exp_slv
        self.config = exp_slv.config
        self.__prime = exp_slv.prime()
        self.__ret_value = 0
        self.circuit_terms = circuit_terms
        func = self.__exp_slv.context.functions[func_name]
        func_args = func.get_args()
        func_block = func.get_block()
        self.deal_args(func_args, args_values)
        flow = self.deal_block(func_block)
        if not self._guard_is_false(flow.return_guard):
            self.__ret_value = flow.return_value

    def deal_args(self, args, args_values):
        for i in range(len(args)):
            name = args[i]
            var = F_var(name)
            value = args_values[i]
            if isinstance(value, list):
                F_var_array.generate_from_list(name, value, self)
            else:
                var.value = args_values[i]
                self.__variable_dic[name] = var

    def add_var(self, var, name):
        self.__variable_dic[name] = var

    def deal_block(self, stmt):
        func_stmts = stmt[CBW.stmts.value]
        flow = FunctionFlow.continues()
        for sub_stmt in func_stmts:
            if self._guard_is_false(flow.fallthrough_guard):
                break
            if self._guard_is_true(flow.fallthrough_guard):
                next_flow = self.deal_sub_field(sub_stmt)
            else:
                with guarded_terms(
                    self.circuit_terms, flow.fallthrough_guard, self.__exp_slv
                ):
                    next_flow = self.deal_sub_field(sub_stmt)
            flow = self._sequence_flows(flow, next_flow)
        return flow

    def deal_sub_field(self, sub_stmt):
        for subfield, value in sub_stmt.items():
            if subfield == CBW.InitializationBlock.value:
                return self.deal_initialization(value)
            elif subfield == CBW.Substitution.value:
                return self.deal_substitution(value)
            elif subfield == CBW.Block.value:
                return self.deal_block(value)
            elif subfield == CBW.While.value:
                return self.deal_while(value)
            elif subfield == CBW.IfThenElse.value:
                return self.encode_if(value)
            elif subfield == CBW.Return.value:
                return self.deal_return(value)
            elif subfield == CBW.Assert.value:
                return FunctionFlow.continues()
            else:
                raise UnsupportedSyntaxError(f"Unsupported function statement: {subfield}")

    def deal_initialization(self, stmt):
        initializations = stmt[CBW.initializations.value]
        for item in initializations:
            for subfield, value in item.items():
                if subfield == CBW.Declaration.value:
                    self.deal_declaration(value)
                elif subfield == CBW.Substitution.value:
                    self.deal_substitution(value)
                else:
                    log_message("unsolved subfield :" + subfield)
        return FunctionFlow.continues()

    def deal_declaration(self, stmt):
        xtype = stmt[CBW.xtype.value]
        name = stmt[CBW.name.value]
        dimensions = stmt[CBW.dimensions.value]
        if xtype == CBW.Var.value:
            self.build_var(name, dimensions)
        elif xtype == CBW.Component.value:
            raise UnsupportedSyntaxError("component in func")
        elif CBW.Signal.value in xtype:
            raise UnsupportedSyntaxError("signal in func")

    def evaluate_expression(self, stmt):
        if CBW.Number.value in stmt:
            cond = stmt[CBW.Number.value][1][0]
            if cond == 0:
                return 0
            else:
                array = stmt[CBW.Number.value][1][1]
                return arrangeNumber(array, self.__exp_slv.prime())
        elif CBW.Variable.value in stmt:
            variable = stmt[CBW.Variable.value]
            var_name = variable[CBW.name.value]
            access = variable[CBW.access.value]
            is_component, name_suffix, point_suffix = self.get_access(access)

            key = var_name + name_suffix
            try:
                var = self.__variable_dic[key]
            except KeyError as error:
                raise ModelingError(
                    f"Function variable {key!r} was used before CirTV modeled its declaration"
                ) from error


            if var.type() == CBW.Var:
                return var.value
            elif var.type() == CBW.Signal:
                return var.toSmt()
            elif var.type() == CBW.VarArray:
                return var.get_value_list()
        elif CBW.InfixOp.value in stmt:
            stmt = stmt[CBW.InfixOp.value]
            left = stmt[CBW.lhe.value]
            op = stmt[CBW.infix_op.value]
            right = stmt[CBW.rhe.value]
            left_value = self.evaluate_expression(left)
            right_value = self.evaluate_expression(right)
            return self.evaluate_infix(left_value, op, right_value)
        elif CBW.PrefixOp.value in stmt:
            stmt = stmt[CBW.PrefixOp.value]
            op = stmt[CBW.prefix_op.value]
            right = stmt[CBW.rhe.value]
            right_value = self.evaluate_expression(right)
            return self.evaluate_prefix(op, right_value)
        elif CBW.InlineSwitchOp.value in stmt:
            stmt = stmt[CBW.InlineSwitchOp.value]
            cond = stmt[CBW.cond.value]
            true_case = stmt[CBW.if_true.value]
            false_case = stmt[CBW.if_false.value]
            return conditional_value(
                self.evaluate_expression(cond),
                lambda: self.evaluate_expression(true_case),
                lambda: self.evaluate_expression(false_case),
                self.circuit_terms,
                self.__exp_slv,
            )
        elif CBW.Call.value in stmt:
            return self.call_function(stmt)
        elif CBW.ArrayInLine.value in stmt:
            stmt = stmt[CBW.ArrayInLine.value]
            return self.evaluate_array_literal(stmt)
        else:
            log_message("unsupported VarStmtType!")

    def call_function(self, stmt):
        call_stmt = stmt[CBW.Call.value]
        func_name = call_stmt[CBW.id.value]
        args_raw_values = call_stmt[CBW.args.value]
        args_values = list()
        for arg_raw_value in args_raw_values:
            arg_value = self.evaluate_expression(arg_raw_value)
            args_values.append(arg_value)
        func_call = FunctionCall(func_name, args_values, self.__exp_slv, self.circuit_terms)
        return func_call.get_return()

    def get_access(self, access):
        is_component = False

        name_suffix = ""

        point_suffix = ""

        pointed = False
        for acc in access:
            if CBW.ArrayAccess.value in acc:
                stmt = acc[CBW.ArrayAccess.value]
                index = self.evaluate_expression(stmt)
                if not isinstance(index, int):
                    raise UnsupportedSyntaxError(
                        "Symbolic array indexing in a Circom function is not supported"
                    )
                if pointed:
                    point_suffix = f"{point_suffix}[{index}]"
                else:
                    name_suffix = f"{name_suffix}[{index}]"
            elif CBW.ComponentAccess.value in acc:
                pointed = True
                call_name = acc[CBW.ComponentAccess.value]
                point_suffix = f"{call_name}"
                is_component = True
            else:
                pass
        return (is_component, name_suffix, point_suffix)

    def get_dimension_structure(self, dimensions):
        data = list()
        for stmt in dimensions:
            n = self.evaluate_expression(stmt)
            data.append(n)
        return data

    def build_dimension_names(self, suffix, dimensions, i):
        if i < len(dimensions):
            stmt = dimensions[i]
            n = self.evaluate_expression(stmt)

            next = list()
            for suf in suffix:
                for index in range(0, n):
                    next.append(f"{suf}[{index}]")
            return self.build_dimension_names(next, dimensions, i + 1)
        else:
            return suffix

    def build_var(self, name, dimensions):
        structure = self.get_dimension_structure(dimensions)
        if len(structure) == 0:
            var = F_var(name)
            self.__variable_dic[name] = var
        else:
            var_array = F_var_array(name, structure)
            self.__variable_dic.update(var_array.get_all_var_dict())

    def deal_substitution(self, stmt):
        op = stmt[CBW.op.value]
        name = stmt[CBW.subbed_var.value]

        access = stmt[CBW.access.value]

        is_component, name_suffix, point_suffix = self.get_access(access)
        name = name + name_suffix

        left = self.__variable_dic[name]
        right = stmt[CBW.rhe.value]

        if op == OP.AssignVar.value:
            if left.type() == CBW.Var:
                left.value = self.evaluate_expression(right)
            elif left.type() == CBW.VarArray:
                if CBW.UniformArray.value in right:
                    uniform_array = right[CBW.UniformArray.value]
                    array_data = self.evaluate_uniform_array(uniform_array)
                    left.set_values(array_data)
                elif CBW.ArrayInLine.value in right:
                    array_inline = right[CBW.ArrayInLine.value]
                    array_data = self.evaluate_array_literal(array_inline)
                    left.set_values(array_data)
                else:
                    array_data = self.evaluate_expression(right)
                    left.set_values(array_data)
        else:
            raise UnsupportedSyntaxError("op")

        return FunctionFlow.continues()

    def evaluate_uniform_array(self, uniform_array):
        outcome = list()
        value_stmt = uniform_array[CBW.value.value]
        if CBW.Number.value in value_stmt or CBW.Variable.value in value_stmt:
            value = self.evaluate_expression(value_stmt)
        elif CBW.UniformArray.value in value_stmt:
            value = self.evaluate_uniform_array(value_stmt[CBW.UniformArray.value])
        dimension = uniform_array[CBW.dimension.value]
        size = self.evaluate_expression(dimension)
        for i in range(size):
            outcome.append(value)
        return outcome

    def evaluate_array_literal(self, array_inline):
        outcome = list()
        values_stmt = array_inline[CBW.values.value]
        for stmt in values_stmt:
            if CBW.ArrayInLine.value in stmt:
                value = self.evaluate_array_literal(stmt[CBW.ArrayInLine.value])
            else:
                value = self.evaluate_expression(stmt)
            outcome.append(value)
        return outcome

    def deal_while(self, stmt):
        for iteration in range(self.config.max_loop_depth + 1):
            if not concrete_condition(
                self.check_cond(stmt[CBW.cond.value]), self.__exp_slv, "function loop condition"
            ):
                return FunctionFlow.continues()
            if iteration == self.config.max_loop_depth:
                raise ResourceLimitError("Source function loop iteration limit reached")
            body_flow = self.deal_sub_field(stmt[CBW.stmt.value])
            if not self._guard_is_false(body_flow.return_guard):
                if not self._guard_is_false(body_flow.fallthrough_guard):
                    raise UnsupportedSyntaxError(
                        "Conditional return inside a function loop is not supported"
                    )
                return body_flow

    def evaluate_infix(self, left, op, right):
        if isinstance(left, int) and isinstance(right, int):
            return compute_deterministic_infixOp(left, op, right, self.__exp_slv.prime())
        if isinstance(left, int):
            if isinstance(left, bool):
                left = self.__exp_slv.FF_one() if left else self.__exp_slv.FF_zero()
            else:
                left = self.__exp_slv.FF_number(left)
        if isinstance(right, int):
            if isinstance(right, bool):
                right = self.__exp_slv.FF_one() if right else self.__exp_slv.FF_zero()
            else:
                right = self.__exp_slv.FF_number(right)
        return self.encode_infix(left, op, right)

    def evaluate_prefix(self, op, right):
        if isinstance(right, int):
            return compute_deterministic_prefixOp(op, right, self.__exp_slv.prime())
        else:
            return self.encode_prefix(op, right)

    def encode_infix(self, left, op, right):
        result, auxiliary = generate_infix_term(left, op, right, self.__exp_slv)
        if auxiliary is not None:
            self.circuit_terms.append(auxiliary)
        return result

    def encode_prefix(self, op, right):
        return generate_prefix_term(op, right, self.__exp_slv)

    def check_cond(self, stmt):
        return self.evaluate_expression(stmt)

    @staticmethod
    def _guard_is_true(guard):
        return isinstance(guard, bool) and guard

    @staticmethod
    def _guard_is_false(guard):
        return isinstance(guard, bool) and not guard

    def _guard_not(self, guard):
        if self._guard_is_true(guard):
            return False
        if self._guard_is_false(guard):
            return True
        return self.__exp_slv.mkBool_Not(guard)

    def _guard_and(self, left, right):
        if self._guard_is_false(left) or self._guard_is_false(right):
            return False
        if self._guard_is_true(left):
            return right
        if self._guard_is_true(right):
            return left
        return self.__exp_slv.mkBool_And(left, right)

    def _guard_or(self, left, right):
        if self._guard_is_true(left) or self._guard_is_true(right):
            return True
        if self._guard_is_false(left):
            return right
        if self._guard_is_false(right):
            return left
        return self.__exp_slv.mkBool_Or(left, right)

    def _select_return_value(self, guard, yes, no):
        if self._guard_is_true(guard):
            return yes
        if self._guard_is_false(guard):
            return no
        return select_value(guard, yes, no, self.__exp_slv)

    def _sequence_flows(self, first, second):
        """Compose two statement flows, executing *second* on first's fallthrough."""
        second_return = self._guard_and(first.fallthrough_guard, second.return_guard)
        return_guard = self._guard_or(first.return_guard, second_return)
        fallthrough_guard = self._guard_and(
            first.fallthrough_guard, second.fallthrough_guard
        )
        if self._guard_is_false(first.return_guard):
            return_value = second.return_value
        elif self._guard_is_false(second_return):
            return_value = first.return_value
        else:
            return_value = self._select_return_value(
                first.return_guard, first.return_value, second.return_value
            )
        return FunctionFlow(return_guard, return_value, fallthrough_guard)

    def encode_if(self, stmt):
        cond = as_bool(self.check_cond(stmt[CBW.cond.value]), self.__exp_slv)
        yes, no = stmt[CBW.if_case.value], stmt[CBW.else_case.value]
        if isinstance(cond, bool):
            arm = yes if cond else no
            return self.deal_sub_field(arm) if arm is not None else FunctionFlow.continues()
        original = self.__variable_dic


        def fork_variables():
            memo = {}

            def clone(value):
                if isinstance(value, (F_var, F_var_array)):
                    if id(value) in memo:
                        return memo[id(value)]
                    result = copy.copy(value)
                    memo[id(value)] = result
                    if isinstance(value, F_var_array):
                        result.var_list = [clone(v) for v in value.var_list]
                    return result
                return value

            return {name: clone(value) for name, value in original.items()}

        branches = []
        try:
            for arm, guard in [(yes, cond), (no, self.__exp_slv.mkBool_Not(cond))]:
                self.__variable_dic = fork_variables()
                with guarded_terms(self.circuit_terms, guard, self.__exp_slv):
                    flow = (
                        self.deal_sub_field(arm)
                        if arm is not None
                        else FunctionFlow.continues()
                    )
                branches.append((self.__variable_dic, flow))
        finally:
            self.__variable_dic = original

        yes_branch, no_branch = branches
        yes_flow, no_flow = yes_branch[1], no_branch[1]
        not_cond = self._guard_not(cond)
        yes_return = self._guard_and(cond, yes_flow.return_guard)
        no_return = self._guard_and(not_cond, no_flow.return_guard)
        yes_fallthrough = self._guard_and(cond, yes_flow.fallthrough_guard)
        no_fallthrough = self._guard_and(not_cond, no_flow.fallthrough_guard)


        continuation_selector = yes_fallthrough
        for name, value in original.items():
            if isinstance(value, F_var):
                value.value = select_value(
                    continuation_selector,
                    yes_branch[0][name].value,
                    no_branch[0][name].value,
                    self.__exp_slv,
                )

        return_guard = self._guard_or(yes_return, no_return)
        fallthrough_guard = self._guard_or(yes_fallthrough, no_fallthrough)
        if self._guard_is_false(yes_return):
            return_value = no_flow.return_value
        elif self._guard_is_false(no_return):
            return_value = yes_flow.return_value
        else:
            return_value = self._select_return_value(
                yes_return, yes_flow.return_value, no_flow.return_value
            )
        return FunctionFlow(return_guard, return_value, fallthrough_guard)

    def deal_return(self, stmt):
        self.__ret_value = self.evaluate_expression(stmt[CBW.value.value])
        return FunctionFlow.returns(self.__ret_value)

    def get_return(self):
        return self.__ret_value


    getVarStmtValue = evaluate_expression
    deal_uniformArray = evaluate_uniform_array
    deal_arrayInline = evaluate_array_literal
    dealVarInfixOp = evaluate_infix
    dealVarPrefixOp = evaluate_prefix
    mkInfixTerm = encode_infix
    mkPrefixTerm = encode_prefix
    deal_ifThenElse = encode_if
