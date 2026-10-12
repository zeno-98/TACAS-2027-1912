import json
import os

from tree_sitter_languages import get_parser

from Model.CPPWitnessCalculator.AST import ASTNode, validate_cpp_tree
from Model.CPPWitnessCalculator.CircuitElement import CPPConstant, CPPSignal
from Model.CPPWitnessCalculator.Interpreter import Interpreter
from Model.Main.DealDat import deal_dat
from Model.Types import ASTMapping
from Tools.Errors import ArtifactMappingError
from Tools.ExpandedCVC5 import ExpandedCVC5
from Tools.Logging import log_message
from Tools.Symbolic import as_field


class CPPModeler:
    def __init__(
        self, cpp_path: str, dat_path: str, solver: ExpandedCVC5, cpp_json_path: str = None
    ):
        self.solver = solver
        self.config = solver.config
        self.P = solver.prime()
        self.Rr = solver.Rr()

        with open(cpp_path, "rb") as f:
            src = f.read()

        parser = get_parser("cpp")
        tree = parser.parse(src)

        validate_cpp_tree(tree.root_node)
        self._source = src
        self.__ast_json = self._make_ast_view(tree.root_node)

        if self.config.record_cpp_json:
            if cpp_json_path is not None:
                with open(cpp_json_path, "w", encoding="utf-8") as f:
                    json.dump(self.export_ast(self.__ast_json), f, ensure_ascii=False, indent=2)

        self.cppTerms = list()
        self.fr_functions = set()
        self.signalList = list()
        self.circuitConstants = list()
        self.functionTable = None
        self.templateInsId2IOSignalInfo = None
        self.listOfTemplateMessages = list()

        self.init_function_data()
        self.init_signal_data()
        self.init_data(dat_path)
        self.init_component_memory()
        self.init_function_table()
        self.interpreter = Interpreter(self)

    def add_signal_assignment(self, signal: CPPSignal, value):
        term = self.solver.mkFFTerm_Eq(signal.toSmt(), as_field(value, self.solver))
        self.cppTerms.append(term)

    def add_term(self, term):
        self.cppTerms.append(term)

    def build(self):
        self.interpreter.run_simulation()

    def get_terms(self):
        return self.cppTerms

    def get_signals(self):
        return self.signalList

    def init_signal_data(self):
        if not self.functionDict:
            log_message("warning: Please run init_function_data() before init_signal_data().")
            return

        total_signals = self._get_return_value_from_function("get_total_signal_no", 0)
        input_start = self._get_return_value_from_function("get_main_input_signal_start", 0)
        input_count = self._get_return_value_from_function("get_main_input_signal_no", 0)

        self.signalList = list()
        for i in range(total_signals):
            is_input = False
            if input_start <= i < input_start + input_count:
                is_input = True
            signal = CPPSignal(i, is_input, self)
            self.signalList.append(signal)

    def init_data(self, dat_path: str):
        hash_num = self._get_return_value_from_function("get_size_of_input_hashmap", 0)
        witness_num = self._get_return_value_from_function("get_size_of_witness", 0)
        constant_num = self._get_return_value_from_function("get_size_of_constants", 0)
        io_map_size = self._get_return_value_from_function("get_size_of_io_map", 0)
        constantList, templateInsId2IOSignalInfo, self.witness_map = deal_dat(
            dat_path,
            hash_num,
            witness_num,
            constant_num,
            io_map_size,
            self.P,
            self.Rr,
            config=self.config,
        )
        for value in constantList:
            constant = CPPConstant(value)
            self.circuitConstants.append(constant)
        self.templateInsId2IOSignalInfo = templateInsId2IOSignalInfo

    def validate_witness_map(self, sym_data):
        expected = {0: 0}
        for name, info in sym_data.items():
            signal_id, witness_id = info[:2]
            if witness_id < 0:
                continue
            if witness_id in expected and expected[witness_id] != signal_id:
                raise ArtifactMappingError(
                    f"Conflicting Sym entries for witness {witness_id}: {name}"
                )
            expected[witness_id] = signal_id
        if set(expected) != set(range(len(self.witness_map))):
            raise ArtifactMappingError("Witness map length/coverage disagrees with Sym")
        for index, signal_id in enumerate(self.witness_map):
            if signal_id >= len(self.signalList) or signal_id != expected[index]:
                raise ArtifactMappingError(
                    f"witness2SignalList[{index}]={signal_id}, expected {expected[index]} from Sym"
                )

    def init_component_memory(self):
        if not self.functionDict:
            log_message("warning: Please run init_function_data() before init_component_memory().")
            return

        num_components = self._get_return_value_from_function("get_number_of_components", 0)

        self.componentMemory = [None] * num_components

    def init_function_table(self):
        if not self.__ast_json:
            log_message("AST JSON not available for _functionTable parsing.")
            return

        for top_level_node in self.__ast_json.get("children", []):
            if top_level_node.get("type") == "declaration":
                init_declarator = self._find_node_by_type(top_level_node, "init_declarator")
                if not init_declarator:
                    continue
                array_declarator = self._find_node_by_type(init_declarator, "array_declarator")
                if not array_declarator:
                    continue

                identifier_node = self._find_node_by_type(array_declarator, "identifier")

                if identifier_node and identifier_node.get("text") == "_functionTable":
                    initializer_list = self._find_node_by_type(init_declarator, "initializer_list")

                    if initializer_list:
                        func_names = []
                        for item_node in initializer_list.get("children", []):
                            if item_node.get("type") == "identifier":
                                func_names.append(item_node.get("text"))

                        self.functionTable = func_names
                        return

    def _get_return_value_from_function(self, func_name: str, default_value: int) -> int:
        func_node = self.functionDict.get(func_name)
        if not func_node:
            log_message(
                f"fail to get return value from function '{func_name}', use default {default_value}"
            )
            return default_value

        return_value_node = self._find_return_value(func_node)
        if return_value_node and return_value_node.get("type") == "number_literal":
            try:
                return int(return_value_node.get("text", str(default_value)))
            except (ValueError, TypeError):
                return default_value
        return default_value

    def _find_main_component_soffset(self) -> int | None:
        run_node = self.functionDict.get("run")
        if not run_node:
            return None

        create_call_node = self._find_node_by_type(run_node, "call_expression")
        if create_call_node:
            children = create_call_node.get("children", [])
            if len(children) > 1 and children[1].get("type") == "argument_list":
                arg_list = children[1].get("children", [])

                args = [arg for arg in arg_list if arg.get("is_named")]
                if args and args[0].get("type") == "number_literal":
                    try:
                        return int(args[0].get("text"))
                    except (ValueError, TypeError):
                        return None
        return None

    def _find_node_by_type(self, start_node: ASTMapping, target_type: str) -> ASTMapping | None:

        if start_node is None:
            return None
        if start_node.get("type") == target_type:
            return start_node
        for child in start_node.get("children", []):
            found = self._find_node_by_type(child, target_type)
            if found:
                return found
        return None

    def _find_return_value(self, node_json: ASTMapping) -> ASTMapping | None:
        if node_json is None:
            return None
        if node_json.get("type") == "return_statement":
            children = node_json.get("children", [])
            if len(children) > 1 and children[0].get("type") == "return":
                return children[1]
            elif len(children) > 0:
                return children[0]
        for child in node_json.get("children", []):
            found_node = self._find_return_value(child)
            if found_node:
                return found_node
        return None

    def _make_ast_view(self, node, **kwargs):
        return ASTNode(node, self._source)

    @staticmethod
    def export_ast(node):

        return {
            key: ([CPPModeler.export_ast(v) for v in value] if key == "children" else value)
            for key, value in node.items()
            if key != "fields"
        } | {"text": node["text"]}

    def init_function_data(self):
        self.functionDict = dict()
        if self.__ast_json:
            self._traverse_for_functions(self.__ast_json)
        else:
            log_message("AST JSON is empty, cannot init function data. Please run buildCPP first.")

    def _traverse_for_functions(self, node_json):

        if node_json is None:
            return

        if node_json.get("type") == "function_definition":
            function_name = None
            for child in node_json.get("children", []):
                if child and child.get("type") == "function_declarator":
                    for decl_child in child.get("children", []):
                        if decl_child and decl_child.get("type") == "identifier":
                            function_name = decl_child.get("text")
                            break
                if function_name:
                    break

            if function_name:
                self.functionDict[function_name] = node_json

        for child in node_json.get("children", []):
            self._traverse_for_functions(child)

    def save_ast_json(self, CPP_path: str):
        dir_name = os.path.basename(os.path.dirname(CPP_path))
        output_dir = os.path.join(os.path.dirname(CPP_path), dir_name)
        os.makedirs(output_dir, exist_ok=True)
        output_file = os.path.join(output_dir, f"{dir_name}{len(os.listdir(output_dir)) + 1}.json")
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(self.export_ast(self.__ast_json), f, ensure_ascii=False, indent=2)
        log_message("save cpp ast")

    def __str__(self):
        return "CPPModeler"


    mk_signal_assignment_trem = add_signal_assignment
    saveCPPData = save_ast_json
