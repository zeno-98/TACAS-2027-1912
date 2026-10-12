from typing import Any

from Model.CPPWitnessCalculator.CircuitElement import CPPSignal
from Tools.Logging import log_message


class SimulatedPointer:
    def __init__(self, container: Any, key: Any, containerName: str):
        self.container = container
        self.containerName = containerName
        self.key = key

    def get_value(self, state) -> Any:
        """*ptr state-sensitive"""

        found, value = state.get_written_value(self.containerName, self.key)
        if found:
            return value


        try:
            if isinstance(self.key, str):
                return getattr(self.container, self.key)
            else:
                try:
                    return self.container[self.key]
                except (IndexError, KeyError) as e:
                    log_message(
                        f"dereference error: cannot get key {self.key} in container {self.containerName}"
                    )
                    raise e
        except (AttributeError, IndexError, KeyError) as e:
            log_message(
                f"dereference error: cannot get key {self.key} in container {self.containerName}"
            )
            raise e

    def set_value(self, value: Any, state):
        """*ptr = value state-sensitive"""

        is_branch_state = state.get_father() is not None and not state.is_function_root()

        if is_branch_state:

            state.record_write(self.containerName, self.key, value)
        else:

            try:
                original_item = self.container[self.key]

                if isinstance(original_item, CPPSignal):
                    original_item.assign_value(value)
                else:
                    self.container[self.key] = value

            except (AttributeError, IndexError, KeyError) as e:
                log_message(
                    f"pointer assign error: cannot set key {self.key} in container {self.containerName}"
                )
                raise e

    def __repr__(self) -> str:
        return f"&{self.containerName}[{repr(self.key)}]"
