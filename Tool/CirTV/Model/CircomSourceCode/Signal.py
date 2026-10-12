from enum import Enum

from Model.CircomSourceCode.CircomBuildinWords import CBW
from Model.CircomSourceCode.Interfaces import SmtBuild, Type
from Tools.Check import require_enum, require_type


class SignalTypes(Enum):
    Input = "Input"
    Output = "Output"
    Intermediate = "Inter"


class Signal(SmtBuild, Type):
    total_num = 0

    def __init__(
        self, call_name, id_name, sym_name, signal_type, smt, is_main_signal: bool = False
    ):
        require_type(str, call_name)
        require_type(str, id_name)
        require_enum(SignalTypes, signal_type)
        self.call_name = call_name
        self.id_name = id_name
        self.sym_name = sym_name
        self.signal_type = signal_type
        self.smt = smt
        self.is_main_input = is_main_signal and signal_type is SignalTypes.Input
        self.is_main_output = is_main_signal and signal_type is SignalTypes.Output
        self.is_assigned = False
        self.value = None
        self.tags = {}
        Signal.total_num += 1

    def __str__(self):
        return f"{self.signal_type.value} signal {self.id_name}"

    def toSmt(self):
        return self.smt

    def getValue(self):
        if self.value is not None:
            return self.value
        else:
            return self.smt

    def type(self):
        return CBW.Signal

    def loc_sym_name(self, loc):
        self.sym_name = f"{loc}.{self.sym_name}"

    def __hash__(self):
        return hash(self.id_name)

    def set_tag(self, name, value):
        self.tags[name] = value

    def get_tag(self, name):
        return self.tags.get(name)

    def copy_tags_from(self, other):
        self.tags.update(getattr(other, "tags", {}))


"""
Ideally we would unify this with a single array abstraction,
but that refactor would be too invasive right now.
"""


class SignalArray(Type):
    def __init__(self, call_name, id_name, signal_list, structure):
        self.call_name = call_name
        self.id_name = id_name
        self.structure = structure
        self.tags = {}
        if structure is None:
            self.signal_list = signal_list
            self.child_type = None
        elif len(structure) == 1:
            self.signal_list = signal_list
            self.child_type = CBW.Signal
        else:
            self.signal_list = list()
            self.child_type = CBW.SignalArray
            next_structure = structure[1:]
            num = structure[0]
            step = int(len(signal_list) / num)
            for i in range(num):
                next_signal_list = signal_list[step * i : step * i + step]
                next_call_name = f"{call_name}[{i}]"
                next_id_name = f"{id_name}[{i}]"
                child_Array = SignalArray(
                    next_call_name, next_id_name, next_signal_list, next_structure
                )
                self.signal_list.append(child_Array)

    def type(self):
        return CBW.SignalArray

    def get_all_children(self):
        outcome = list()
        if self.child_type == CBW.Signal:
            outcome = outcome + self.signal_list
        elif self.child_type == CBW.SignalArray:
            for subArray in self.signal_list:
                outcome = outcome + subArray.get_all_children()
        return outcome

    def __repr__(self):
        result = ",".join(f"{child.id_name}" for child in self.signal_list)
        return f"[{result}]"

    def getValue(self):
        """Preserve array shape while reading computation-only known values."""
        return [item.getValue() for item in self.signal_list]

    def toSmt(self):
        outcome = list()
        for item in self.signal_list:
            outcome.append(item.toSmt())
        return outcome

    def set_tag(self, name, value):
        self.tags[name] = value
        for child in self.get_all_children():
            child.set_tag(name, value)

    def get_tag(self, name):
        return self.tags.get(name)

    def copy_tags_from(self, other):
        for name, value in getattr(other, "tags", {}).items():
            self.set_tag(name, value)
