"""Finite-field library calls and their modeled memory effects."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from Model.CPPWitnessCalculator.CircuitElement import CPPSignal
from Model.CPPWitnessCalculator.CPPBuildinWords import CPPBuildinWords
from Model.CPPWitnessCalculator.ModelingState import ModelingState
from Model.CPPWitnessCalculator.SimulatedPointer import SimulatedPointer
from Model.Main.OperatorSemantics import (
    calculate_deterministic_infixOp,
    calculate_deterministic_prefixOp,
    generate_infix_term,
    generate_prefix_term,
)
from Tools.Logging import log_message
from Tools.Symbolic import as_bool

if TYPE_CHECKING:
    from Model.CPPWitnessCalculator.Interpreter import Interpreter


class FieldOperations:
    def __init__(self, interpreter: "Interpreter"):
        self.interpreter = interpreter
        self.modeler_context = interpreter.modeler_context
        self.config = interpreter.config

    def execute(self, func_name: str, arg_values: list[Any], state: ModelingState):
        """
        Orchestrates the execution of Fr_ operations.

        Args:
            func_name: The name of the Fr_ operation to execute.
            arg_values: A list of argument values, each being a reference to a signal or constant.
            state: The current modeling state, used to resolve references and manage side effects.
        """

        self.modeler_context.fr_functions.add(func_name)
        if func_name in ["Fr_isTrue", "Fr_toInt"]:
            value = self.interpreter.get_value_from_ref(arg_values[0], state)
            if func_name == "Fr_isTrue":
                return as_bool(value, self.modeler_context.solver)
            if func_name == "Fr_toInt":
                if isinstance(value, int):
                    prime = self.modeler_context.P
                    if value > prime // 2:
                        return value - prime
                    else:
                        return value
                else:
                    raise TypeError("Cannot convert symbolic value to int")
            return
        elif func_name == "Fr_element2str":
            return

        dest_ref = arg_values[0]
        src_args = arg_values[1:]


        result = self.calculate(func_name, src_args, state)

        self.write(dest_ref, result, state)

    def calculate(self, func_name: str, src_args: list[Any], state: ModelingState) -> Any:
        """
        Calculate the result of a finite field operation without side effects.

        Args:
            func_name: The name of the finite field operation (e.g., "Fr_copy").
            src_args: A list of source arguments, each being a reference to a signal or constant.
            state: The current modeling state, used to resolve references.

        Returns:
            The result of the operation, either as an integer or a cvc5.Term.
        """
        if func_name == "Fr_copy":
            return self.interpreter.get_value_from_ref(src_args[0], state)

        if func_name == "Fr_copyn":
            source_ptr = src_args[0]
            count_ref = src_args[1]

            if not isinstance(source_ptr, SimulatedPointer):
                raise TypeError(
                    f"Source argument 'a' for Fr_copyn must be a pointer, but got {type(source_ptr)}"
                )

            count = self.interpreter.get_value_from_ref(count_ref, state)
            if not isinstance(count, int):
                raise TypeError(
                    f"Count 'n' for Fr_copyn must be a concrete integer, but got {type(count)}"
                )

            values_to_copy = []
            for i in range(count):
                current_source_ptr = SimulatedPointer(
                    source_ptr.container, source_ptr.key + i, source_ptr.containerName
                )
                value = self.interpreter.get_value_from_ref(current_source_ptr, state)
                values_to_copy.append(value)

            return values_to_copy

        if func_name in CPPBuildinWords.binary_op_map:
            val1 = self.interpreter.get_value_from_ref(src_args[0], state)
            val2 = self.interpreter.get_value_from_ref(src_args[1], state)
            opcode = CPPBuildinWords.binary_op_map[func_name].value

            if isinstance(val1, int) and isinstance(val2, int):
                return calculate_deterministic_infixOp(
                    val1, opcode, val2, self.modeler_context.solver.prime()
                )
            else:
                if isinstance(val1, int):
                    val1 = self.modeler_context.solver.FF_number(val1)
                if isinstance(val2, int):
                    val2 = self.modeler_context.solver.FF_number(val2)
                result, term = generate_infix_term(val1, opcode, val2, self.modeler_context.solver)
                if term:
                    self.modeler_context.add_term(term)
                return result

        if func_name in CPPBuildinWords.unary_op_map:
            val = self.interpreter.get_value_from_ref(src_args[0], state)
            opcode = CPPBuildinWords.unary_op_map[func_name].value

            if isinstance(val, int):
                return calculate_deterministic_prefixOp(
                    opcode, val, self.modeler_context.solver.prime()
                )
            else:
                return generate_prefix_term(opcode, val, self.modeler_context.solver)

        raise NotImplementedError(f"Calculation for '{func_name}' is not implemented.")

    def write(self, dest_ref: SimulatedPointer, result: Any, state: ModelingState):
        """
        Distributes write operations for single values or lists of values.
        It does not perform actual writes but delegates to a helper function for each memory location.
        """
        if isinstance(result, list):

            for i, value in enumerate(result):

                current_dest_ptr = SimulatedPointer(
                    dest_ref.container, dest_ref.key + i, dest_ref.containerName
                )

                self.write_pointer(current_dest_ptr, value, state)
        else:


            self.write_pointer(dest_ref, result, state)
            if (
                dest_ref.containerName == "signalValues"
                or dest_ref.containerName == "ctx->signalValues"
            ):
                state.assigned_signals.add(dest_ref.key)

    def write_pointer(self, ptr: SimulatedPointer, value: Any, state: ModelingState):
        """
        Executes a stateful write to a single memory location.
        - If in a branch state, records the deferred write.
        - Otherwise, directly modifies the container.
        This method is the only point where all Fr_ operations write to memory.
        """
        is_branch_state = state.get_father() is not None and not state.is_function_root()

        if is_branch_state:

            state.record_write(ptr.containerName, ptr.key, value)
        else:

            try:

                original_item = ptr.container[ptr.key]

                if isinstance(original_item, CPPSignal):
                    original_item.assign_value(value)
                    state.assigned_signals.add(ptr.key)
                else:
                    ptr.container[ptr.key] = value

            except (IndexError, KeyError) as e:
                log_message(
                    f"Pointer assignment error: Failed to set key/index '{ptr.key}' in container '{ptr.containerName}'."
                )
                if isinstance(e, IndexError):
                    raise IndexError(
                        f"container={ptr.containerName}, index={ptr.key}, "
                        f"length={len(ptr.container)}"
                    ) from e
                raise
