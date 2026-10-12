from abc import ABC, abstractmethod


from Tools import ExpandedCVC5
from Tools.Errors import UnassignedWitnessSignalError
from Tools.Logging import log_message


class CircuitElement(ABC):
    solver = None

    @staticmethod
    def set_solver(exp_slv: ExpandedCVC5):
        CircuitElement.solver = exp_slv

    def __init__(self):
        pass

    @abstractmethod
    def get_value(self):
        pass


class CPPSignal(CircuitElement):
    def __init__(self, offset: int, is_input: bool, modeler_context):
        super().__init__()
        self.__offset = offset
        self.__name = f"s_{offset}"
        self.__FF_exp = modeler_context.solver.FF_const(self.__name)
        self.__value = None
        self.modeler_context = modeler_context
        if is_input:
            self.__is_assigned = True
            self.__is_constant = False
        else:
            self.__is_assigned = False
            self.__is_constant = False

    def get_value(self):
        if not self.__is_assigned:
            log_message(
                f"{self.__name} is not assigned, reprentation: {self.__FF_exp}, offset: {self.__offset}"
            )
            log_message(f"is_constant: {self.__is_constant}")
            raise UnassignedWitnessSignalError(
                "C++ witness calculator reads an unassigned signal "
                f"({self.__name}, offset {self.__offset}); computation equivalence violated"
            )
        if self.__is_constant:
            return self.__value
        else:
            return self.__FF_exp

    def assign_value(self, value):
        if self.__is_assigned:
            raise PermissionError("may not assign assign twice!")
        self.__is_assigned = True
        if isinstance(value, int):
            self.__is_constant = True
            self.__value = value
            FF_num = self.modeler_context.solver.FF_number(value)
            self.modeler_context.add_signal_assignment(self, FF_num)
        else:
            self.__is_constant = False
            self.modeler_context.add_signal_assignment(self, value)

    def toSmt(self):
        return self.__FF_exp

    def is_assigned(self):
        return self.__is_assigned

    def __repr__(self):
        if not self.__is_assigned:
            return "unassigned"
        if self.__is_constant:
            return str(self.__value)
        else:
            return str(self.__FF_exp)


class CPPConstant(CircuitElement):
    def __init__(self, value: int):
        super().__init__()
        self.__value = value

    def get_value(self):
        return self.__value

    def __repr__(self):
        return str(self.__value)
