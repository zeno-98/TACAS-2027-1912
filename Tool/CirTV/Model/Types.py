"""Common value and AST contracts shared by model construction modules."""

from collections.abc import Mapping
from enum import Enum
from typing import Any, TypeAlias, TypedDict

from cvc5 import Term

ScalarValue: TypeAlias = int | bool | Term
ASTMapping: TypeAlias = Mapping[str, Any]
EncodedOperator: TypeAlias = tuple[Term, Term | None]


class EvaluationMode(Enum):
    COMPUTATION = "computation"
    RELATION = "relation"


class IOSignalInfo(TypedDict, total=False):
    offset: int
    len: int
    lengths: list[int]
    size: int
    busId: int
    total_length: int


IOMap: TypeAlias = dict[int, list[IOSignalInfo]]
