"""Premise-local normalization without concrete evaluation of UF applications."""

from cvc5 import Kind


class PremiseNormalization:
    def __init__(self, solver, premises):
        self.solver = solver
        self.cache = {}
        self.definitions = {}
        parent, values = {}, {}

        def var(t):
            return t.getKind() == Kind.CONSTANT and t.getSort().isFiniteField()

        def find(t):
            parent.setdefault(t, t)
            while parent[t] != t:
                parent[t] = parent[parent[t]]
                t = parent[t]
            return t


        for f in premises:
            if f.getKind() != Kind.EQUAL:
                continue
            a, b = f[0], f[1]
            if var(a):
                self.definitions.setdefault(a, b)
            if var(a) and var(b):
                a, b = find(a), find(b)
                if a != b:
                    parent[b] = a
        for f in premises:
            if f.getKind() != Kind.EQUAL:
                continue
            for a, b in [(f[0], f[1]), (f[1], f[0])]:
                if var(a) and b.isFiniteFieldValue():
                    root = find(a)
                    if root in values and values[root] != b:
                        raise ValueError("Conflicting premise constants")
                    values[root] = b
        self.old, self.new = [], []
        for term in list(parent):
            root = find(term)
            replacement = values.get(root, root)
            if replacement != term:
                self.old.append(term)
                self.new.append(replacement)

    def rewrite(self, term):
        if self.old:
            term = term.substitute(self.old, self.new)
        todo = [(term, False)]
        while todo:
            current, visited = todo.pop()
            if current in self.cache:
                continue
            if current.getNumChildren() == 0:
                self.cache[current] = current
                continue
            if not visited:
                todo.append((current, True))
                todo.extend((child, False) for child in current if child not in self.cache)
                continue
            children = [self.cache[c] for c in current]
            rebuilt = self.solver.mkTerm(current.getOp(), *children)

            self.cache[current] = self.solver.simplify(rebuilt)
        return self.cache[term]

    def prove(self, pairs):
        """All goals must match; never use a goal equality as a premise.

        Rewriting uses only unconditional premise equalities and SMT simplification.
        Guarded definitions are deliberately excluded by the constructor.
        """
        proved = True
        for source, target in pairs:
            if source not in self.definitions or target not in self.definitions:
                proved = False
                continue
            if self.rewrite(self.definitions[source]) != self.rewrite(self.definitions[target]):
                proved = False
        return proved
