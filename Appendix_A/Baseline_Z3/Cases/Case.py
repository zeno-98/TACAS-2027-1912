from abc import ABC, abstractmethod


class Case(ABC):
    @abstractmethod
    def computation_Check(self):
        pass

    @abstractmethod
    def constraint_Check(self):
        pass
