"""Sequential reverse/forward constraint checking; the caller owns the timeout.

Only premises generate substitutions. A transformed SAT is confirmed against
original formulas and original solver assertions before reporting inequivalence.
"""

import json
import time
from pathlib import Path

from cvc5 import Kind

from Model.Constraint.Affine import adaptive, replay
from Model.Constraint.Normalize import normalize_query
from Model.Constraint.Partial import partial_reduce
from Model.Constraint.Polynomial import ContextPolynomialKeys, ExpansionLimit, PolynomialKeys
from Model.Constraint.Slices import PremiseSlices
from Tools.SolverProcess import isolated_query


class ConstraintVerifier:
    def __init__(self, solver, record_dir=None, progress=None):
        self.solver = solver
        self.deadline = float("inf")
        self.record_dir = Path(record_dir) if record_dir else None
        self.progress = progress
        self.report = {"directions": {}, "status": "RUNNING"}
        if self.record_dir:
            self.record_dir.mkdir(parents=True, exist_ok=True)

    def publish(self):
        if self.record_dir:
            target = self.record_dir / "constraint_verification.json"
            temporary = target.with_suffix(".pending")
            temporary.write_text(json.dumps(self.report, indent=2))
            temporary.replace(target)
        if self.progress:
            self.progress(self.report)

    @staticmethod
    def _flatten_conjunctions(formulas):
        """Expose conjuncts as premises so algebra and slicing can see each one."""
        flattened = []
        pending = list(reversed(formulas))
        while pending:
            formula = pending.pop()
            if formula.getKind() == Kind.AND:
                pending.extend(reversed(list(formula)))
            else:
                flattened.append(formula)
        return flattened

    @staticmethod
    def _encode(polynomials):
        return [
            [[list(monomial), coefficient] for monomial, coefficient in sorted(p.items())]
            for p in polynomials
        ]

    def _build(self, polynomial, variables):
        summands = []
        for monomial, coefficient in polynomial.items():
            factors = [variables[index] for index in monomial]
            if coefficient != 1 or not factors:
                factors.insert(0, self.solver.FF_number(coefficient))
            summands.append(
                factors[0]
                if len(factors) == 1
                else self.solver.mkTerm(Kind.FINITE_FIELD_MULT, *factors)
            )
        if not summands:
            return self.solver.Boolean_True()
        left = (
            summands[0]
            if len(summands) == 1
            else self.solver.mkTerm(Kind.FINITE_FIELD_ADD, *summands)
        )
        return self.solver.mkFFTerm_Eq(left, self.solver.FF_zero())

    def _preprocess(self, premises, goals, row, deadline):
        from Model.Constraint.SparseLinear import prove

        proven = prove(self.solver, premises, goals,
                       getattr(self, "elimination_preferences", ()),
                       deadline, row, self.publish)
        if len(proven) == len(goals):
            return premises, goals, proven

        goals = [self.solver.Boolean_True() if i in proven else g
                 for i, g in enumerate(goals)]
        if time.monotonic() >= deadline:
            return premises, goals, proven
        keys = ContextPolynomialKeys(self.solver.prime())
        try:
            matched, pending, _ = keys.unmatched(premises, goals)
        except ValueError as error:

            row["algebra_note"] = str(error)
            return premises, goals, proven
        proven.update(matched)
        pending = sorted(set(range(len(goals))) - proven)
        row.update(normalization_proved=len(proven), remaining=pending)
        self.publish()
        if not pending or time.monotonic() >= deadline:
            return premises, goals, proven
        premises, goals, stats = normalize_query(self.solver, keys, premises, goals)
        row.update(stats)
        row["extraction_attempts"] = []
        for limit in (4096, 65536, 131072):
            if time.monotonic() >= deadline:
                return premises, goals, proven
            raw = PolynomialKeys(self.solver.prime(), limit=limit)

            def polynomial(formula):
                if formula == self.solver.Boolean_True():
                    return {}
                if formula.getKind() != Kind.EQUAL or not formula[0].getSort().isFiniteField():
                    raise ExpansionLimit()
                return raw.add(raw.polynomial(formula[0]), raw.polynomial(formula[1]), -1)

            try:
                original_p = [polynomial(formula) for formula in premises]
                original_g = [polynomial(formula) for formula in goals]
            except (ExpansionLimit, RecursionError) as error:
                row["extraction_attempts"].append(
                    {"limit": limit, "status": "ALGEBRA_LIMIT", "reason": type(error).__name__}
                )
                self.publish()
                return partial_reduce(
                    self.solver,
                    premises,
                    goals,
                    proven,
                    deadline,
                    row,
                    self.publish,
                    preferred=getattr(self, "elimination_preferences", ()),
                )
            row["extraction_attempts"].append({"limit": limit, "status": "CONVERTED"})
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return premises, goals, proven
            algebra_start = time.monotonic()
            pp, gg, steps, matches, history = adaptive(
                original_p, original_g, self.solver.prime(), seconds=min(60, remaining / 3)
            )
            row.update(
                affine_steps=len(steps),
                adaptive_history=history,
                affine_seconds=time.monotonic() - algebra_start,
            )
            self.publish()

            if time.monotonic() >= deadline:
                row["algebra_note"] = "No budget left to replay; retaining earlier formulas"
                return premises, goals, proven
            replay_start = time.monotonic()
            if replay(original_p, original_g, steps, self.solver.prime(), limit=131072) != (pp, gg):
                raise ValueError("Affine certificate replay did not reproduce the result")
            row["replay_seconds"] = time.monotonic() - replay_start
            if self.record_dir:
                proof = {
                    "prime": self.solver.prime(),
                    "premises": self._encode(original_p),
                    "goals": self._encode(original_g),
                    "steps": steps,
                    "matched": matches,
                    "variables": {i: str(t) for t, i in raw.variables.items()},
                    "replay_limit": 131072,
                }
                path = self.record_dir / (row["direction"] + "_certificate.json")
                path.write_text(json.dumps(proof))
                row["certificate"] = str(path)
            proven.update(matches)
            variables = {i: term for term, i in raw.variables.items()}
            reduced_premises = [self._build(p, variables) for p in pp if p]
            reduced_goals = [self._build(g, variables) for g in gg]
            if len(proven) < len(goals) and time.monotonic() < deadline:


                return partial_reduce(
                    self.solver,
                    reduced_premises,
                    reduced_goals,
                    proven,
                    deadline,
                    row,
                    self.publish,
                    preferred=getattr(self, "elimination_preferences", ()),
                )
            return reduced_premises, reduced_goals, proven
        return premises, goals, proven

    def _direction(self, name, original_p, original_g, deadline):
        start = time.monotonic()
        original_p = self._flatten_conjunctions(original_p)
        original_g = self._flatten_conjunctions(original_g)
        row = {
            "direction": name, "status": "RUNNING",
            "goal_count": len(original_g), "queries": [],
            "remaining": list(range(len(original_g))),
        }
        self.report["directions"][name] = row
        self.publish()
        premises, goals, proven = self._preprocess(
            list(original_p), list(original_g), row, deadline
        )
        row.update(algebra_proved=len(proven), smt_proved=0,
                   remaining=sorted(set(range(len(goals))) - proven))
        self.publish()
        if len(proven) == len(goals):
            row.update(status="VERIFIED", method="ALGEBRA", seconds=time.monotonic() - start)
            self.publish()
            return row
        slices = PremiseSlices(premises)
        background = list(self.solver.getAssertions())
        pending = list(row["remaining"])


        modes = (("local", 1), ("full_transformed", 5), ("full_retry", None))
        for mode, nominal_budget in modes:
            for offset in range(0, len(pending), 8):
                group = [i for i in pending[offset : offset + 8] if i not in proven]
                if not group:
                    continue
                goal = self.solver.associativeForm([goals[i] for i in group])
                selected = slices.select(goal, 2) if mode == "local" else list(range(len(premises)))
                budget = nominal_budget
                query = {
                    "mode": mode,
                    "goals": group,
                    "premise_count": len(selected),
                    "status": "RUNNING",
                }
                row["queries"].append(query)
                self.publish()
                result = isolated_query(
                    self.solver.slv().getTermManager(),
                    [premises[i] for i in selected],
                    goal,
                    budget,
                )
                query.update(result)
                accepted = result["status"] == "UNSAT"
                if result["status"] == "SAT":
                    original_goal = self.solver.associativeForm([original_g[i] for i in group])
                    confirmation = isolated_query(
                        self.solver.slv().getTermManager(),
                        original_p,
                        original_goal,
                        None,
                        background,
                    )
                    query["original_confirmation"] = confirmation
                    if confirmation["status"] == "SAT":
                        row["status"] = "NOT_EQUIVALENT"
                    accepted = confirmation["status"] == "UNSAT"
                if accepted:
                    proven.update(group)
                    row["smt_proved"] += len(group)
                row["remaining"] = sorted(set(range(len(goals))) - proven)
                self.publish()
                if row["status"] == "NOT_EQUIVALENT":
                    break
            if row["status"] == "NOT_EQUIVALENT" or not row["remaining"]:
                break
        if row["status"] != "NOT_EQUIVALENT":
            row["status"] = "VERIFIED" if not row["remaining"] else "INCONCLUSIVE"
        row.update(seconds=time.monotonic() - start, method="HYBRID")
        self.publish()
        return row

    def run(self, source, target, substitutions):
        start = time.monotonic()


        self.elimination_preferences = {
            f[0]
            for f in substitutions
            if f.getKind() == Kind.EQUAL and f[0].getKind() == Kind.CONSTANT
        }
        reverse = self._direction(
            "soundness", list(target) + list(substitutions), source, self.deadline
        )
        if reverse["status"] == "NOT_EQUIVALENT":
            self.report["status"] = "NOT_EQUIVALENT"
        else:
            forward = self._direction("completeness", source, target, self.deadline)
            statuses = [reverse["status"], forward["status"]]
            self.report["status"] = (
                "VERIFIED" if all(s == "VERIFIED" for s in statuses)
                else "NOT_EQUIVALENT" if "NOT_EQUIVALENT" in statuses
                else "INCONCLUSIVE"
            )
        self.report["seconds"] = time.monotonic() - start
        self.publish()
        return self.report
