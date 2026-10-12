"""Goal-directed premise subsets: only UNSAT discharges a goal."""

from collections import defaultdict

from cvc5 import Kind


def symbols(term):
    found, seen, todo = set(), set(), [term]
    while todo:
        current = todo.pop()
        if current in seen:
            continue
        seen.add(current)
        if current.getKind() == Kind.CONSTANT:
            found.add(current)
        todo.extend(current)
    return found


class PremiseSlices:
    def __init__(self, premises):
        self.premises = premises
        self.variables = [symbols(f) for f in premises]
        self.index = defaultdict(set)
        for i, variables in enumerate(self.variables):
            for variable in variables:
                self.index[variable].add(i)

    def select(self, goal, depth):
        frontier, selected = symbols(goal), set()
        for _ in range(depth):
            adjacent = set().union(*(self.index[v] for v in frontier)) if frontier else set()
            new = adjacent - selected
            selected.update(new)
            frontier = set().union(*(self.variables[i] for i in new)) if new else set()
        return sorted(selected)
