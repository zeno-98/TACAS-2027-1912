"""Lazy, read-only view over the generated C++ syntax tree."""

from collections.abc import Mapping
from typing import Any

from tree_sitter import Node

from Tools.Errors import ModelingError


def is_input_counter_recovery(node: Node) -> bool:
    """Recognize only the generated input-counter decrement grammar defect."""
    if node.type != "parenthesized_expression" or len(node.children) != 4:
        return False
    left, error = node.children[1:3]
    return (
        node.children[0].type == "("
        and node.children[3].type == ")"
        and left.type == "field_expression"
        and not left.has_error
        and left.child_by_field_name("field").text == b"inputCounter"
        and error.type == "ERROR"
        and len(error.children) == 2
        and error.children[0].type == "-="
        and error.children[1].type == "number_literal"
        and error.children[1].text == b"1"
        and not any(child.has_error or child.is_missing for child in error.children)
    )


def validate_cpp_tree(root: Node) -> None:
    """Reject syntax errors except the exact shape normalized by ASTNode."""
    pending = [root]
    while pending:
        node = pending.pop()
        if node.is_missing or node.type == "ERROR":
            row, col = node.start_point
            raise ModelingError(
                f"C++ parser reported syntax errors at {row + 1}:{col + 1}: "
                f"{node.text[:120].decode('utf8', 'replace')}"
            )
        if is_input_counter_recovery(node):
            continue
        if node.has_error:
            pending.extend(node.children)


class ASTNode(Mapping[str, Any]):
    """Read-only view; lazily wrap children and never copy ancestor source text."""

    __slots__ = ("node", "source", "_children")
    _keys = ("type", "child_count", "named_child_count", "is_named", "children", "fields", "text")

    def __init__(self, node: Node, source: bytes):
        self.node, self.source, self._children = node, source, None

    def __getitem__(self, key):
        if key == "text":
            return self.source[self.node.start_byte : self.node.end_byte].decode("utf8", "replace")
        if key == "children":
            if self._children is None:
                self._children = [ASTNode(child, self.source) for child in self.node.children]
                if is_input_counter_recovery(self.node):
                    left, error = self._children[1:3]
                    operator, right = error["children"]
                    assignment = {
                        "type": "assignment_expression",
                        "is_named": True,
                        "child_count": 3,
                        "named_child_count": 2,
                        "children": [left, operator, right],
                        "fields": {"left": left, "operator": operator, "right": right},
                        "text": left["text"] + " " + error["text"],
                    }
                    self._children[1:3] = [assignment]
            return self._children
        if key == "fields":
            return {
                name: child
                for i, child in enumerate(self["children"])
                if (name := self.node.field_name_for_child(i)) is not None
            }
        if key == "child_count" and is_input_counter_recovery(self.node):
            return 3
        if key == "named_child_count" and is_input_counter_recovery(self.node):
            return 1
        if key in ("type", "child_count", "named_child_count", "is_named"):
            return getattr(self.node, key)
        raise KeyError(key)

    def __iter__(self):
        return iter(self._keys)

    def __len__(self):
        return len(self._keys)
