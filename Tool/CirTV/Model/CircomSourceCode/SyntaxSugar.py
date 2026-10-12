"""Lower Circom 2.1 anonymous component calls to the ordinary component AST."""

from copy import deepcopy

from Tools.Errors import UnsupportedSyntaxError


def _number(meta, value):
    encoded = [0, []] if value == 0 else [1, [value]]
    return {"Number": [deepcopy(meta), encoded]}


def _variable(meta, name, access=None):
    return {"Variable": {"meta": deepcopy(meta), "name": name, "access": access or []}}


def _array_access(expression):
    return {"ArrayAccess": deepcopy(expression)}


def _component_access(name):
    return {"ComponentAccess": name}


def _declaration(meta, xtype, name):
    return {
        "Declaration": {
            "meta": deepcopy(meta),
            "xtype": xtype,
            "name": name,
            "dimensions": [],
            "is_constant": True,
        }
    }


def _substitution(meta, name, access, op, right):
    return {
        "Substitution": {
            "meta": deepcopy(meta),
            "var": name,
            "access": deepcopy(access),
            "op": op,
            "rhe": right,
        }
    }


def _block(meta, statements):
    return {"Block": {"meta": deepcopy(meta), "stmts": statements}}


def _initialization_block(meta, xtype, declarations):
    return {
        "InitializationBlock": {
            "meta": deepcopy(meta),
            "xtype": xtype,
            "initializations": declarations,
        }
    }


def _template_io(template):
    inputs, outputs = [], []

    def visit(statement):
        if "Declaration" in statement:
            declaration = statement["Declaration"]
            xtype = declaration.get("xtype", {})
            signal = xtype.get("Signal") if isinstance(xtype, dict) else None
            if signal:
                if signal[0] == "Input":
                    inputs.append(declaration["name"])
                elif signal[0] == "Output":
                    outputs.append(declaration["name"])
        elif "InitializationBlock" in statement:
            for child in statement["InitializationBlock"]["initializations"]:
                visit(child)
        elif "Block" in statement:
            for child in statement["Block"]["stmts"]:
                visit(child)

    visit(template["body"])
    return inputs, outputs


class _Lowerer:
    def __init__(self, io, template_sources):
        self.io = io
        self.template_sources = template_sources or {}
        self.template_name = None

    def location_name(self, component):
        meta = component["meta"]
        start = meta["start"]
        text = self.template_sources.get(self.template_name)
        line = text.count("\n", 0, start) + 1 if text is not None else 1
        return f'{component["id"]}_{line}_{start}'

    def expression(self, expression, loop_access=None):
        if expression is None or "AnonymousComp" not in expression:
            return [], [], expression

        component = expression["AnonymousComp"]
        template_name = component["id"]
        if template_name not in self.io:
            raise UnsupportedSyntaxError(f"Unknown anonymous component template: {template_name}")
        inputs, outputs = self.io[template_name]
        signals = component["signals"]
        names = component.get("names")
        if names is None:
            input_names = inputs
        else:
            input_names = []
            for entry in names:
                if isinstance(entry, (list, tuple)) and len(entry) == 2:
                    operator, name = entry
                elif isinstance(entry, dict):
                    operator, name = entry.get("op"), entry.get("name")
                else:
                    raise UnsupportedSyntaxError("Unsupported named anonymous-component input")
                if operator != "AssignConstraintSignal":
                    raise UnsupportedSyntaxError("Anonymous component inputs require <==")
                input_names.append(name)
        if len(input_names) != len(signals) or set(input_names) != set(inputs):
            raise UnsupportedSyntaxError(
                f"Anonymous component {template_name} input arity does not match its template"
            )

        meta = component["meta"]
        name = self.location_name(component)
        access = [_array_access(loop_access)] if loop_access is not None else []
        xtype = "AnonymousComponent" if loop_access is not None else "Component"
        declarations = [_declaration(meta, xtype, name)]
        statements = [
            _substitution(
                meta,
                name,
                access,
                "AssignVar",
                {
                    "Call": {
                        "meta": deepcopy(meta),
                        "id": template_name,
                        "args": deepcopy(component["params"]),
                    }
                },
            )
        ]

        for input_name, signal in zip(input_names, signals):
            nested_declarations, nested_statements, lowered = self.expression(signal, loop_access)
            declarations.extend(nested_declarations)
            statements.extend(nested_statements)
            statements.append(
                _substitution(
                    meta,
                    name,
                    access + [_component_access(input_name)],
                    "AssignConstraintSignal",
                    lowered,
                )
            )

        if not outputs:
            output = None
        elif len(outputs) == 1:
            output = _variable(meta, name, access + [_component_access(outputs[0])])
        else:
            output = {
                "Tuple": {
                    "meta": deepcopy(meta),
                    "values": [
                        _variable(meta, name, access + [_component_access(output_name)])
                        for output_name in outputs
                    ],
                }
            }
        return declarations, [_block(meta, statements)], output

    def statement(self, statement, loop_access=None):
        if "MultSubstitution" in statement:
            substitution = deepcopy(statement["MultSubstitution"])
            declarations, statements, right = self.expression(
                substitution["rhe"], loop_access
            )
            left_values = substitution["lhe"].get("Tuple", {}).get("values", [])
            if right is None and not left_values:
                return _block(substitution["meta"], statements), declarations, [], []
            right_values = right.get("Tuple", {}).get("values", []) if right else []
            if len(left_values) != len(right_values):
                raise UnsupportedSyntaxError("Tuple assignment arity mismatch")
            for left, value in zip(left_values, right_values):
                variable = left.get("Variable")
                if variable is None:
                    raise UnsupportedSyntaxError("Unsupported tuple assignment target")
                statements.append(
                    _substitution(
                        substitution["meta"],
                        variable["name"],
                        variable["access"],
                        substitution["op"],
                        value,
                    )
                )
            return _block(substitution["meta"], statements), declarations, [], []

        if "Substitution" in statement:
            substitution = deepcopy(statement["Substitution"])
            declarations, statements, right = self.expression(
                substitution["rhe"], loop_access
            )
            if substitution["var"] == "_":
                replacement = _block(substitution["meta"], statements)
            elif right is None:
                raise UnsupportedSyntaxError("Output-free anonymous component used as a value")
            else:
                substitution["rhe"] = right
                statements.append({"Substitution": substitution})
                replacement = (
                    {"Substitution": substitution}
                    if len(statements) == 1
                    else _block(substitution["meta"], statements)
                )
            return replacement, declarations, [], []

        if "InitializationBlock" in statement:
            value = deepcopy(statement["InitializationBlock"])
            declarations, variables, prefixes = [], [], []
            lowered = []
            for child in value["initializations"]:
                new_child, comps, vars_, pre = self.statement(child, loop_access)
                lowered.append(new_child)
                declarations.extend(comps)
                variables.extend(vars_)
                prefixes.extend(pre)
            value["initializations"] = lowered
            return {"InitializationBlock": value}, declarations, variables, prefixes

        if "Block" in statement:
            value = deepcopy(statement["Block"])
            declarations, variables, prefixes = [], [], []
            lowered = []
            for child in value["stmts"]:
                new_child, comps, vars_, pre = self.statement(child, loop_access)
                lowered.append(new_child)
                declarations.extend(comps)
                variables.extend(vars_)
                prefixes.extend(pre)
            value["stmts"] = lowered
            return {"Block": value}, declarations, variables, prefixes

        if "IfThenElse" in statement:
            value = deepcopy(statement["IfThenElse"])
            value["if_case"], comps, vars_, prefixes = self.statement(
                value["if_case"], loop_access
            )
            all_comps, all_vars, all_prefixes = list(comps), list(vars_), list(prefixes)
            if value.get("else_case") is not None:
                value["else_case"], comps, vars_, prefixes = self.statement(
                    value["else_case"], loop_access
                )
                all_comps.extend(comps)
                all_vars.extend(vars_)
                all_prefixes.extend(prefixes)
            return {"IfThenElse": value}, all_comps, all_vars, all_prefixes

        if "While" in statement:
            value = deepcopy(statement["While"])
            meta = value["meta"]
            start = meta["start"]
            text = self.template_sources.get(self.template_name)
            line = text.count("\n", 0, start) + 1 if text is not None else 1
            counter = f"anon_var_{line}_{start}"
            counter_expression = _variable(meta, counter)
            body, comps, vars_, prefixes = self.statement(value["stmt"], counter_expression)
            if comps:
                vars_.insert(0, _declaration(meta, "Var", counter))
                prefixes.append(
                    _substitution(meta, counter, [], "AssignVar", _number(meta, 0))
                )
                increment = {
                    "InfixOp": {
                        "meta": deepcopy(meta),
                        "infix_op": "Add",
                        "lhe": _variable(meta, counter),
                        "rhe": _number(meta, 1),
                    }
                }
                body = _block(
                    meta,
                    [body, _substitution(meta, counter, [], "AssignVar", increment)],
                )
            value["stmt"] = body
            return {"While": value}, comps, vars_, prefixes

        return deepcopy(statement), [], [], []

    def template(self, template):
        self.template_name = template["name"]
        body = template["body"]["Block"]
        lowered, components, variables, prefixes = [], [], [], []
        for statement in body["stmts"]:
            new_statement, comps, vars_, pre = self.statement(statement)
            lowered.append(new_statement)
            components.extend(comps)
            variables.extend(vars_)
            prefixes.extend(pre)
        body["stmts"] = [
            _initialization_block(body["meta"], "Var", variables),
            _initialization_block(body["meta"], "Component", components),
            *prefixes,
            *lowered,
        ]


def lower_anonymous_components(data, template_sources=None):
    """Mutate an AstBuilder program into the ordinary component subset CirTV models."""

    templates = [item["Template"] for item in data["definitions"] if "Template" in item]
    io = {template["name"]: _template_io(template) for template in templates}
    lowerer = _Lowerer(io, template_sources)
    for template in templates:
        lowerer.template(template)
    return data
