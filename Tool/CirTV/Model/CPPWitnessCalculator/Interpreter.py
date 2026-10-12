from __future__ import annotations

from typing import TYPE_CHECKING, Any

from Model.Config import compare_versions
from Model.CPPWitnessCalculator.FieldOperations import FieldOperations
from Model.Types import ASTMapping
from Tools.Errors import ModelingError, ResourceLimitError, UnsupportedSyntaxError
from Tools.Logging import log_message
from Tools.Symbolic import (
    as_bool,
    concrete_condition,
    conditional_value,
    guarded_terms,
    select_value,
)

if TYPE_CHECKING:
    from Model.CPPWitnessCalculator.CPPModeler import CPPModeler
from Model.CPPWitnessCalculator.CircuitElement import CircuitElement, CPPSignal
from Model.CPPWitnessCalculator.ComponentMemory import ComponentMemory
from Model.CPPWitnessCalculator.ModelingState import ModelingState
from Model.CPPWitnessCalculator.SimulatedPointer import SimulatedPointer


class Interpreter:
    def __init__(self, modeler_context: CPPModeler):
        """
        Args:
                             a context object that contains global information... expected to be a CPPModeler instance itself,
                                from which .signalList, .constantList, .functionDict, etc. can be accessed.
        """
        self.modeler_context: CPPModeler = modeler_context
        self._param_cache = {}
        self.config = modeler_context.config
        self.field_operations = FieldOperations(self)

        self.context_functions = {

            "generate_position_array",
        }

    def run_simulation(self):
        run_func_node = self.modeler_context.functionDict["run"]
        if not run_func_node:
            log_message("error: 'run' function entry point not found.")
            return []
        initial_state = ModelingState(is_function_root=True, name="run")
        body = self._find_node_by_type(run_func_node, "compound_statement")


        self.execute_node(body, initial_state)

    def execute_node(self, node: ASTMapping, state: ModelingState, if_log: bool = False) -> None:
        """General dispatcher: Calls the corresponding execute_ method to handle statements based on node type."""
        if not node or not node.get("is_named", True):
            return

        node_type = node.get("type")


        if node_type == "compound_statement":
            if if_log:
                log_message("DEBUG: go compound_statement")
            self.execute_compound_statement(node, state, if_log)
        elif node_type == "expression_statement":
            if if_log:
                log_message("DEBUG: go expression_statement")
            self.execute_expression_statement(node, state)
        elif node_type == "declaration":
            if if_log:
                log_message("DEBUG: go declaration")
            self.execute_declaration(node, state, if_log)
        elif node_type == "for_statement":
            if if_log:
                log_message("DEBUG: go for_statement")
            self.execute_for_statement(node, state)
        elif node_type == "while_statement":
            if if_log:
                log_message("DEBUG: go while_statement")
            self.execute_while_statement(node, state)
        elif node_type == "if_statement":
            if if_log:
                log_message("DEBUG: go if_statement")
            self.execute_if_statement(node, state, if_log)
        elif node_type == "return_statement":
            if if_log:
                log_message("DEBUG: go return_statement")
            self.execute_return_statement(node, state)
        elif node_type == "ERROR":
            raise ModelingError(f"Invalid C++ syntax: {node.get('text')}")
        elif node_type == "comment":
            pass
        else:
            raise NotImplementedError(f"Statement type '{node_type}' is not implemented.")

    def evaluate_expression(self, node: ASTMapping, state: ModelingState, if_log: bool = False):
        """Calculate dispatcher: Calls the corresponding evaluate_ method to handle expressions based on node type."""
        if not node:
            return None
        node_type = node.get("type")

        result = None

        if node_type == "assignment_expression":
            if if_log:
                log_message("DEBUG: go assignment_expression")
            result = self.evaluate_assignment(node, state, if_log)
        elif node_type == "binary_expression":
            if if_log:
                log_message("DEBUG: go binary_expression")
            result = self.evaluate_binary_expression(node, state, if_log)
        elif node_type == "unary_expression":
            if if_log:
                log_message("DEBUG: go unary_expression")
            result = self.evaluate_unary_expression(node, state, if_log)
        elif node_type == "update_expression":
            if if_log:
                log_message("DEBUG: go update_expression")
            result = self.evaluate_update_expression(node, state, if_log)
        elif node_type == "call_expression":
            if if_log:
                log_message("DEBUG: go call_expression")
            result = self.evaluate_function_call(node, state, if_log)
        elif node_type == "field_expression":
            if if_log:
                log_message("DEBUG: go field_expression")
            result = self.evaluate_field_expression(node, state, if_log)
        elif node_type == "subscript_expression":
            if if_log:
                log_message("DEBUG: go subscript_expression")
            result = self.evaluate_subscript_expression(node, state, if_log)
        elif node_type == "new_expression":
            if if_log:
                log_message("DEBUG: go new_expression")
            result = self.evaluate_new_expression(node, state, if_log)
        elif node_type == "pointer_expression":
            if if_log:
                log_message("DEBUG: go pointer_expression")
            result = self.evaluate_pointer_expression(node, state, if_log)
        elif node_type in ("parenthesized_expression", "condition_clause"):
            if if_log:
                log_message("DEBUG: go parenthesized_expression")

            result = self.evaluate_expression(node["children"][1], state, if_log)

        elif node_type == "conditional_expression":
            if if_log:
                log_message("DEBUG: go conditional_expression")
            result = self.evaluate_conditional_expression(node, state, if_log)
        elif node_type == "initializer_list":
            if if_log:
                log_message("DEBUG: go initializer_list")
            result = self.evaluate_initializer_list(node, state, if_log)


        elif node_type == "identifier":
            if if_log:
                log_message("DEBUG: go identifier")
            result = self.evaluate_identifier(node, state, if_log)
        elif node_type == "qualified_identifier":
            if if_log:
                log_message("DEBUG: go qualified_identifier")


            result = node.get("text")
        elif node_type == "number_literal":
            if if_log:
                log_message("DEBUG: go number_literal")
            result = int(node.get("text"))
        elif node_type == "string_literal":
            if if_log:
                log_message("DEBUG: go string_literal")

            result = node.get("text").strip('"')

        elif node_type == "delete_expression":
            if if_log:
                log_message("DEBUG: go delete_expression")
            result = None
        elif node_type == "null":
            if if_log:
                log_message("DEBUG: go null")
            result = None
        else:
            raise Exception(f"Unknown node type: {node_type}")

        return result

    def execute_compound_statement(
        self, node: ASTMapping, state: ModelingState, if_log: bool = False
    ):
        """
        { statement1; statement2; ... }
        """


        for i, child in enumerate(node["children"]):
            if not child.get("is_named"):
                continue

            self.execute_node(child, state, if_log)


    def execute_expression_statement(
        self, node: ASTMapping, state: ModelingState, if_log: bool = False
    ):
        """expr;"""
        children = node["children"]
        for child in children:
            if child["is_named"]:
                self.evaluate_expression(child, state, if_log)

    def execute_declaration(self, node: ASTMapping, state: ModelingState, if_log: bool = False):
        """
        process variable or array declarations, with improved support for pointers and complex declarations.

        options:
        - simple variable initialization: `uint myVar = value;`
        - pointer variable initialization: `FrElement* ptr = &signalValues[0];`
        - array declaration: `FrElement expaux[2];`
        - declaration without initialization: `uint myVar;`
        """


        declarator = next(
            (
                c
                for c in node.get("children", [])
                if c.get("is_named") and c.get("type").endswith("declarator")
            ),
            None,
        )

        if not declarator:
            declarator = next(
                (c for c in node.get("children", []) if c.get("type") == "identifier"), None
            )
            return

        declarator_type = declarator.get("type")
        var_name = None
        initial_value = None

        if declarator_type == "init_declarator":

            lhs_declarator = declarator["children"][0]
            rhs_node = declarator["children"][2]

            var_name = self._get_var_name_from_declarator(lhs_declarator)
            initial_value = self.evaluate_expression(rhs_node, state)

        elif declarator_type == "array_declarator":

            var_name = self._get_var_name_from_declarator(declarator)
            size_node = declarator["children"][2]

            array_size = int(size_node.get("text"))

            initial_value = [0] * array_size

        elif declarator_type in ["identifier", "pointer_declarator"]:

            var_name = self._get_var_name_from_declarator(declarator)
            initial_value = None

        else:
            raise NotImplementedError(f"unsupported type: '{declarator_type}'")


        if var_name:
            if var_name == "expaux":
                state.set_expaux(initial_value)
            elif var_name == "lvar":
                state.set_lvar(initial_value)
            else:
                state.define_local_var(var_name, initial_value)

        if if_log:
            log_message(
                f"DEBUG: go declaration, var_name: {var_name}, initial_value: {initial_value}"
            )

    def execute_for_statement(self, node: ASTMapping, state: ModelingState, if_log: bool = False):
        """
        for (initializer; condition; update) { body }
        """
        children = [c for c in node.get("children", []) if c.get("is_named")]
        init_node, cond_node, update_node, body_node = children


        self.execute_node(init_node, state)

        for iteration in range(self.config.max_loop_depth + 1):
            condition = self.evaluate_expression(cond_node, state)
            if not concrete_condition(
                condition, self.modeler_context.solver, "C++ for-loop condition"
            ):
                return
            if iteration == self.config.max_loop_depth:
                raise ResourceLimitError("C++ for-loop iteration limit reached")
            self.execute_node(body_node, state)
            self.evaluate_expression(update_node, state)

    def execute_while_statement(self, node: ASTMapping, state: ModelingState):
        """
        while (condition) { body }
        """

        named_children = [c for c in node.get("children", []) if c.get("is_named")]
        if len(named_children) < 2:
            raise ValueError(f"Invalid while_statement structure: {named_children}")

        condition_clause_node = named_children[0]
        body_node = named_children[1]

        condition_expression_node = condition_clause_node["children"][1]

        for iteration in range(self.config.max_loop_depth + 1):
            condition = self.evaluate_expression(condition_expression_node, state, False)
            if not concrete_condition(
                condition, self.modeler_context.solver, "C++ while-loop condition"
            ):
                return
            if iteration == self.config.max_loop_depth:
                raise ResourceLimitError("C++ while-loop iteration limit reached")
            self.execute_node(body_node, state, False)

    def execute_if_statement(self, node: ASTMapping, state: ModelingState, if_log: bool = False):

        condition = node.get("fields", {}).get("condition")
        yes = node.get("fields", {}).get("consequence")
        alternative = node.get("fields", {}).get("alternative")
        if condition is None or yes is None:
            raise ModelingError("Missing C++ if condition/consequence")
        no = alternative
        if no is not None and no["type"] == "else_clause":
            no = next(
                (n for n in no["children"] if n.get("is_named") and n["type"] != "comment"), None
            )
        cond = as_bool(
            self.evaluate_expression(condition, state, if_log), self.modeler_context.solver
        )
        if isinstance(cond, bool):
            self.execute_node(yes if cond else no, state, if_log)
            return
        solver = self.modeler_context.solver
        neg = solver.mkBool_Not(cond)
        branches = []
        for arm, guard in [(yes, cond), (no, neg)]:
            child = state.fork(name="conditional_branch")
            returned = False
            value = None
            with guarded_terms(self.modeler_context.cppTerms, guard, solver):
                try:
                    self.execute_node(arm, child, if_log)
                except ReturnException as ret:
                    returned, value = True, ret.value
            branches.append((child, returned, value))
        a, b = branches
        if a[1] != b[1]:
            raise UnsupportedSyntaxError("Symbolic C++ branch with a one-sided return")
        self._merge_if_else_states(a[0], b[0], state, cond, neg)
        if a[1]:
            if a[2] is None and b[2] is None:
                raise ReturnException(None)
            raise ReturnException(select_value(cond, a[2], b[2], solver))


    def _merge_if_else_states(self, if_s, else_s, father, if_cond, else_cond):
        if not self.config.allow_undefined_branches:
            if if_s.assigned_signals != else_s.assigned_signals:
                raise SyntaxError("Assignment for in If-Then-Else will leads to undefined behavior")
            father.assigned_signals = set(if_s.assigned_signals)
        else:
            father.assigned_signals = set(if_s.assigned_signals) | set(
                else_s.assigned_signals
            )

        merged_lvar = self._merge_array(if_s.get_lvar(), else_s.get_lvar(), if_cond, else_cond)
        father.set_lvar(merged_lvar, is_merging=True)
        merged_expaux = self._merge_array(
            if_s.get_expaux(), else_s.get_expaux(), if_cond, else_cond
        )
        father.set_expaux(merged_expaux, is_merging=True)


        all_written_locations = set(if_s.deferred_writes.keys()) | set(
            else_s.deferred_writes.keys()
        )

        NO_WRITE = object()

        for container_name, key in all_written_locations:

            local_if, local_else = (
                if_s.owns_local_var(container_name),
                else_s.owns_local_var(container_name),
            )
            if local_if or local_else:
                if (
                    local_if and not local_else and (container_name, key) in else_s.deferred_writes
                ) or (
                    local_else and not local_if and (container_name, key) in if_s.deferred_writes
                ):
                    raise UnsupportedSyntaxError("Ambiguous shadowed branch memory")
                continue

            container = None
            if container_name == "signalValues":
                container = self.modeler_context.signalList
            elif container_name == "componentMemory":
                container = self.modeler_context.componentMemory
            elif container_name == "circuitConstants":
                container = self.modeler_context.circuitConstants
            else:
                try:
                    container = father.get_local_var(container_name)
                except KeyError:
                    raise KeyError(f"container {container_name} can't be found in current field")

            original_item = container[key]


            val_if = if_s.deferred_writes.get((container_name, key), NO_WRITE)
            val_else = else_s.deferred_writes.get((container_name, key), NO_WRITE)

            if val_if is NO_WRITE and val_else is NO_WRITE:
                continue


            final_val_if = None
            final_val_else = None
            is_originally_assigned = not (
                isinstance(original_item, CPPSignal) and not original_item.is_assigned()
            )

            if val_if is not NO_WRITE and val_else is not NO_WRITE:
                final_val_if = val_if
                final_val_else = val_else

            elif val_if is NO_WRITE:
                final_val_else = val_else
                if is_originally_assigned:
                    final_val_if = self.get_value_from_ref(original_item, father)
                else:
                    if self.config.allow_undefined_branches:
                        final_val_if = 0
                    else:
                        raise ValueError(
                            f"if branch has no written value, but the original item {original_item} is not assigned."
                        )

            elif val_else is NO_WRITE:
                final_val_if = val_if
                if is_originally_assigned:
                    final_val_else = self.get_value_from_ref(original_item, father)
                else:
                    if self.config.allow_undefined_branches:
                        final_val_else = 0
                    else:
                        raise ValueError(
                            f"else branch has no written value, but the original item {original_item} is not assigned."
                        )


            merged_value, term = self.modeler_context.solver.mergeIfElseValue(
                final_val_if, final_val_else, if_cond, else_cond
            )
            if term:
                self.modeler_context.add_term(term)


            self.field_operations.write_pointer(
                SimulatedPointer(container, key, container_name), merged_value, father
            )

    def _merge_array(self, arrayA, arrayB, if_cond, else_cond):
        if arrayA is None and arrayB is None:
            return None
        if arrayA is None or arrayB is None:
            raise UnsupportedSyntaxError("Array exists in only one branch")
        if len(arrayA) != len(arrayB):
            raise TypeError("can not merge two array with different length!")

        def same_obj_or_value(x, y):

            if isinstance(x, (int, float, str, bool, tuple)):
                return x == y
            else:
                return x is y

        outcome = list()
        for i in range(len(arrayA)):
            a = arrayA[i]
            b = arrayB[i]
            if same_obj_or_value(a, b):
                outcome.append(a)
            else:
                result, term = self.modeler_context.solver.mergeIfElseValue(
                    a, b, if_cond, else_cond
                )
                outcome.append(result)
                self.modeler_context.add_term(term)
        return outcome

    def _execute_generate_position_array(self, arg_values: list, state: ModelingState) -> str:
        if len(arg_values) != 3:
            raise TypeError("generate_position_array expects 3 arguments.")

        linear_index = self.get_value_from_ref(arg_values[2], state)

        if not isinstance(linear_index, int):
            raise TypeError(
                f"The index for generate_position_array must be a concrete integer, not {type(linear_index)}"
            )

        return f"[{linear_index}]"

    def _execute_function_body(
        self, func_def_node: ASTMapping, arg_map: dict, caller_state: ModelingState
    ):
        """
        general dispatcher for function execution
        """
        func_name = func_def_node["children"][1]["children"][0]["text"]
        function_state = caller_state.fork(is_function_root=True, arg_map=arg_map, name=func_name)

        body_node = self._find_node_by_type(func_def_node, "compound_statement")
        if not body_node:
            raise ValueError(f"Function {func_name} has no body.")
        try:
            if func_name.endswith("_create"):

                self._execute_create_function(body_node, function_state)
            elif func_name.endswith("_run"):
                self._execute_run_function(body_node, function_state)
            else:
                self._execute_plain_function(body_node, function_state)
        except ReturnException as e:
            return e.value

    def _execute_create_function(self, body_node: ASTMapping, state: ModelingState):
        children = body_node["children"]

        templateId = self.evaluate_expression(children[1]["children"][0]["children"][2], state)
        templateName = self.evaluate_expression(children[2]["children"][0]["children"][2], state)
        signalStart = state.get_local_var("soffset")
        inputCounter = self.evaluate_expression(children[4]["children"][0]["children"][2], state)
        componentName = state.get_local_var("componentName")
        idFather = state.get_local_var("componentFather")
        subcomponents = self.evaluate_expression(children[7]["children"][0]["children"][2], state)

        coffset = state.get_local_var("coffset")

        new_component = ComponentMemory(
            templateId,
            templateName,
            signalStart,
            inputCounter,
            componentName,
            idFather,
            subcomponents,
        )
        self.modeler_context.componentMemory[coffset] = new_component


        if state.get_father().name == "run" and self.config.old_version():
            return

        named_children = [c for c in children if c.get("is_named")]

        if len(named_children) > 7:
            next_statement_node = named_children[7]

            if next_statement_node.get("type") == "expression_statement":
                call_expr_node = self._find_node_by_type(next_statement_node, "call_expression")

                if call_expr_node:
                    func_name_node = call_expr_node["children"][0]
                    if func_name_node.get("type") == "identifier" and func_name_node.get(
                        "text"
                    ).endswith("_run"):
                        self.execute_node(next_statement_node, state)

    def _execute_run_function(self, body_node: ASTMapping, state: ModelingState):
        for node in body_node.get("children", []):
            if node.get("type") == "declaration":
                self.execute_declaration(node, state)

        ctx_index = state.get_local_var("ctx_index")
        componentMemory = self.modeler_context.componentMemory[ctx_index]
        state.define_local_var("mySignalStart", componentMemory.signalStart)
        state.define_local_var("myTemplateName", componentMemory.templateName)
        state.define_local_var("myComponentName", componentMemory.componentName)
        state.define_local_var("myFather", componentMemory.idFather)
        state.define_local_var("myId", ctx_index)
        state.define_local_var("mySubcomponents", componentMemory.subcomponents)

        if not self.config.old_version():
            try:
                state.get_local_var("cmp_index_ref_load")
            except KeyError:
                state.define_local_var("cmp_index_ref_load", -1)

        for node in body_node.get("children", []):
            if not node.get("is_named") or node.get("type") == "declaration":
                continue
            is_component_instantiation = False


            if self.config.old_version() and node.get("type") == "for_statement":
                call_expr = self._find_nodes_by_type_recursive(node, "call_expression")
                if call_expr and call_expr[0]["children"][0]["text"].endswith("_create"):
                    is_component_instantiation = True


            elif not self.config.old_version() and node.get("type") == "compound_statement":
                expr_stmt = self._find_node_by_type(node, "expression_statement")
                if expr_stmt:
                    call_expr = self._find_node_by_type(expr_stmt, "call_expression")
                    if call_expr and call_expr["children"][0]["text"].endswith("_create"):
                        is_component_instantiation = True

            if is_component_instantiation:
                self.execute_node(node, state)
            else:
                self.execute_node(node, state)

    def _execute_plain_function(self, body_node: ASTMapping, state: ModelingState):
        statements = [
            node for node in body_node.get("children", []) if node.get("is_named")
        ]
        outcome = self._execute_plain_sequence(statements, state)
        if outcome.returned:
            raise ReturnException(outcome.value)

    @staticmethod
    def _plain_arm_statements(node):
        if node is None:
            return []
        if node.get("type") == "compound_statement":
            return [
                child for child in node.get("children", []) if child.get("is_named")
            ]
        return [node]

    def _execute_plain_sequence(self, statements, state):
        """Execute a generated helper without growing the Python stack per statement."""
        pending = list(statements)
        index = 0
        while index < len(pending):
            node = pending[index]
            index += 1
            node_type = node.get("type")
            if node_type == "compound_statement":
                nested = self._plain_arm_statements(node)
                pending[index:index] = nested
                continue
            if node_type == "if_statement":
                return self._execute_plain_if(node, state, pending[index:])
            if node_type == "return_statement":
                try:
                    self.execute_return_statement(node, state)
                except ReturnException as returned:
                    return CPPPathOutcome(state, returned=True, value=returned.value)

            try:
                self.execute_node(node, state)
            except ReturnException as returned:
                return CPPPathOutcome(state, returned=True, value=returned.value)
        return CPPPathOutcome(state)

    def _execute_plain_if(self, node, state, remaining):
        condition = node.get("fields", {}).get("condition")
        yes = node.get("fields", {}).get("consequence")
        alternative = node.get("fields", {}).get("alternative")
        if condition is None or yes is None:
            raise ModelingError("Missing C++ if condition/consequence")
        no = alternative
        if no is not None and no["type"] == "else_clause":
            no = next(
                (
                    child
                    for child in no["children"]
                    if child.get("is_named") and child["type"] != "comment"
                ),
                None,
            )

        cond = as_bool(
            self.evaluate_expression(condition, state, False), self.modeler_context.solver
        )
        if isinstance(cond, bool):
            arm = yes if cond else no
            return self._execute_plain_sequence(
                self._plain_arm_statements(arm) + remaining, state
            )

        solver = self.modeler_context.solver
        neg = solver.mkBool_Not(cond)
        outcomes = []
        for arm, guard in ((yes, cond), (no, neg)):
            child = state.fork(name="plain_function_branch")
            with guarded_terms(self.modeler_context.cppTerms, guard, solver):
                outcome = self._execute_plain_sequence(
                    self._plain_arm_statements(arm) + remaining, child
                )
            outcomes.append(outcome)

        yes_outcome, no_outcome = outcomes
        if yes_outcome.returned != no_outcome.returned:
            raise UnsupportedSyntaxError(
                "Symbolic C++ function returns on only some complete paths"
            )
        self._merge_if_else_states(
            yes_outcome.state, no_outcome.state, state, cond, neg
        )
        if not yes_outcome.returned:
            return CPPPathOutcome(state)
        if yes_outcome.value is None and no_outcome.value is None:
            value = None
        elif yes_outcome.value is None or no_outcome.value is None:
            raise UnsupportedSyntaxError("C++ branch return values have different shapes")
        else:
            value = select_value(cond, yes_outcome.value, no_outcome.value, solver)
        return CPPPathOutcome(state, returned=True, value=value)

    def _execute_printf(self, func_name: str, arg_values: list, state: ModelingState) -> None:
        """
        printf
        """

        return None

    def _execute_std_min(self, arg_values: list, state: ModelingState):
        if len(arg_values) != 2:
            raise ValueError(f"std::min expects 2 arguments, but got {len(arg_values)}.")

        val_a = self.get_value_from_ref(arg_values[0], state)
        val_b = self.get_value_from_ref(arg_values[1], state)

        if isinstance(val_a, int) and isinstance(val_b, int):
            return min(val_a, val_b)

        term_a = self.modeler_context.solver.FF_number(val_a) if isinstance(val_a, int) else val_a
        term_b = self.modeler_context.solver.FF_number(val_b) if isinstance(val_b, int) else val_b

        condition = self.modeler_context.solver.mkFFTerm_Gt(term_b, term_a)


        min_term = self.modeler_context.solver.mkTerm(
            self.modeler_context.solver.ITE, condition, term_a, term_b
        )

        return min_term

    def _stateful_write(
        self,
        dest_ref: Any,
        value: Any,
        state: ModelingState,
        func_name_for_error: str = "operation",
    ):
        if not isinstance(dest_ref, SimulatedPointer):
            raise TypeError(
                f"Destination for {func_name_for_error} must be a pointer, but got {type(dest_ref)}."
            )
        dest_ref.set_value(value, state)

    def execute_return_statement(self, node: ASTMapping, state: ModelingState):
        """
        handle return statement. Calculate the return value (if any) and raise ReturnException to interrupt the flow.s
        """
        return_value = None


        named_children = [c for c in node.get("children", []) if c.get("is_named")]

        if named_children:
            return_value_node = named_children[0]
            return_value = self.evaluate_expression(return_value_node, state)

        raise ReturnException(return_value)

    def evaluate_assignment(
        self, node: ASTMapping, state: ModelingState, if_log: bool = False
    ) -> Any:
        """lhs op rhs"""
        lhs_node = node["children"][0]
        operator = node["children"][1].get("type")
        rhs_node = node["children"][2]

        rhs_value = self.evaluate_expression(rhs_node, state, if_log)

        new_value = None

        if operator == "=":
            new_value = rhs_value
        else:
            lhs_current_value = self.evaluate_expression(lhs_node, state, if_log)

            if operator == "+=":
                new_value = lhs_current_value + rhs_value
            elif operator == "-=":
                new_value = lhs_current_value - rhs_value
            elif operator == "*=":
                new_value = lhs_current_value * rhs_value
            elif operator == "/=":
                new_value = lhs_current_value / rhs_value
            elif operator == "%=":
                new_value = lhs_current_value % rhs_value
            else:
                raise NotImplementedError(f"Unsupported assignment operator: '{operator}'")
        if if_log:
            log_message(f"DEBUG: assign {lhs_node.get('text')} {operator} {rhs_value}")
        self._assign_to_lhs(lhs_node, new_value, state)

        return new_value

    def evaluate_binary_expression(
        self, node: ASTMapping, state: ModelingState, if_log: bool = False
    ) -> Any:
        """left op right"""
        left_node = node["children"][0]
        op_text = node["children"][1].get("text")
        right_node = node["children"][2]

        left_value = self.evaluate_expression(left_node, state, if_log)

        if op_text == "<<":


            if left_value in (
                "std::cout",
                "std::cerr",
                "std::clog",
                "std::endl",
                "__ostream_chain__",
            ):
                return "__ostream_chain__"
            if isinstance(left_value, str) and left_value.startswith("std::"):
                return "__ostream_chain__"

        right_value = self.evaluate_expression(right_node, state, if_log)

        if if_log:
            log_message(f"DEBUG: binary {op_text} {left_value} {right_value}")

        if op_text == "+":
            return left_value + right_value
        elif op_text == "-":
            return left_value - right_value
        elif op_text == "*":
            return left_value * right_value
        elif op_text == "/":
            return left_value // right_value
        elif op_text == "<":
            return left_value < right_value
        elif op_text == "<<":
            if left_value == "__ostream_chain__":
                return "__ostream_chain__"
            return left_value << right_value
        elif op_text == ">":
            return left_value > right_value
        elif op_text == "==":
            return left_value == right_value
        elif op_text == "!=":
            return left_value != right_value
        else:
            raise NotImplementedError(f"Unsupported binary operator: '{op_text}'")

    def evaluate_unary_expression(
        self, node: ASTMapping, state: ModelingState, if_log: bool = False
    ) -> Any:
        """
        Unary expression: op operand (e.g., !condition, -value).
        """
        if not node or node.get("type") != "unary_expression":
            return None

        children = node.get("children", [])
        if len(children) < 2:
            raise ValueError("Invalid unary_expression structure: missing children nodes")

        operator_node = children[0]
        operand_node = children[1]

        op_text = operator_node.get("text")

        operand_value = self.evaluate_expression(operand_node, state, if_log)

        result = None

        if op_text == "!":
            cond = as_bool(operand_value, self.modeler_context.solver)
            result = (
                not cond if isinstance(cond, bool) else self.modeler_context.solver.mkBool_Not(cond)
            )

        elif op_text == "-":
            result = -operand_value

        elif op_text == "+":
            result = +operand_value

        else:
            raise NotImplementedError(f"Unsupported unary operator: '{op_text}'")
        if if_log:
            log_message(f"DEBUG: unary {op_text} {operand_value} = {result}")

        return result

    def evaluate_conditional_expression(
        self, node: ASTMapping, state: ModelingState, if_log: bool = False
    ) -> Any:
        """condition ? true_expr : false_expr"""
        condition_node = node["children"][0]
        true_expr_node = node["children"][2]
        false_expr_node = node["children"][4]

        condition_value = self.evaluate_expression(condition_node, state)
        return conditional_value(
            condition_value,
            lambda: self.evaluate_expression(true_expr_node, state),
            lambda: self.evaluate_expression(false_expr_node, state),
            self.modeler_context.cppTerms,
            self.modeler_context.solver,
        )

    def evaluate_update_expression(
        self, node: ASTMapping, state: ModelingState, if_log: bool = False
    ) -> Any:
        """i++ or ++i"""
        var_node = (
            node["children"][0]
            if node["children"][0].get("type") == "identifier"
            else node["children"][1]
        )
        op_node = (
            node["children"][1]
            if node["children"][0].get("type") == "identifier"
            else node["children"][0]
        )

        var_name = var_node.get("text")

        current_value = state.get_local_var(var_name)
        if current_value is None:
            raise NameError(f"Variable '{var_name}' is not defined")

        new_value = current_value + 1 if op_node.get("type") == "++" else current_value - 1

        state.update_local_var_or_circuitElement(var_name, new_value)
        if if_log:
            log_message(f"DEBUG: update {var_name} from {current_value} to {new_value}")
        if node["children"][0].get("type") == "identifier":
            return current_value
        else:
            return new_value

    def evaluate_function_call(
        self, node: ASTMapping, state: ModelingState, if_log: bool = False
    ) -> Any:
        func_expr_node = node["children"][0]

        while func_expr_node.get("type") == "parenthesized_expression":
            inner_node = next(
                (c for c in func_expr_node.get("children", []) if c.get("is_named")), None
            )
            if inner_node:
                func_expr_node = inner_node
            else:
                raise ValueError("Invalid parenthesized_expression in function call")

        func_expr_type = func_expr_node.get("type")
        func_name = None

        if func_expr_type == "identifier":
            func_name = func_expr_node.get("text")

        elif func_expr_type == "qualified_identifier":
            func_name = func_expr_node.get("text")

        elif func_expr_type == "field_expression":
            children = [c for c in func_expr_node.get("children", []) if c.get("is_named")]
            base_node = children[0]
            field_node = children[-1]

            if base_node.get("text") == "ctx" and field_node.get("text") in self.context_functions:
                func_name = field_node.get("text")
            else:
                raise NotImplementedError(
                    f"unsupported method call on object '{base_node.get('text')}' for method '{field_node.get('text')}'"
                )

        elif func_expr_type == "pointer_expression":
            evaluated_func = self.evaluate_expression(func_expr_node, state)
            if isinstance(evaluated_func, str):
                func_name = evaluated_func
            else:
                raise TypeError(
                    f"expected function name string from pointer_expression, but got {type(evaluated_func)}"
                )

        else:
            raise NotImplementedError(
                f"Unsupported function call expression type: {func_expr_type}"
            )

        arg_list_node = node["children"][1]
        arg_values = []
        for arg in arg_list_node.get("children", []):
            if arg.get("is_named"):
                value = self.evaluate_expression(arg, state)
                if (
                    func_name in self.modeler_context.functionDict
                    and arg.get("type") == "identifier"
                    and isinstance(value, list)
                ):

                    name = arg.get("text")
                    value = [
                        written if found else item
                        for i, item in enumerate(value)
                        for found, written in [state.get_written_value(name, i)]
                    ]
                arg_values.append(value)
        if if_log:
            log_message(f"DEBUG: call {func_name} with args {arg_values}")
        if func_name == "printf":
            self._execute_printf(func_name, arg_values, state)
        elif func_name.startswith("std::"):
            if func_name.endswith("min"):
                return self._execute_std_min(arg_values, state)
        elif func_name == "release_memory_component":
            pass
        elif func_name.startswith("Fr_"):
            if (
                func_name == "Fr_toInt"
                and compare_versions(self.config.compiler_version, "2.1.1") < 0
            ):
                raise Exception("call buggy assembly function Fr_toInt !!")
            return self.field_operations.execute(func_name, arg_values, state)
        elif func_name.endswith("assert"):
            pass


        elif func_name == "generate_position_array":
            return self._execute_generate_position_array(arg_values, state)
        else:

            return self._execute_circom_func(func_name, arg_values, state)

    def evaluate_field_expression(
        self, node: ASTMapping, state: ModelingState, if_log: bool = False
    ) -> Any:

        children = node.get("children", [])
        base_object_node = children[0]
        operator_node = children[1]
        field_name_node = children[2]

        operator_text = operator_node.get("text")
        field_name = field_name_node.get("text")

        base_name = base_object_node.get("text")
        if base_name == "ctx":
            if field_name == "signalValues":
                return self.modeler_context.signalList
            if field_name == "componentMemory":
                return self.modeler_context.componentMemory
            if field_name == "circuitConstants":
                return self.modeler_context.circuitConstants
            if field_name == "listOfTemplateMessages":
                return self.modeler_context.listOfTemplateMessages
            if field_name == "functionTable":
                return self.modeler_context.functionTable
            if field_name == "templateInsId2IOSignalInfo":
                return self.modeler_context.templateInsId2IOSignalInfo

        base_object = self.evaluate_expression(base_object_node, state)

        if base_object is None:
            base_object_text = base_object_node.get(
                "text", f"[complex_expression_of_type_{base_object_node.get('type')}]"
            )
            raise AttributeError(
                f"run-time error: trying to access field '{field_name}' of base object '{base_object_text}' which is None. "
                "possibly due to uninitialized variable or null pointer dereference."
            )

        target_object = None
        if operator_text == "->":
            if not isinstance(base_object, SimulatedPointer):
                raise TypeError(
                    f"syntax error: trying to access field of non-pointer type '{type(base_object).__name__}' "
                )
            target_object = base_object.get_value(state)
            if target_object is None:
                raise AttributeError(
                    f"runtime error: trying to access field '{field_name}' through a null pointer."
                )

        elif operator_text == ".":
            if isinstance(base_object, SimulatedPointer):
                raise TypeError(
                    "syntax error: try to access field of pointer with '.', "
                    "please use '->' instead."
                )
            target_object = base_object

        else:
            raise NotImplementedError(f"unsupported field access operator: '{operator_text}'")

        try:
            return getattr(target_object, field_name)
        except AttributeError:
            if isinstance(target_object, dict):
                if field_name in target_object:
                    return target_object[field_name]
                else:
                    raise KeyError(f"no such key '{field_name}' in dict.")

            base_object_text = base_object_node.get("text", f"[type_{type(base_object).__name__}]")
            raise AttributeError(
                f"object of type '{type(target_object).__name__}' has no attribute '{field_name}'"
            )

    def evaluate_subscript_expression(
        self, node: ASTMapping, state: ModelingState, if_log: bool = False
    ) -> Any:
        """
        array[index]
        """
        if not node or node.get("type") != "subscript_expression":
            return None

        children = node.get("children", [])
        if len(children) < 2:
            raise ValueError("Invalid subscript_expression structure: insufficient children")

        array_node = children[0]
        subscript_arg_list = children[1]

        if subscript_arg_list.get("type") != "subscript_argument_list":
            raise ValueError(
                "Invalid subscript_expression structure: missing subscript_argument_list"
            )

        index_node = subscript_arg_list["children"][1]

        array_object = self.evaluate_expression(array_node, state)
        index_value = self.evaluate_expression(index_node, state)

        if array_object is None:
            raise NameError(
                f"Attempted subscript access on undefined array '{array_node.get('text')}'"
            )

        try:

            return array_object[index_value]
        except IndexError:
            log_message(
                f"Runtime Error: Array index out of bounds! Accessing index {index_value}, but array size is {len(array_object)}"
            )
            raise
        except TypeError:
            log_message(f"Runtime Error: Object '{array_object}' does not support subscript access")
            raise

    def evaluate_new_expression(
        self, node: ASTMapping, state: ModelingState, if_log: bool = False
    ) -> list[Any]:
        declarator_node = self._find_node_by_type(node, "new_declarator")
        initializer_list_node = self._find_node_by_type(node, "initializer_list")

        if not declarator_node:
            raise NotImplementedError("Only array types are supported in `new` expressions.")


        size_node = declarator_node["children"][1]

        array_size = self.evaluate_expression(size_node, state)

        if initializer_list_node:
            init_values_nodes = [
                child
                for child in initializer_list_node.get("children", [])
                if child.get("is_named")
            ]

            initial_values = [
                self.evaluate_expression(val_node, state) for val_node in init_values_nodes
            ]

            if len(initial_values) > array_size:
                raise ValueError(
                    f"new expression initializer list size ({len(initial_values)}) "
                    f"exceeds the specified array size ({array_size})."
                )

            padding = [0] * (array_size - len(initial_values))
            return initial_values + padding

        else:
            return [0] * array_size

    def evaluate_initializer_list(
        self, node: ASTMapping, state: ModelingState, if_log: bool = False
    ) -> list[Any]:
        if not node or node.get("type") != "initializer_list":
            return None

        init_values_nodes = [child for child in node.get("children", []) if child.get("is_named")]

        initial_values = [
            self.evaluate_expression(val_node, state) for val_node in init_values_nodes
        ]
        return initial_values

    def _find_node_by_type(self, start_node: ASTMapping, target_type: str) -> ASTMapping | None:
        if not start_node:
            return None
        for child in start_node.get("children", []):
            if child.get("type") == target_type:
                return child
        return None

    def evaluate_pointer_expression(
        self, node: ASTMapping, state: ModelingState, if_log: bool = False
    ):

        operator_node = node["children"][0]
        operand_node = node["children"][1]
        op_text = operator_node.get("text")

        if op_text == "&":
            while operand_node.get("type") == "parenthesized_expression":
                if len(operand_node.get("children", [])) > 1:
                    operand_node = operand_node["children"][1]
                else:
                    raise ValueError(
                        "Malformed parenthesized_expression encountered while taking address."
                    )

            operand_type = operand_node.get("type")

            if operand_type == "subscript_expression":

                array_node = operand_node["children"][0]
                index_node = operand_node["children"][1]["children"][1]

                container = self.evaluate_expression(array_node, state)
                key = self.evaluate_expression(index_node, state)
                return SimulatedPointer(container, key, array_node["text"])

            elif operand_type == "field_expression":

                base_object_node = operand_node["children"][0]
                field_name = operand_node["children"][-1].get("text")

                container = self.evaluate_expression(base_object_node, state)
                key = field_name
                return SimulatedPointer(container, key)

            elif operand_type == "identifier":

                var_name = operand_node.get("text")
                container = state.get_local_vars()
                key = var_name
                return SimulatedPointer(container, key)
            else:
                raise NotImplementedError(
                    f"unsupported operand type '{operand_type}' for '&' operator in pointer_expression"
                )

        elif op_text == "*":
            pointer_object = self.evaluate_expression(operand_node, state)

            if isinstance(pointer_object, str):
                return pointer_object
            if not isinstance(pointer_object, SimulatedPointer):
                raise TypeError(
                    f"unary '*' operator requires a SimulatedPointer, got {type(pointer_object).__name__}"
                )

            return pointer_object.get_value(state)

        else:
            raise NotImplementedError(f"unsupported operator '{op_text}' in pointer_expression")

    def evaluate_identifier(
        self, node: ASTMapping, state: ModelingState, if_log: bool = False
    ) -> Any:
        """myVariable"""
        var_name = node["text"]
        if if_log:
            log_message(f"DEBUG: identifier {var_name}")

        if var_name == "ctx":
            return self.modeler_context
        elif var_name == "circuitConstants":
            return self.modeler_context.circuitConstants
        elif var_name == "signalValues":
            return self.modeler_context.signalList
        elif var_name == "_functionTable":
            return self.modeler_context.functionTable

        try:
            if var_name == "cur_def" and if_log:
                value = state.get_local_var(var_name)
                log_message("\n---[ DEBUGGER: Inspecting 'cur_def' ]---")
                log_message(f"  - Variable Name: {var_name}")
                log_message(f"  - Raw Value (in state): {value}")
                log_message(f"  - Value Type: {type(value)}")

                if isinstance(value, SimulatedPointer):
                    try:
                        pointed_to_object = value.get_value(state)
                        log_message(f"  - Points to Object: {pointed_to_object}")
                        log_message(f"  - Pointed Object Type: {type(pointed_to_object)}")

                        if hasattr(pointed_to_object, "offset"):
                            log_message(f"    -> offset: {pointed_to_object.offset}")
                        if hasattr(pointed_to_object, "len"):
                            log_message(f"    -> len (from size): {pointed_to_object.len}")
                        if hasattr(pointed_to_object, "lengths"):
                            log_message(f"    -> lengths: {pointed_to_object.lengths}")

                    except Exception as e:
                        log_message(f"  - FAILED to dereference pointer: {e}")
                log_message("---[ END DEBUGGER ]---\n")
            return state.get_local_var(var_name)
        except (KeyError, NameError):
            if var_name in self.modeler_context.functionDict:
                return self.modeler_context.functionDict[var_name]
            else:
                raise NameError(f"undifined variable or function: '{var_name}'")

    def get_value_from_ref(self, ref: Any, current_state: ModelingState) -> Any:
        """
        A helper function to extract the underlying value (int or Term) from any reference.
        It handles SimulatedPointer and CircuitElement unpacking.
        """

        if isinstance(ref, SimulatedPointer):
            pointed_to_value = ref.get_value(current_state)
        else:

            pointed_to_value = ref


        if isinstance(pointed_to_value, CircuitElement):
            return pointed_to_value.get_value()
        else:

            return pointed_to_value

    def _find_nodes_by_type_recursive(self, start_node: ASTMapping, target_type: str) -> list[dict]:
        nodes = []
        if start_node.get("type") == target_type:
            nodes.append(start_node)
        for child in start_node.get("children", []):
            nodes.extend(self._find_nodes_by_type_recursive(child, target_type))
        return nodes

    def _get_rhs_value(self, rhs_node: ASTMapping, arg_map: dict):
        node_type = rhs_node.get("type")
        if node_type == "number_literal":
            text = rhs_node.get("text")
            try:
                return int(text)
            except ValueError:
                return float(text)
        elif node_type == "string_literal":
            if len(rhs_node.get("children", [])) > 1:
                return rhs_node["children"][1].get("text")
            return ""
        elif node_type == "identifier":
            param_name = rhs_node.get("text")
            return arg_map.get(param_name, f"UNRESOLVED_IDENTIFIER:{param_name}")
        else:
            return rhs_node.get("text")

    def _assign_to_lhs(self, lhs_node: ASTMapping, value: Any, state: ModelingState):
        lhs_type = lhs_node.get("type")

        if lhs_type == "identifier":
            var_name = lhs_node.get("text")
            state.update_local_var_or_circuitElement(var_name, value)

        elif lhs_type == "subscript_expression":
            array_node = lhs_node["children"][0]
            index_node = lhs_node["children"][1]["children"][1]

            array_obj = self.evaluate_expression(array_node, state)
            index = self.evaluate_expression(index_node, state)

            if array_obj is None:
                raise ValueError(
                    f"can not subscript assign to None. expression: {array_node.get('text')}"
                )

            try:
                array_obj[index] = value
            except IndexError:
                raise IndexError(
                    f"array index out of bounds: accessing index {index}, but array size is {len(array_obj)}"
                )
            except TypeError:
                raise TypeError(
                    f"object of type '{type(array_obj).__name__}' does not support subscript assignment"
                )

        elif lhs_type == "field_expression":
            base_object_node = lhs_node["children"][0]
            field_name = lhs_node["children"][-1].get("text")

            base_object = self.evaluate_expression(base_object_node, state)

            if base_object is None:
                raise AttributeError(
                    f"can not set attribute '{field_name}' on None. expression: {base_object_node.get('text')}"
                )

            try:
                setattr(base_object, field_name, value)
            except AttributeError:
                raise AttributeError(
                    f"Object of type '{type(base_object).__name__}' has no attribute '{field_name}', cannot assign value."
                )

        elif lhs_type == "pointer_expression":
            operator_node = lhs_node["children"][0]
            operand_node = lhs_node["children"][1]

            if operator_node.get("text") != "*":
                raise NotImplementedError(
                    f"unsupported pointer operator '{operator_node.get('text')}' in assignment."
                )

            pointer_obj = self.evaluate_expression(operand_node, state)
            if isinstance(pointer_obj, SimulatedPointer):
                pointer_obj.set_value(value, state)
            else:
                raise TypeError(
                    f"cannot dereference and assign to non-pointer type '{type(pointer_obj).__name__}'."
                )
        else:
            raise NotImplementedError(f"unsupported lhs type '{lhs_type}' in assignment.")

    def _execute_circom_func(self, func_name: str, arg_values: list, state: ModelingState) -> Any:
        func_def_node = self.modeler_context.functionDict[func_name]
        if not func_def_node:
            raise NameError(f"Function '{func_name}' is not defined in the current context.")

        if func_name not in self._param_cache:
            self._param_cache[func_name] = self._parse_param_names(func_def_node)
        param_names = self._param_cache[func_name]

        arg_map = dict(zip(param_names, arg_values))

        return self._execute_function_body(func_def_node, arg_map, state)

    def _execute_assertion(self, func_name: str, arg_values: list[Any], state: ModelingState):
        assert len(arg_values) == 1, f"{func_name} requires one parameter"
        assert arg_values[0], f"{func_name} assertion failed"
        return

    def _parse_param_names(self, func_def_node: ASTMapping) -> list[str]:
        names = list()
        declarator = self._find_node_by_type(func_def_node, "function_declarator")
        param_list = self._find_node_by_type(declarator, "parameter_list")
        for child in param_list.get("children", []):
            if child.get("type") == "parameter_declaration":
                last_id = self._find_last_identifier(child)
                if last_id:
                    names.append(last_id["text"])
        return names

    def _find_last_identifier(self, node: ASTMapping):
        result = None
        for child in node["children"]:
            if child["type"] == "identifier":
                result = child
            elif child["type"] == "pointer_declarator":
                result = self._find_last_identifier(child)
        return result

    def _get_var_name_from_declarator(self, declarator_node: ASTMapping) -> str | None:
        if not declarator_node:
            return None

        node_type = declarator_node.get("type")

        if node_type == "identifier":
            return declarator_node.get("text")

        for child in declarator_node.get("children", []):
            if child.get("type") == "identifier":
                return child.get("text")

        return None


class ReturnException(Exception):
    def __init__(self, value):
        self.value = value


class CPPPathOutcome:
    def __init__(self, state, returned=False, value=None):
        self.state = state
        self.returned = returned
        self.value = value
