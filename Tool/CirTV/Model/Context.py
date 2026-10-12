"""Definition registries and name allocation owned by one solver/run."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from Model.CircomSourceCode.Function import Function
    from Model.CircomSourceCode.Template import Template


@dataclass
class VerificationContext:
    templates: dict[str, "Template"] = field(default_factory=dict)
    functions: dict[str, "Function"] = field(default_factory=dict)
    counters: dict[str, int] = field(default_factory=dict)

    def fresh_name(self, prefix: str) -> str:
        index = self.counters.get(prefix, 0)
        self.counters[prefix] = index + 1
        return f"{prefix}_{index}"

    def load_definitions(self, definitions):
        from Model.CircomSourceCode.Function import Function
        from Model.CircomSourceCode.Template import Template

        self.templates = Template.parse_definitions(definitions)
        self.functions = Function.parse_definitions(definitions)
