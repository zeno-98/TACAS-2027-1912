from cvc5 import Kind

from Model.CircomSourceCode.CircomBuildinWords import CBW, OP
from Model.CircomSourceCode.FunctionCall import FunctionCall
from Model.CircomSourceCode.Interfaces import Type
from Model.CircomSourceCode.LogicTree import LogicNode
from Model.CircomSourceCode.Signal import Signal, SignalArray, SignalTypes
from Model.CircomSourceCode.Var import Var, VarArray
from Model.Main.OperatorSemantics import (
    arrangeNumber,
    compute_deterministic_infixOp,
    compute_deterministic_prefixOp,
    generate_infix_term,
    generate_prefix_term,
)
from Model.Types import EvaluationMode
from Tools.Check import require_type
from Tools.Errors import (
    ResourceLimitError,
    UnsupportedSyntaxError,
)
from Tools.ExpandedCVC5 import ExpandedCVC5
from Tools.Logging import log_message, warn_input_dependent_assert_once
from Tools.Symbolic import (
    as_bool,
    as_field,
    concrete_condition,
    conditional_value,
    guarded_terms,
)


class _UnresolvedTag(Exception):
    """A compiler-checked tag whose value is supplied by component wiring."""


class Component(Type):
    @staticmethod
    def main_component(js_mc, exp_slv: ExpandedCVC5):
        component = Component("main", exp_slv)
        prime = exp_slv.prime()
        call = js_mc[1][CBW.Call.value]
        template_name = call[CBW.id.value]
        raw_args = call[CBW.args.value]
        args = Component.deal_main_args(raw_args, prime)
        component.call_template(template_name, args)
        return component

    @staticmethod
    def deal_main_args(args, prime):
        outcome = list()
        for stmt in args:
            arg_value = Component.deal_main_arg_core(stmt, prime)
            outcome.append(arg_value)
        return outcome


    @staticmethod
    def deal_main_arg_core(stmt, prime):
        for key, item in stmt.items():
            if key == CBW.Number.value:
                value_type = item[1][0]
                if value_type == 0:
                    return 0
                else:
                    array = item[1][1]
                    return arrangeNumber(array, prime)
            elif key == CBW.InfixOp.value:
                op = item[CBW.infix_op.value]
                lhe = item[CBW.lhe.value]
                rhe = item[CBW.rhe.value]
                delt_lhe = Component.deal_main_arg_core(lhe, prime)
                delt_rhe = Component.deal_main_arg_core(rhe, prime)
                value = compute_deterministic_infixOp(delt_lhe, op, delt_rhe, prime)
                return value
            elif key == CBW.PrefixOp.value:
                op = item[CBW.prefix_op.value]
                rhe = item[CBW.rhe.value]
                delt_rhe = Component.deal_main_arg_core(rhe, prime)
                value = compute_deterministic_prefixOp(op, delt_rhe, prime)
                return value
            elif key == CBW.InlineSwitchOp.value:
                cond = item[CBW.cond.value]
                true_case = item[CBW.if_true.value]
                false_case = item[CBW.if_false.value]
                if Component.deal_main_arg_core(cond, prime) != 0:
                    return Component.deal_main_arg_core(true_case, prime)
                else:
                    return Component.deal_main_arg_core(false_case, prime)

            elif key == CBW.ArrayInLine.value:
                outcome = list()
                values_stmt = item[CBW.values.value]
                for stmt in values_stmt:
                    value = Component.deal_main_arg_core(stmt, prime)
                    outcome.append(value)
                return outcome

            else:
                raise ValueError("unsupported main args types")

    def __init__(self, call_name, exp_slv: ExpandedCVC5):
        require_type(str, call_name)
        require_type(ExpandedCVC5, exp_slv)
        self.__exp_slv = exp_slv
        self.config = exp_slv.config

        self.__call_name = call_name

        self.__id_name = ""

        self.__sub_components = dict()

        self.__variable_dic = dict()
        self.__signal_dic = dict()
        self.__parameter_list = list()
        self.__input_signal_dic = dict()
        self.__output_signal_dic = dict()
        self.__all_signals_dic = None
        self.__anonymous_component_names = set()
        self.__pending_template_block = None
        self.__pending_input_names = set()
        self.computation_terms = list()
        self.constraint_terms = list()
        self.__all_signals_dic = None

    def call_template(self, template_name, args_values, defer_until_inputs=False):

        template = self.__exp_slv.context.templates[template_name]
        suffix = template.prepare_build_component()
        self.__id_name = template.get_name() + suffix
        args_names = template.get_args()
        self.init_parameter_list(args_names, args_values)
        block = template.get_block()
        if not defer_until_inputs:
            self.encode_block(block)
            return

        self.__pending_template_block = block
        self.__pending_input_names = self.predeclare_template_inputs(block)
        self.finish_template_if_ready()

    def predeclare_template_inputs(self, block):
        input_names = set()
        original_variables = dict(self.__variable_dic)
        input_variables = {}
        constant_names = set()

        def references(value):
            if isinstance(value, list):
                for item in value:
                    yield from references(item)
            elif isinstance(value, dict):
                variable = value.get(CBW.Variable.value)
                if isinstance(variable, dict):
                    yield variable[CBW.name.value]
                for child in value.values():
                    yield from references(child)

        input_dimensions = []
        constant_assignments = {}

        def collect(statement):
            if CBW.Declaration.value in statement:
                declaration = statement[CBW.Declaration.value]
                xtype = declaration[CBW.xtype.value]
                signal_type = xtype.get(CBW.Signal.value) if isinstance(xtype, dict) else None
                if signal_type and signal_type[0] == CBW.Input.value:
                    input_dimensions.extend(declaration[CBW.dimensions.value])
            elif CBW.Substitution.value in statement:
                assignment = statement[CBW.Substitution.value]
                if assignment[CBW.op.value] == OP.AssignVar.value:
                    constant_assignments[assignment[CBW.subbed_var.value]] = assignment[CBW.rhe.value]
            elif CBW.InitializationBlock.value in statement:
                for child in statement[CBW.InitializationBlock.value][CBW.initializations.value]:
                    collect(child)
            elif CBW.Block.value in statement:
                for child in statement[CBW.Block.value][CBW.stmts.value]:
                    collect(child)

        for statement in block[CBW.stmts.value]:
            collect(statement)
        needed_constants = set(references(input_dimensions))
        pending = list(needed_constants)
        while pending:
            name = pending.pop()
            for dependency in references(constant_assignments.get(name, {})):
                if dependency not in needed_constants:
                    needed_constants.add(dependency)
                    pending.append(dependency)

        def visit(statement):
            if CBW.Declaration.value in statement:
                declaration = statement[CBW.Declaration.value]
                xtype = declaration[CBW.xtype.value]
                signal_type = xtype.get(CBW.Signal.value) if isinstance(xtype, dict) else None
                if signal_type and signal_type[0] == CBW.Input.value:
                    name = declaration[CBW.name.value]
                    previous_keys = set(self.__variable_dic)
                    self.encode_declaration(declaration)
                    input_variables.update({
                        key: value for key, value in self.__variable_dic.items()
                        if key not in previous_keys
                    })
                    input_names.add(name)
                elif (xtype == CBW.Var.value and declaration.get("is_constant")
                      and not declaration[CBW.dimensions.value]
                      and declaration[CBW.name.value] in needed_constants):
                    self.encode_declaration(declaration)
                    constant_names.add(declaration[CBW.name.value])
            elif CBW.Substitution.value in statement:
                assignment = statement[CBW.Substitution.value]
                if assignment[CBW.op.value] == OP.AssignVar.value and assignment[CBW.subbed_var.value] in constant_names:
                    self.encode_assignment(assignment)
            elif CBW.InitializationBlock.value in statement:
                for child in statement[CBW.InitializationBlock.value][CBW.initializations.value]:
                    visit(child)
            elif CBW.Block.value in statement:
                for child in statement[CBW.Block.value][CBW.stmts.value]:
                    visit(child)

        try:
            for statement in block[CBW.stmts.value]:
                visit(statement)
        finally:


            self.__variable_dic = original_variables | input_variables
        return input_names

    def finish_template_if_ready(self):
        if self.__pending_template_block is None:
            return
        for name in self.__pending_input_names:
            signal = self.__variable_dic[name]
            children = signal.get_all_children() if isinstance(signal, SignalArray) else [signal]
            if any(not child.is_assigned for child in children):
                return
        block = self.__pending_template_block
        self.__pending_template_block = None
        self.__pending_input_names = set()
        self.encode_block(block)

    def init_parameter_list(self, args_names, args_values):
        for i in range(len(args_names)):
            call_name = args_names[i]
            id_name = self.build_id_name(call_name)
            value = args_values[i]
            if isinstance(value, int):
                var = Var(call_name, id_name, self.__exp_slv)
                var.value = args_values[i]
                self.__variable_dic[call_name] = var
                self.__parameter_list.append(var)
            elif isinstance(value, VarArray):
                var_array = VarArray.deep_clone_and_rename(
                    call_name, id_name, value, self.__exp_slv
                )
                self.record_var_array(var_array)
            elif isinstance(value, list):
                var_array = VarArray.generate_from_list(call_name, id_name, value, self.__exp_slv)
                self.record_var_array(var_array)
            else:
                pass

    def type(self):
        return CBW.Component

    def get_all_computation_terms(self):
        outcome = list()
        outcome.extend(self.computation_terms)
        for call_name, comp in self.__sub_components.items():
            outcome.extend(comp.get_all_computation_terms())
        return outcome


    def get_all_calculate_terms(self):
        return self.get_all_computation_terms()

    def get_all_constraint_terms(self):
        outcome = list()
        outcome.extend(self.constraint_terms)
        for call_name, comp in self.__sub_components.items():
            outcome.extend(comp.get_all_constraint_terms())
        return outcome

    def get_all_signals_dic(self):
        if self.__all_signals_dic is None:
            self.__all_signals_dic = dict()
            self.__all_signals_dic.update(self.__signal_dic)
            for call_name, comp in self.__sub_components.items():
                sub_comp_signals = comp.get_all_signals_dic()
                for signal in sub_comp_signals.values():
                    signal.loc_sym_name(self.__call_name)
                    self.__all_signals_dic[signal.id_name] = signal
        return self.__all_signals_dic

    def get_io_signal(self, call_name):
        require_type(str, call_name)
        return self.__variable_dic[call_name]

    def get_output_signals_dic(self):
        return self.__output_signal_dic

    def get_input_signals_dic(self):
        return self.__input_signal_dic

    def encode_block(self, block, node=None):
        stmts = block[CBW.stmts.value]
        for stmt in stmts:
            self.encode_statement(stmt, node)


    def encode_statement(self, stmt, node=None):
        for subfield, value in stmt.items():
            if subfield == CBW.InitializationBlock.value:
                self.encode_initialization_block(value)
            elif subfield == CBW.Substitution.value:
                self.encode_assignment(value, node)
            elif subfield == CBW.Block.value:
                self.encode_block(value, node)
            elif subfield == CBW.ConstraintEquality.value:
                self.encode_constraint_equality(value)
            elif subfield == CBW.While.value:
                self.deal_while(value, node)
            elif subfield == CBW.IfThenElse.value:
                self.encode_if(value, node)
            elif subfield == CBW.Assert.value:
                self.deal_assert(value, node)
            elif subfield == "LogCall":
                pass
            else:
                raise UnsupportedSyntaxError(f"Unsupported source statement: {subfield}")

    def deal_assert(self, value, node=None):
        try:
            assert_value = self.evaluate_expression(value[CBW.arg.value], node)
        except _UnresolvedTag:


            return
        condition = as_bool(assert_value, self.__exp_slv)
        if not isinstance(condition, bool):
            warn_input_dependent_assert_once()
            return
        if not condition:
            raise UnsupportedSyntaxError(
                "Source assertion is false; no witness computation modeled"
            )

    def encode_initialization_block(self, initialization_block):
        initializations = initialization_block[CBW.initializations.value]
        self.encode_initializations(initializations)

    def encode_initializations(self, initialization):
        for item in initialization:
            for subfield, value in item.items():
                if subfield == CBW.Declaration.value:
                    self.encode_declaration(value)
                elif subfield == CBW.Substitution.value:
                    self.encode_assignment(value)
                elif subfield == CBW.Block.value:
                    self.encode_block(value)
                else:
                    log_message("unsolved subfield :" + subfield)

    def encode_declaration(self, declaration):
        xtype = declaration[CBW.xtype.value]
        name = declaration[CBW.name.value]
        dimensions = declaration[CBW.dimensions.value]
        if xtype == CBW.Var.value:
            self.build_var(name, dimensions)
        elif xtype == CBW.Component.value:
            self.build_component(name, dimensions)
        elif xtype == "AnonymousComponent":
            self.__anonymous_component_names.add(name)
        elif CBW.Signal.value in xtype:
            self.build_signal(xtype, name, dimensions)

    def build_var(self, call_name, dimensions):
        id_name = self.build_id_name(call_name)
        suffix = self.build_dimension_names([""], dimensions, 0)

        if suffix[0] != "":
            var_list = list()
            structure = self.get_dimension_structure(dimensions)
            for suf in suffix:
                delt_id_name = id_name + suf
                delt_call_name = call_name + suf
                var = Var(delt_call_name, delt_id_name, self.__exp_slv)

                var_list.append(var)
            var_array = VarArray(call_name, id_name, var_list, structure)
            self.record_var_array(var_array)

        else:
            var = Var(call_name, id_name, self.__exp_slv)
            self.__variable_dic[call_name] = var

    def record_var_array(self, var_array):
        self.__variable_dic[var_array.call_name] = var_array
        if var_array.child_type == CBW.Var:
            for var in var_array.var_list:
                self.__variable_dic[var.call_name] = var
        elif var_array.child_type == CBW.VarArray:
            for child_array in var_array.var_list:
                self.record_var_array(child_array)

    def build_component(self, call_name, dimensions):
        suffix = self.build_dimension_names([""], dimensions, 0)
        for suf in suffix:
            delt_call_name = call_name + suf
            component = Component(delt_call_name, self.__exp_slv)
            self.__variable_dic[delt_call_name] = component
            self.__sub_components[delt_call_name] = component

    def build_signal(self, xtype, call_name, dimensions):
        if call_name in self.__variable_dic:
            return
        id_name = self.build_id_name(call_name)
        raw_type = xtype[CBW.Signal.value][0]
        declared_tags = xtype[CBW.Signal.value][1]
        if raw_type == CBW.Input.value:
            signal_type = SignalTypes.Input
        elif raw_type == CBW.Output.value:
            signal_type = SignalTypes.Output
        elif raw_type == CBW.Intermediate.value:
            signal_type = SignalTypes.Intermediate
        else:
            raise UnsupportedSyntaxError(raw_type)

        suffix = self.build_dimension_names([""], dimensions, 0)
        signal_list = list()
        for suf in suffix:
            delt_id_name = id_name + suf
            delt_call_name = call_name + suf
            delt_sym_name = f"{self.__call_name}.{delt_call_name}"
            smt = self.__exp_slv.mkConst(self.__exp_slv.F(), delt_id_name)
            signal = Signal(
                delt_call_name,
                delt_id_name,
                delt_sym_name,
                signal_type,
                smt,
                self.__call_name == "main",
            )
            for tag in declared_tags:
                signal.tags[tag] = None
            self.__variable_dic[delt_call_name] = signal
            self.__signal_dic[signal.id_name] = signal
            signal_list.append(signal)
            if signal_type == SignalTypes.Output:
                self.__output_signal_dic[signal.id_name] = signal
            elif signal_type == SignalTypes.Input:
                self.__input_signal_dic[signal.id_name] = signal
        if len(dimensions) > 0:
            signalArray = SignalArray(
                call_name, id_name, signal_list, self.get_dimension_structure(dimensions)
            )
            for tag in declared_tags:
                signalArray.tags[tag] = None
            self.record_signal_array(signalArray)

    def record_signal_array(self, signal_array):
        self.__variable_dic[signal_array.call_name] = signal_array
        if signal_array.child_type == CBW.SignalArray:
            for child_array in signal_array.signal_list:
                self.record_signal_array(child_array)

    def get_dimension_structure(self, dimensions, node=None):
        data = list()
        for stmt in dimensions:
            n = self.evaluate_expression(stmt, node)
            data.append(n)
        return data

    def build_dimension_names(self, suffix, dimensions, i, node=None):
        if i < len(dimensions):
            stmt = dimensions[i]
            n = self.evaluate_expression(stmt, node)

            next = list()
            for suf in suffix:
                for index in range(0, n):
                    next.append(f"{suf}[{index}]")
            return self.build_dimension_names(next, dimensions, i + 1)
        else:
            return suffix

    def component_name_mapping(self, name_prefix):
        if name_prefix in self.__sub_components.keys():
            current_name = self.__sub_components.get(name_prefix).__id_name
            if len(current_name) != 0:
                return current_name
        return name_prefix

    def encode_assignment(self, substitution, node=None):
        op = substitution[CBW.op.value]
        name = substitution[CBW.subbed_var.value]


        access = substitution[CBW.access.value]

        is_component, name_suffix, point_suffix = self.get_access(access)
        name = name + name_suffix

        base = self.__variable_dic.get(name)
        if (
            is_component
            and isinstance(base, (Signal, SignalArray))
            and point_suffix in base.tags
        ):
            base.set_tag(point_suffix, self.evaluate_expression(substitution[CBW.rhe.value], node))
            return

        if (
            name not in self.__variable_dic
            and substitution[CBW.subbed_var.value] in self.__anonymous_component_names
        ):
            component = Component(name, self.__exp_slv)
            self.__variable_dic[name] = component
            self.__sub_components[name] = component

        left = self.__variable_dic[name]
        input_owner = None
        right = substitution[CBW.rhe.value]

        if op == OP.AssignConstraintSignal.value or op == OP.AssignSignal.value:
            if left.type() is CBW.Signal:
                if left.is_assigned:
                    raise PermissionError(f"multi assignment to signal{left.sym_name}!")
                else:
                    left.is_assigned = True
                delt_left = left.toSmt()

            elif left.type() is CBW.SignalArray:
                assigned_signals = left.get_all_children()
                if any(signal.is_assigned for signal in assigned_signals):
                    raise PermissionError(f"multi assignment to signal array {left.call_name}!")
                for signal in assigned_signals:
                    signal.is_assigned = True
                delt_left = left

            elif left.type() is CBW.Component:
                input_owner = left
                call_name = point_suffix
                left = left.get_io_signal(call_name)
                delt_left = left if isinstance(left, SignalArray) else left.toSmt()
                assigned_signals = (
                    left.get_all_children() if isinstance(left, SignalArray) else [left]
                )
                if any(signal.is_assigned for signal in assigned_signals):
                    raise PermissionError(f"multi assignment to signal {call_name}!")
                else:
                    for signal in assigned_signals:
                        signal.is_assigned = True

            else:
                log_message(f"unsupport left type: {left.type()}")
                delt_left = None

            delt_right = self.evaluate_signal_expression(right, node)
            source_object = self.expression_object(right, node)
            if source_object is not None and isinstance(left, (Signal, SignalArray)):
                left.copy_tags_from(source_object)
            if isinstance(delt_right, int) and isinstance(left, Signal):
                left.value = delt_right
            term = self.construct_eq(delt_left, delt_right)
            self.computation_terms.append(term)
            if op == OP.AssignConstraintSignal.value:

                relation_right = self.evaluate_signal_expression(
                    right, node, mode=EvaluationMode.RELATION
                )
                self.constraint_terms.append(self.construct_eq(delt_left, relation_right))
            if input_owner is not None:
                input_owner.finish_template_if_ready()

        elif op == OP.AssignVar.value:
            if left.type() == CBW.Component:
                call = right[CBW.Call.value]
                template_name = call[CBW.id.value]

                args_raw_values = call[CBW.args.value]
                args_values = list()
                for arg_raw_value in args_raw_values:
                    arg_value = self.evaluate_expression(arg_raw_value, node)
                    args_values.append(arg_value)

                left.call_template(template_name, args_values, defer_until_inputs=True)
            elif left.type() == CBW.Var:
                new_value = self.evaluate_expression(right, node)
                if node is None:
                    left.value = new_value
                else:
                    node.updateVar(left.call_name, new_value)
            elif left.type() == CBW.VarArray:
                if CBW.UniformArray.value in right:
                    uniform_array = right[CBW.UniformArray.value]
                    array_data = self.evaluate_uniform_array(uniform_array)
                    left.set_values(array_data)
                elif CBW.ArrayInLine.value in right:
                    array_inline = right[CBW.ArrayInLine.value]
                    array_data = self.evaluate_array_literal(array_inline)
                    left.set_values(array_data)
                elif CBW.Call.value in right:
                    call_stmt = right[CBW.Call.value]
                    array_data = self.call_function(call_stmt, node)
                    left.set_values(array_data)

    def expression_object(self, expression, node=None):
        if CBW.Variable.value not in expression:
            return None
        variable = expression[CBW.Variable.value]
        name = variable[CBW.name.value]
        is_component, name_suffix, point_suffix = self.get_access(
            variable[CBW.access.value], node
        )
        value = self.__variable_dic.get(name + name_suffix)
        if value is None:
            return None
        if is_component and isinstance(value, Component):
            return value.get_io_signal(point_suffix)
        return value

    def construct_eq(self, left, right):
        if isinstance(left, VarArray) or isinstance(left, SignalArray):
            left_plant_array = left.get_all_children()
            terms = list()

            if isinstance(right, list):
                for i in range(len(left_plant_array)):
                    left_element = left_plant_array[i]
                    if isinstance(right[i], int):
                        element_eq = self.__exp_slv.mkTerm(
                            Kind.EQUAL, left_element.toSmt(), self.__exp_slv.FF_number(right[i])
                        )
                    else:
                        element_eq = self.__exp_slv.mkTerm(
                            Kind.EQUAL, left_element.toSmt(), right[i]
                        )
                    terms.append(element_eq)
            else:
                right_plant_array = right.get_all_children()
                for i in range(len(left_plant_array)):
                    left_element = left_plant_array[i]
                    right_element = right_plant_array[i]
                    element_eq = self.__exp_slv.mkTerm(
                        Kind.EQUAL, left_element.toSmt(), right_element.toSmt()
                    )
                    terms.append(element_eq)
            if len(terms) == 1:
                return terms[0]
            else:
                return self.__exp_slv.mkTerm(Kind.AND, *terms)
        else:
            return self.__exp_slv.mkTerm(
                Kind.EQUAL, as_field(left, self.__exp_slv), as_field(right, self.__exp_slv)
            )

    def evaluate_uniform_array(self, uniform_array, node=None):
        outcome = list()
        value_stmt = uniform_array[CBW.value.value]
        if CBW.Number.value in value_stmt or CBW.Variable.value in value_stmt:
            value = self.evaluate_expression(value_stmt, node)
        elif CBW.UniformArray.value in value_stmt:
            value = self.evaluate_uniform_array(value_stmt[CBW.UniformArray.value])
        dimension = uniform_array[CBW.dimension.value]
        size = self.evaluate_expression(dimension, node)
        for i in range(size):
            outcome.append(value)
        return outcome

    def evaluate_array_literal(self, array_inline, node=None, *, mode=EvaluationMode.RELATION):
        outcome = list()
        values_stmt = array_inline[CBW.values.value]
        for stmt in values_stmt:
            if CBW.ArrayInLine.value in stmt:
                value = self.evaluate_array_literal(stmt[CBW.ArrayInLine.value], node, mode=mode)
            elif CBW.Number.value in stmt or CBW.Variable.value in stmt:
                value = self.evaluate_expression(stmt, node, mode=mode)
            else:
                value = self.evaluate_expression(stmt, node, mode=mode)
            outcome.append(value)
        return outcome

    def get_access(self, access, node=None):
        is_component = False

        name_suffix = ""

        point_suffix = ""

        pointed = False
        for acc in access:
            if CBW.ArrayAccess.value in acc:
                stmt = acc[CBW.ArrayAccess.value]
                index = self.evaluate_expression(stmt, node)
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

    def evaluate_signal_expression(self, item, node=None, *, mode=EvaluationMode.COMPUTATION):
        if CBW.InfixOp.value in item:
            stmt = item[CBW.InfixOp.value]
            left = stmt[CBW.lhe.value]
            infix_op = stmt[CBW.infix_op.value]
            right = stmt[CBW.rhe.value]
            delt_left = self.evaluate_signal_expression(left, node, mode=mode)
            delt_right = self.evaluate_signal_expression(right, node, mode=mode)
            return self.evaluate_infix(delt_left, infix_op, delt_right)


        elif CBW.PrefixOp.value in item:
            stmt = item[CBW.PrefixOp.value]
            prefix_op = stmt[CBW.prefix_op.value]
            right = stmt[CBW.rhe.value]
            delt_right = self.evaluate_signal_expression(right, node, mode=mode)
            return self.evaluate_prefix(prefix_op, delt_right)


        elif CBW.Variable.value in item:
            js_variable = item[CBW.Variable.value]
            name = js_variable[CBW.name.value]

            access = js_variable[CBW.access.value]
            is_component, name_suffix, point_suffix = self.get_access(access)
            name = name + name_suffix

            variable = self.__variable_dic[name]
            if variable.type() is CBW.Signal:

                return variable.toSmt() if mode is EvaluationMode.RELATION else variable.getValue()
            elif variable.type() is CBW.Var:


                return self.evaluate_expression(item, node)
            elif variable.type() is CBW.Component:
                call_name = point_suffix
                signal = variable.get_io_signal(call_name)
                return signal.toSmt() if mode is EvaluationMode.RELATION else signal.getValue()
            elif variable.type() is CBW.SignalArray:
                return variable
            elif variable.type() is CBW.VarArray:
                return variable

        elif CBW.Number.value in item:
            value_type = item[CBW.Number.value][1][0]
            if value_type == 0:
                return 0
            else:
                array = item[CBW.Number.value][1][1]
                return arrangeNumber(array, self.__exp_slv.prime())


        elif CBW.Call.value in item:
            call_stmt = item[CBW.Call.value]
            func_name = call_stmt[CBW.id.value]

            args_raw_values = call_stmt[CBW.args.value]
            args_values = list()
            for arg_raw_value in args_raw_values:
                arg_value = self.evaluate_expression(arg_raw_value, node, mode=mode)
                args_values.append(arg_value)
            func_call = FunctionCall(func_name, args_values, self.__exp_slv, self.computation_terms)
            return func_call.get_return()

        elif CBW.InlineSwitchOp.value in item:
            return self.evaluate_expression(item, node, mode=mode)

        elif CBW.ArrayInLine.value in item:
            array_inline = item[CBW.ArrayInLine.value]
            return self.evaluate_array_literal(array_inline, node, mode=mode)

        else:
            raise UnsupportedSyntaxError(item)

    def evaluate_expression(self, stmt, node, *, mode=EvaluationMode.RELATION):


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
            base = self.__variable_dic.get(var_name + name_suffix)
            if (
                is_component
                and isinstance(base, (Signal, SignalArray))
                and point_suffix in base.tags
            ):
                tag_value = base.get_tag(point_suffix)
                if tag_value is None:
                    raise _UnresolvedTag(point_suffix)
                return tag_value
            if is_component:
                subcomponent = self.__sub_components[var_name + name_suffix]
                var = subcomponent.get_io_signal(point_suffix)
            else:
                var = self.__variable_dic[var_name + name_suffix]
            if var.type() == CBW.Var:
                if node is None:
                    return var.value
                else:
                    value = node.getValue(var.call_name)
                    if value is not None:
                        return value
                    else:
                        return var.value
            elif var.type() == CBW.VarArray:
                return var.get_value_list()
            elif var.type() == CBW.Signal:
                return var.toSmt() if mode is EvaluationMode.RELATION else var.getValue()
            elif var.type() == CBW.SignalArray:
                return var.toSmt() if mode is EvaluationMode.RELATION else var.getValue()
        elif CBW.InfixOp.value in stmt:
            stmt = stmt[CBW.InfixOp.value]
            left = stmt[CBW.lhe.value]
            op = stmt[CBW.infix_op.value]
            right = stmt[CBW.rhe.value]
            left_value = self.evaluate_expression(left, node, mode=mode)
            right_value = self.evaluate_expression(right, node, mode=mode)
            return self.evaluate_infix(left_value, op, right_value)
        elif CBW.PrefixOp.value in stmt:
            stmt = stmt[CBW.PrefixOp.value]
            op = stmt[CBW.prefix_op.value]
            right = stmt[CBW.rhe.value]
            right_value = self.evaluate_expression(right, node, mode=mode)
            return self.evaluate_prefix(op, right_value)
        elif CBW.Call.value in stmt:
            call_stmt = stmt[CBW.Call.value]
            return self.call_function(call_stmt, node, mode=mode)
        elif CBW.InlineSwitchOp.value in stmt:
            stmt = stmt[CBW.InlineSwitchOp.value]
            cond = stmt[CBW.cond.value]
            true_case = stmt[CBW.if_true.value]
            false_case = stmt[CBW.if_false.value]
            return conditional_value(
                self.evaluate_expression(cond, node, mode=mode),
                lambda: self.evaluate_expression(true_case, node, mode=mode),
                lambda: self.evaluate_expression(false_case, node, mode=mode),
                self.computation_terms,
                self.__exp_slv,
            )
        elif CBW.ArrayInLine.value in stmt:
            array_inline = stmt[CBW.ArrayInLine.value]
            return self.evaluate_array_literal(array_inline, node, mode=mode)
        else:
            log_message("unsupported var calculating method")

    def call_function(self, call_stmt, node, *, mode=EvaluationMode.RELATION):
        func_name = call_stmt[CBW.id.value]

        args_raw_values = call_stmt[CBW.args.value]
        args_values = list()
        for arg_raw_value in args_raw_values:
            arg_value = self.evaluate_expression(arg_raw_value, node, mode=mode)
            args_values.append(arg_value)
        func_call = FunctionCall(func_name, args_values, self.__exp_slv, self.computation_terms)
        return func_call.get_return()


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
            self.computation_terms.append(auxiliary)
        return result

    def encode_prefix(self, op, right):
        return generate_prefix_term(op, right, self.__exp_slv)

    def encode_constraint_equality(self, equality):
        left = equality[CBW.lhe.value]
        right = equality[CBW.rhe.value]


        delt_left = self.evaluate_expression(left, None)
        delt_right = self.evaluate_expression(right, None)
        if isinstance(delt_left, int):
            delt_left = self.__exp_slv.FF_number(delt_left)
        if isinstance(delt_right, int):
            delt_right = self.__exp_slv.FF_number(delt_right)
        constraint = self.__exp_slv.mkTerm(Kind.EQUAL, delt_left, delt_right)

        self.constraint_terms.append(constraint)


    def build_id_name(self, call_name):
        return f"{self.__id_name}.{call_name}"

    def deal_while(self, item, node=None):
        for iteration in range(self.config.max_loop_depth + 1):
            if not concrete_condition(
                self.check_cond(item[CBW.cond.value], node), self.__exp_slv, "loop condition"
            ):
                return
            if iteration == self.config.max_loop_depth:
                raise ResourceLimitError("Source loop iteration limit reached")
            self.encode_statement(item[CBW.stmt.value], node)

    def encode_if(self, item, node=None):
        cond = item[CBW.cond.value]
        if_case = item[CBW.if_case.value]
        else_case = item[CBW.else_case.value]


        delt_cond = as_bool(self.check_cond(cond, node), self.__exp_slv)
        if isinstance(delt_cond, bool):
            if delt_cond:
                self.encode_statement(if_case, node)
            elif else_case is not None:
                self.encode_statement(else_case, node)
        else:

            if node is None:
                root = LogicNode(node, None, self.__exp_slv)
                node = root

            trueChild = LogicNode(node, delt_cond, self.__exp_slv)
            node.setTrueChild(trueChild)
            with guarded_terms(self.computation_terms, delt_cond, self.__exp_slv):
                self.encode_statement(if_case, trueChild)

            delt_cond_not = self.__exp_slv.mkTerm(Kind.NOT, delt_cond)
            falseChild = LogicNode(node, delt_cond_not, self.__exp_slv)
            node.setFalseChild(falseChild)
            if else_case is not None:
                with guarded_terms(self.computation_terms, delt_cond_not, self.__exp_slv):
                    self.encode_statement(else_case, falseChild)

            updatedVars = node.getChildUpdatedVars()


            if len(updatedVars) == 0:
                return

            trueExps = list()
            falseExps = list()
            for callName in updatedVars:
                var = self.__variable_dic[callName]
                newSmt = var.indexing()

                trueValue = trueChild.getValue(callName)
                if trueValue is None:
                    trueValue = var.value
                trueValue = as_field(trueValue, self.__exp_slv)
                trueExps.append(self.__exp_slv.mkTerm(Kind.EQUAL, newSmt, trueValue))

                falseValue = falseChild.getValue(callName)
                if falseValue is None:
                    falseValue = var.value
                falseValue = as_field(falseValue, self.__exp_slv)
                falseExps.append(self.__exp_slv.mkTerm(Kind.EQUAL, newSmt, falseValue))

                if node.isRoot():
                    var.value = newSmt
                else:
                    node.updateVar(callName, newSmt)

            if len(updatedVars) == 1:
                trueExp = trueExps[0]
                falseExp = falseExps[0]
            else:
                trueExp = self.__exp_slv.mkTerm(Kind.AND, *trueExps)
                falseExp = self.__exp_slv.mkTerm(Kind.AND, *falseExps)

            trueCond = trueChild.getTotalCond()
            falseCond = falseChild.getTotalCond()
            self.computation_terms.append(self.__exp_slv.mkTerm(Kind.IMPLIES, trueCond, trueExp))
            self.computation_terms.append(self.__exp_slv.mkTerm(Kind.IMPLIES, falseCond, falseExp))

    def check_cond(self, stmt, node=None):
        exp = self.evaluate_expression(stmt, node)
        return exp


    block_2_smt = encode_block
    stmt_2_smt = encode_statement
    initialization_block_2_smt = encode_initialization_block
    initialization_2_smt = encode_initializations
    declaration_2_smt = encode_declaration
    substitution_2_smt = encode_assignment
    deal_uniformArray = evaluate_uniform_array
    deal_arrayInline = evaluate_array_literal
    item_2_smt = evaluate_signal_expression
    getVarStmtValue = evaluate_expression
    dealVarInfixOp = evaluate_infix
    dealVarPrefixOp = evaluate_prefix
    mkInfixTerm = encode_infix
    mkPrefixTerm = encode_prefix
    equality_2_smt = encode_constraint_equality
    deal_ifThenElse = encode_if


