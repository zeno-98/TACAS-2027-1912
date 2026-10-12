"""Component-oriented decomposition of the existing computation miter.

Each obligation uses a subset of the original computation formulas. Only
equalities proved in earlier obligations (or main-input equalities) are cut.
Consequently every successful obligation is a lemma under the original miter
premises after computation-model construction. Concrete operator evaluation
belongs to model construction; this checker adds no specification-ground facts.
A local SAT result is inconclusive: the caller must use the original
miter before reporting inequivalence. No component library is pre-certified.
"""

from collections import defaultdict
from dataclasses import dataclass
from time import perf_counter

from cvc5 import Kind

from Model.Main.PremiseNormalization import PremiseNormalization


@dataclass(frozen=True)
class SignalPair:
    name: str
    owner: str
    source: object
    target: object
    main_input: bool = False
    required: bool = True


class ComponentComputation:
    def __init__(self, solver, formulas, input_terms, pairs, progress=None):
        self.progress = progress
        self.solver = solver
        self.formulas = list(formulas)
        self.input_terms = list(input_terms)
        self.pairs = list(pairs)
        self.checks = []
        self.fallback_reason = ""
        self._symbols_cache = {}
        self._definitions = defaultdict(set)
        self._relations = defaultdict(set)
        self._constant_bindings = defaultdict(set)
        self._formula_symbols = []
        self._pair_for_symbol = {}
        for index, pair in enumerate(self.pairs):
            for symbol in (pair.source, pair.target):
                if symbol in self._pair_for_symbol:
                    raise ValueError("Component decomposition requires distinct signal symbols")
                self._pair_for_symbol[symbol] = index
        for index, formula in enumerate(self.formulas):
            symbols = self._symbols(formula)
            self._formula_symbols.append(symbols)


            if formula.getKind() == Kind.EQUAL:
                for left, right in ((formula[0], formula[1]), (formula[1], formula[0])):
                    if self._is_variable(left) and right.isFiniteFieldValue():
                        self._constant_bindings[left].add(index)
            head = self._head(formula)
            if head is not None:
                self._definitions[head].add(index)
            else:
                for symbol in symbols:
                    self._relations[symbol].add(index)

    @staticmethod
    def _is_variable(term):
        return term.getKind() == Kind.CONSTANT and not term.getSort().isFunction()

    def _symbols(self, term):
        if term not in self._symbols_cache:
            found, seen, todo = set(), set(), [term]
            while todo:
                node = todo.pop()
                if node in seen:
                    continue
                seen.add(node)
                if self._is_variable(node):
                    found.add(node)
                else:
                    todo.extend(node)
            self._symbols_cache[term] = frozenset(found)
        return self._symbols_cache[term]

    def _head(self, term):


        while term.getKind() == Kind.IMPLIES:
            term = term[1]
        if term.getKind() == Kind.EQUAL and self._is_variable(term[0]):
            return term[0]
        return None

    def _dependencies(self, index):
        """Other mapped signals needed before this signal can be cut."""
        pair = self.pairs[index]
        todo, seen, dependencies = [pair.source, pair.target], set(), set()
        while todo:
            symbol = todo.pop()
            if symbol in seen:
                continue
            seen.add(symbol)
            other = self._pair_for_symbol.get(symbol)
            if other is not None and other != index:
                dependencies.add(other)
                continue
            for formula_id in self._definitions[symbol] | self._relations[symbol]:
                todo.extend(self._formula_symbols[formula_id] - seen)
        return dependencies

    def _cone(self, goals, cuts):
        todo = [v for i in goals for v in (self.pairs[i].source, self.pairs[i].target)]
        seen, selected = set(), set()
        while todo:
            symbol = todo.pop()
            if symbol in seen or symbol in cuts:
                continue
            seen.add(symbol)
            for formula_id in self._definitions[symbol] | self._relations[symbol]:
                if formula_id not in selected:
                    selected.add(formula_id)
                    todo.extend(self._formula_symbols[formula_id] - seen - cuts)
        return sorted(selected)

    @staticmethod
    def _dependency_components(dependencies):
        """Iterative SCC decomposition; edges point from a goal to its inputs."""
        nodes = set(dependencies)
        edges = {i: dependencies[i] & nodes for i in nodes}
        seen, order = set(), []
        for i in sorted(nodes):
            if i in seen:
                continue
            seen.add(i)
            stack = [(i, iter(sorted(edges[i])))]
            while stack:
                current, children = stack[-1]
                child = next(children, None)
                if child is None:
                    order.append(current)
                    stack.pop()
                elif child not in seen:
                    seen.add(child)
                    stack.append((child, iter(sorted(edges[child]))))
        reverse = defaultdict(set)
        for i, inputs in edges.items():
            for j in inputs:
                reverse[j].add(i)
        seen, groups = set(), []
        for i in reversed(order):
            if i in seen:
                continue
            seen.add(i)
            group, stack = set(), [i]
            while stack:
                current = stack.pop()
                group.add(current)
                for child in reverse[current] - seen:
                    seen.add(child)
                    stack.append(child)
            groups.append(group)
        return groups

    def run(self):
        """Return True on a complete decomposition proof, None on fallback.

        Timeout/unknown/resource failures propagate to the normal status path.
        Only a dependency-ready SCC is merged when individual goals stall.
        """
        proved = {i for i, pair in enumerate(self.pairs) if pair.main_input}
        pending = set(range(len(self.pairs))) - proved
        required = {i for i in pending if self.pairs[i].required}
        dependencies = {i: self._dependencies(i) for i in pending}


        cyclic_groups = [g for g in self._dependency_components(dependencies) if len(g) > 1]
        by_owner, dependents = defaultdict(set), defaultdict(set)
        for i in sorted(pending):
            by_owner[self.pairs[i].owner].add(i)
            for dependency in dependencies[i]:
                dependents[dependency].add(i)
        ready_signals = {i for i in pending if dependencies[i] <= proved}
        cuts = {v for i in proved for v in (self.pairs[i].source, self.pairs[i].target)}


        initial_old = [self.pairs[i].target for i in sorted(proved)]
        initial_new = [self.pairs[i].source for i in sorted(proved)]
        future_targets = {self.pairs[i].target for i in pending}
        fixed_inputs, changing_inputs = [], []
        for term in self.input_terms:
            if self._symbols(term) & future_targets:
                changing_inputs.append(term)
            else:
                fixed = term.substitute(initial_old, initial_new) if initial_old else term
                fixed = self.solver.simplify(fixed)
                if not (fixed.isBooleanValue() and fixed.getBooleanValue()):
                    fixed_inputs.append(fixed)
        input_symbols = set().union(*(self._symbols(term) for term in changing_inputs))
        while required - proved:
            if ready_signals:
                owner = min(self.pairs[i].owner for i in ready_signals)
                available = by_owner[owner]
                waiting = {i: len(dependencies[i] - proved) for i in available}
                todo = sorted(ready_signals & available)
                group = set(todo)
                while todo:
                    current = todo.pop()
                    for dependent in dependents[current] & available:
                        waiting[dependent] -= 1
                        if waiting[dependent] == 0 and dependent not in group:
                            group.add(dependent)
                            todo.append(dependent)
            else:
                eligible = [
                    g
                    for g in cyclic_groups
                    if g <= pending and all(dependencies[i] <= proved | g for i in g)
                ]
                if not eligible:
                    raise RuntimeError("No dependency-ready SCC for pending computation goals")
                group = min(eligible, key=lambda g: (len(g), tuple(sorted(g))))
                owner = "<dependency SCC>"


            selected = self._cone(group, cuts)


            boundary = set().union(*(self._formula_symbols[i] for i in selected)) & cuts
            bindings = set()
            for symbol in boundary:
                pair = self.pairs[self._pair_for_symbol[symbol]]
                bindings.update(self._constant_bindings[pair.source])
                bindings.update(self._constant_bindings[pair.target])
            added_bindings = bindings - set(selected)
            selected = sorted(set(selected) | bindings)


            used_symbols = input_symbols.union(
                *(self._formula_symbols[i] for i in selected),
                (v for i in group for v in (self.pairs[i].source, self.pairs[i].target)),
            )
            cut_ids = sorted(
                {
                    self._pair_for_symbol[v]
                    for v in used_symbols & cuts
                    if v == self.pairs[self._pair_for_symbol[v]].target
                }
            )
            old = [self.pairs[i].target for i in cut_ids]
            new = [self.pairs[i].source for i in cut_ids]

            def normalize(term):
                return term.substitute(old, new) if old else term

            premises = [self.formulas[i] for i in selected] + changing_inputs
            row = {
                "component": owner,
                "group_kind": "scc" if owner == "<dependency SCC>" else "component",
                "signals": [self.pairs[i].name for i in sorted(group)],
                "formula_count": len(selected),
                "cut_signal_count": len(proved),
                "constant_binding_count": len(added_bindings),
                "status": "RUNNING",
            }
            self.checks.append(row)
            if self.progress:
                self.progress({"component_checks": self.checks})
            start = perf_counter()
            try:
                refinement_start = perf_counter()
                normalized_premises = [normalize(term) for term in premises] + fixed_inputs
                try:
                    refinement = PremiseNormalization(self.solver, normalized_premises)
                except ValueError:

                    refinement = None
                normalized_proof = refinement is not None and refinement.prove(
                    [
                        (normalize(self.pairs[i].source), normalize(self.pairs[i].target))
                        for i in sorted(group)
                    ]
                )
                row["normalization_seconds"] = perf_counter() - refinement_start
                row["smt_seconds"] = 0.0
                if normalized_proof:
                    row["proof_method"] = "NORMALIZATION"
                    satisfiable = False
                else:
                    row["proof_method"] = "SMT_ORIGINAL"


                    equality = self.solver.associativeForm([
                        self.solver.mkFFTerm_Eq(self.pairs[i].source, self.pairs[i].target)
                        for i in sorted(group)
                    ])
                    query = self.solver.associativeForm(
                        normalized_premises
                        + [normalize(self.solver.mkTerm(Kind.NOT, equality))]
                    )
                    smt_start = perf_counter()
                    try:
                        satisfiable = self.solver.check_satisfy(
                            query
                        )
                    finally:
                        row["smt_seconds"] = perf_counter() - smt_start
                row["status"] = "LOCAL_SAT" if satisfiable else "PROVED"
            except Exception as exc:
                row["status"] = type(exc).__name__
                raise
            finally:
                row["seconds"] = perf_counter() - start
            if satisfiable:
                self.fallback_reason = f"Local mismatch in {owner}; confirm with whole miter"
                return None
            proved.update(group)
            pending.difference_update(group)
            ready_signals.difference_update(group)
            for i in group:
                by_owner[self.pairs[i].owner].discard(i)
                cuts.update((self.pairs[i].source, self.pairs[i].target))
                for dependent in dependents[i] & pending:
                    if dependencies[dependent] <= proved:
                        ready_signals.add(dependent)
        return True
