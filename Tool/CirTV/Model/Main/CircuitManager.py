import json
import os
import re
import shutil
import subprocess
import time

from cvc5 import Kind

from Model.CircomSourceCode.CircomBuildinWords import CBW
from Model.CircomSourceCode.Component import Component
from Model.Config import VerificationConfig, compare_versions
from Model.CPPWitnessCalculator.CPPModeler import CPPModeler
from Model.Main.ComponentComputation import ComponentComputation, SignalPair
from Model.Main.DealCircomRaw import get_public_input
from Model.Main.DealSym import SymDataDic
from Model.Main.Results import VerificationResult
from Model.Main.SourcePreparation import AST_BUILDER_VERSION, prepare_ast_source
from Model.CircomSourceCode.SyntaxSugar import lower_anonymous_components
from Model.R1CS.R1CSBinaryDealer import parse_r1cs_header
from Model.R1CS.R1CSDealer import R1CSDealer
from Tools.Errors import (
    ArtifactMappingError,
    ModelingError,
    ResourceLimitError,
    SolverUnknownError,
    UncompiledCircuitError,
    UnexpectedCPPWitnessParsingError,
    UnsupportedSyntaxError,
    WitnessComputationError,
    WitnessIndexError,
)
from Tools.ExpandedCVC5 import ExpandedCVC5
from Tools.Logging import log_message
from Tools.Provenance import write_provenance


class CircuitTerms:
    def __init__(
        self,
        main_component,
        compiled_compute_terms,
        compiled_constraint_terms,
        compiled_constraint_terms_independent,
        compiled_substitutions_terms,
        variable_dic,
        r1cs_dealer=None,
    ):
        self.main_component = main_component
        self.input_signals_dic = main_component.get_input_signals_dic()
        self.output_signals_dic = main_component.get_output_signals_dic()
        self.all_signals_dic = main_component.get_all_signals_dic()
        self.computation_terms = main_component.get_all_computation_terms()
        self.constraint_terms = main_component.get_all_constraint_terms()
        self.compiled_computation_terms = compiled_compute_terms
        self.compiled_constraint_terms = compiled_constraint_terms
        self._independent_terms = compiled_constraint_terms_independent
        self._r1cs_dealer = r1cs_dealer
        self.compiled_substitution_terms = compiled_substitutions_terms
        self._variable_dic = variable_dic

    @property
    def compiled_constraint_terms_independent(self):
        if self._r1cs_dealer is not None:
            return self._r1cs_dealer.get_constraint_independent_terms()[0]
        return self._independent_terms

    @property
    def variable_dic(self):
        if self._r1cs_dealer is not None:
            return self._r1cs_dealer.get_constraint_independent_terms()[1]
        return self._variable_dic


"""
a class to manage a circom circuit, each object maintains an instance of a circom circuit
includes：
raw_path
circuit_name
case_temp_path
exp_slv
information
"""


class CircuitManager:
    temp_file_dir = "./temp_file"
    ast_builder_path = "./dependence/AstBuilder"
    compiler_path = "./dependence/circom"
    perf_key_order = [
        "File Name",
        "Compile Passed",
        "template instances",
        "AST Generating Time",
        "AST Processing Time",
        "R1CS Processing Time",
        "C++ Processing Time",
        "signal num",
        "signal num in witness",
        "Circom Code Constraint Num",
        "R1CS Constraint Num",
        "Completeness Checking Time",
        "Soundness Checking Time",
        "Constraint Equality Checking Time",
        "Constraint Equivalence",
        "Circom Code Computation Num",
        "C++ Computation Num",
        "Computation Equality Checking Time",
        "Computation Equivalence",
        "Verification Status",
        "Diagnostic",
        "Peak Memory KiB",
        "Solver Timeout ms",
        "Process Timeout s",
        "Provenance File",
    ]
    signal_classification_perf_keys = [
        "Signal Classification Processing Time",
        "Signal Classification Consistency Checking Time",
        "Signal Classification Consistency",
    ]
    deprecated_perf_columns = {"Case Name"}

    @staticmethod
    def get_perf_key_order(config=None):
        config = config or VerificationConfig()
        keys = list(CircuitManager.perf_key_order)
        if config.record_signal_classification:
            insert_at = keys.index("signal num in witness") + 1
            keys[insert_at:insert_at] = CircuitManager.signal_classification_perf_keys
        return keys

    @staticmethod
    def set_temp_file_dir(path):
        CircuitManager.temp_file_dir = path

    @staticmethod
    def set_ast_builder_path(path):
        CircuitManager.ast_builder_path = path

    @staticmethod
    def set_compiler_path(path):
        CircuitManager.compiler_path = path

    def __init__(self, raw_path, exp_slv: ExpandedCVC5):
        self.__raw_path = raw_path
        self.__circuit_name = os.path.splitext(os.path.basename(raw_path))[0]
        self.__case_temp_path = f"{CircuitManager.temp_file_dir}/{self.__circuit_name}"
        self.__exp_slv = exp_slv
        self.config = exp_slv.config
        self._ast_builder_path = CircuitManager.ast_builder_path
        self._compiler_path = CircuitManager.compiler_path
        if not os.path.exists(CircuitManager.temp_file_dir) or not os.path.isdir(
            CircuitManager.temp_file_dir
        ):
            os.makedirs(CircuitManager.temp_file_dir)
        self.__compile_pass = False
        self.__information = None
        self.__input_signals = None
        self.__output_signals = None
        self.__inter_signals = None
        self.__public_IO_signals = None
        self.__cpp_signals = None
        self.__sym_data = None
        self.__R1CS_head_info = None
        self.__compile_output_text = ""
        self.__compile_output_info = {}
        self.component_num = None
        self.constraints_num = None
        self.result = VerificationResult()
        self.component_checks = []
        self.constraint_checks = {}
        self.progress_callback = None
        self.metrics = {}
        self.perf_data = {key: "N/A" for key in CircuitManager.get_perf_key_order(self.config)}
        self.perf_data["File Name"] = self.__circuit_name
        self.perf_data["Compile Passed"] = False
        self.perf_data["Diagnostic"] = ""
        log_message(f"=============== {self.__circuit_name} ===============")

    @property
    def name(self):
        return self.__circuit_name

    def set_perf_data(self, key, value):
        self.metrics[key] = value
        if isinstance(value, float):
            if "Time" in key:
                value = f"{value:.4f}"
            else:
                value = f"{value:.4f}"
        self.perf_data[key] = value

    @staticmethod
    def append_perf_data_to_csv(csv_path, perf_data):
        from Model.Main.Reporting import append_perf_data_to_csv

        append_perf_data_to_csv(csv_path, perf_data, CircuitManager.deprecated_perf_columns)

    def comp_constraint_num(self, cpp_path):
        with open(cpp_path, "r") as file:
            for line in file:
                match_components = re.match(
                    r"uint get_number_of_components\(\) \{return (\d+);\}", line
                )
                if match_components:
                    self.component_num = int(match_components.group(1))

                match_constants = re.match(
                    r"uint get_size_of_constants\(\) \{return (\d+);\}", line
                )
                if match_constants:
                    self.constraints_num = int(match_constants.group(1))
                    break

    def pick_information(self, run_time_data=None):
        if run_time_data is None:
            run_time_data = list()

        log_message("-- GENERATING AST FILE --")
        start_time = time.time()
        ast_path = f"{self.__case_temp_path}/ast.json"
        ast_source_path, rewritten_versions, template_sources = prepare_ast_source(
            self.__raw_path, f"{self.__case_temp_path}/ast_sources"
        )
        if rewritten_versions:
            versions = ", ".join(sorted(set(rewritten_versions.values())))
            log_message(
                "AST compatibility copy: rewrote Circom pragma version(s) "
                f"{versions} to {AST_BUILDER_VERSION}"
            )
        build_ast_cmd = [self._ast_builder_path, str(ast_source_path), ast_path]
        ast_result = subprocess.run(
            build_ast_cmd,
            capture_output=True,
            text=True,
            timeout=self.config.process_timeout_seconds,
        )
        if not os.path.isfile(ast_path):
            ast_diagnostic = " ".join(
                part.strip()
                for part in (ast_result.stdout or "", ast_result.stderr or "")
                if part.strip()
            )
            raise ModelingError(
                "AST builder produced no AST after pragma compatibility preparation"
                + (f" ({ast_diagnostic})" if ast_diagnostic else "")
            )
        end_time = time.time()
        AST_generate_time = end_time - start_time
        log_message(f"AST Generating Time: {AST_generate_time:.4f} s")
        self.set_perf_data("AST Generating Time", AST_generate_time)

        start_time = time.time()

        try:
            main_component = CircuitManager.deal_ast(
                ast_path, self.__exp_slv, template_sources=template_sources
            )
            all_signals_dic = main_component.get_all_signals_dic()
            total_signal_num = len(all_signals_dic)
            self.set_perf_data("signal num", total_signal_num)

            self.__input_signals = set(main_component.get_input_signals_dic().values())
            self.__output_signals = set(main_component.get_output_signals_dic().values())
            self.__inter_signals = (
                set(main_component.get_all_signals_dic().values())
                - self.__input_signals
                - self.__output_signals
            )

            self.__public_IO_signals = dict(main_component.get_output_signals_dic())
            public_input_signal_name_list = get_public_input(self.__raw_path)
            input_signal_dict = main_component.get_input_signals_dic()
            for signal_name in public_input_signal_name_list:
                signal = input_signal_dict.get(signal_name, None)
                if signal is not None:
                    self.__public_IO_signals[signal_name] = signal
        except Exception as e:
            err_msg = str(e).lower()
            unsupported_patterns = (
                "unsupported",
                "unsolved item",
                "not an element of",
                "unsupported main args types",
                "exceptions must derive from baseexception",
            )
            if any(p in err_msg for p in unsupported_patterns):
                raise UnsupportedSyntaxError(
                    f"Unsupported syntax in AST parsing. Detection terminated. ({e})"
                ) from e
            raise

        end_time = time.time()
        AST_processing_time = end_time - start_time
        log_message(f"AST Processing Time: {AST_processing_time:.4f} s")
        self.set_perf_data("AST Processing Time", AST_processing_time)

        sym_path = f"{self.__case_temp_path}/{self.__circuit_name}.sym"
        all_signals = list(all_signals_dic.values())
        sym_data_dic = SymDataDic(sym_path, all_signals, self.__exp_slv.FF_number(1))

        start_time = time.time()
        constraints_path = f"{self.__case_temp_path}/{self.__circuit_name}_constraints.json"
        substitutions_path = f"{self.__case_temp_path}/{self.__circuit_name}_substitutions.json"
        R1CS_binary_path = f"{self.__case_temp_path}/{self.__circuit_name}.r1cs"
        cons_dealer = R1CSDealer(
            exp_slv=self.__exp_slv,
            sym_data_dic=sym_data_dic,
            constraints_path=constraints_path,
            substitutions_path=substitutions_path,
        )

        log_message("-- DEALING R1CS FILE --")
        compiled_constraint_terms = cons_dealer.get_constraint_terms()
        compiled_constraint_terms_independent, variable_dic = None, None
        compiled_substitutions_terms = cons_dealer.get_substitution_terms()

        self.__sym_data = self._deal_sym_info()
        witness_signal_num = sum(
            1 for signal in all_signals if self.__sym_data[signal.sym_name][1] != -1
        )
        log_message(f"total signal num : {total_signal_num}")
        log_message(f"signal num in witness : {witness_signal_num}")
        self.set_perf_data("signal num in witness", witness_signal_num)

        end_time = time.time()
        R1CS_processing_time = end_time - start_time
        log_message(f"R1CS Processing Time: {R1CS_processing_time:.4f} s")
        self.set_perf_data("R1CS Processing Time", R1CS_processing_time)

        compiled_compute_terms, Cpp_Processing_Time = self._build_cpp_model()

        signal_classification_processing_Time = None
        if self.config.record_signal_classification:
            log_message("-- DEALING SIGNAL CLASSIFICATION --")
            start_time = time.time()
            self.__R1CS_head_info = parse_r1cs_header(R1CS_binary_path, self.__exp_slv.prime())
            end_time = time.time()
            signal_classification_processing_Time = end_time - start_time
            log_message(
                f"Signal Classification Processing Time: {signal_classification_processing_Time:.4f} s"
            )
            self.set_perf_data(
                "Signal Classification Processing Time", signal_classification_processing_Time
            )

        cpp_time_field = (
            f"{Cpp_Processing_Time:.4f}" if Cpp_Processing_Time is not None else "SKIPPED"
        )
        signal_class_time_field = (
            f"{signal_classification_processing_Time:.4f}"
            if signal_classification_processing_Time is not None
            else "SKIPPED"
        )
        run_time_data.append(
            f"{AST_generate_time:.4f}\t{AST_processing_time:.4f}\t{R1CS_processing_time:.4f}\t"
            f"{cpp_time_field}\t{signal_class_time_field}"
        )

        self.__information = CircuitTerms(
            main_component,
            compiled_compute_terms,
            compiled_constraint_terms,
            compiled_constraint_terms_independent,
            compiled_substitutions_terms,
            variable_dic,
            cons_dealer,
        )
        if self.config.check_computation:
            from Model.Main.ComputationConstants import finalize_computation_constants

            start = time.perf_counter()

            self.__information.computation_terms = finalize_computation_constants(
                self.__exp_slv, self.__information.computation_terms
            )
            self.__information.compiled_computation_terms = finalize_computation_constants(
                self.__exp_slv, self.__information.compiled_computation_terms
            )
            self.set_perf_data("Computation Constant Finalization Time", time.perf_counter() - start)
        return self.__information

    def _build_cpp_model(self):
        log_message("-- DEALING C++ FILE --")
        start_time = time.perf_counter()
        need_cpp_modeling = self.config.check_computation or self.config.skip_only_smt
        if need_cpp_modeling:
            cpp_path = (
                f"{self.__case_temp_path}/{self.__circuit_name}_cpp/{self.__circuit_name}.cpp"
            )
            dat_path = (
                f"{self.__case_temp_path}/{self.__circuit_name}_cpp/{self.__circuit_name}.dat"
            )

            CPP_Json_path = (
                f"{self.__case_temp_path}/{self.__circuit_name}_cpp/{self.__circuit_name}.json"
            )
            try:
                cppModeler = CPPModeler(cpp_path, dat_path, self.__exp_slv, CPP_Json_path)
                if self.config.record_cpp_json:
                    cppModeler.save_ast_json(cpp_path)
                cppModeler.validate_witness_map(self.__sym_data)
                cppModeler.build()
                self.set_perf_data(
                    "Provenance File",
                    write_provenance(
                        cpp_path,
                        cppModeler.fr_functions,
                        self.config.compiler_version,
                        self.__exp_slv.prime(),
                    ),
                )
                compiled_compute_terms = cppModeler.get_terms()
                self.__cpp_signals = cppModeler.get_signals()
            except WitnessComputationError:
                raise
            except IndexError as e:
                raise WitnessIndexError(
                    f"C++ witness index error; computation equivalence violated: {e}"
                ) from e
            except TypeError as e:
                err_msg = str(e)
                if "while loop condition" in err_msg and "path explosion" in err_msg:
                    raise UnsupportedSyntaxError(
                        "Unsupported syntax: while loop condition is not a Boolean expression "
                        "(non-deterministic iteration count). Detection terminated."
                    ) from e
                raise UnexpectedCPPWitnessParsingError(
                    "Previously unseen C++ witness calculator parsing error: "
                    f"{type(e).__name__}: {e}"
                ) from e
            except (
                ArtifactMappingError,
                ModelingError,
                ResourceLimitError,
                SolverUnknownError,
                UnsupportedSyntaxError,
                NotImplementedError,
                MemoryError,
            ):
                raise
            except Exception as e:
                raise UnexpectedCPPWitnessParsingError(
                    "Previously unseen C++ witness calculator parsing error: "
                    f"{type(e).__name__}: {e}"
                ) from e
        else:
            compiled_compute_terms = []
            Cpp_Processing_Time = None
            log_message("C++ Processing Time: SKIPPED (CHECK_COMPUTATION=False)")
            self.set_perf_data("C++ Processing Time", "SKIPPED")

        if need_cpp_modeling:
            end_time = time.perf_counter()
            Cpp_Processing_Time = end_time - start_time
            log_message(f"C++ Processing Time: {Cpp_Processing_Time:.4f} s")
            self.set_perf_data("C++ Processing Time", Cpp_Processing_Time)

        return compiled_compute_terms, Cpp_Processing_Time

    def _deal_sym_info(self):
        sym_path = f"{self.__case_temp_path}/{self.__circuit_name}.sym"
        result = dict()
        with open(sym_path, "r", encoding="utf-8") as f:
            for lineno, raw in enumerate(f, 1):
                line = raw.strip()
                if not line:
                    continue
                line = line.replace("，", ",")
                parts = [p.strip() for p in line.split(",") if p.strip() != ""]
                if len(parts) < 4:
                    raise ValueError(f"line {lineno} has less than 4 columns: {raw!r}")
                key = parts[-1]
                try:
                    a, b, c = int(parts[0]), int(parts[1]), int(parts[2])
                except ValueError as e:
                    raise ValueError(
                        f"line {lineno} has non-integer in first three columns: {raw!r}"
                    ) from e
                result[key] = (a, b, c)
        return result

    @property
    def circuitTerms(self):
        if self.__compile_pass:
            return self.__information
        else:
            raise UncompiledCircuitError(self.__circuit_name)

    @property
    def compile_output_text(self):
        return self.__compile_output_text

    @property
    def compile_output_info(self):
        return self.__compile_output_info

    def _extract_compile_main_info(self, output_text):
        lines = []
        for raw_line in output_text.splitlines():
            clean_line = re.sub(r"\x1B\[[0-?]*[ -/]*[@-~]", "", raw_line).strip()
            if clean_line:
                lines.append(clean_line)
        warning_lines = [line for line in lines if re.search(r"\bwarning\b", line, re.IGNORECASE)]
        error_lines = [line for line in lines if re.search(r"\berror\b", line, re.IGNORECASE)]
        template_instances = None
        component_instances = None
        for line in lines:
            match = re.search(r"template instances\s*[:=]\s*(\d+)", line, re.IGNORECASE)
            if match:
                template_instances = int(match.group(1))
            match = re.search(r"component instances?\s*[:=]\s*(\d+)", line, re.IGNORECASE)
            if match:
                component_instances = int(match.group(1))
            if template_instances is not None and component_instances is not None:
                break
        info_keywords = (
            "template",
            "component",
            "constraint",
            "signal",
            "witness",
            "public",
            "private",
            "prime",
            "simplification",
            "written",
            "generated",
        )
        important_lines = []
        seen = set()
        for line in lines:
            lower_line = line.lower()
            if (
                line in error_lines
                or line in warning_lines
                or any(k in lower_line for k in info_keywords)
            ):
                if line not in seen:
                    seen.add(line)
                    important_lines.append(line)
        return {
            "line_count": len(lines),
            "warning_count": len(warning_lines),
            "error_count": len(error_lines),
            "template_instances": template_instances,
            "component_instances": component_instances,
            "warnings": warning_lines,
            "errors": error_lines,
            "important_lines": important_lines,
        }

    def compile_case(self, version, polish, prime_name):
        if os.path.exists(self.__case_temp_path) and os.path.isdir(self.__case_temp_path):
            shutil.rmtree(self.__case_temp_path)
        os.makedirs(self.__case_temp_path)

        log_message("-- COMPILING CIRCUIT --")


        if compare_versions(version, "2.0.6") == -1:
            compile_cmd = [
                self._compiler_path + version,
                f"--{polish}",
                self.__raw_path,
                "--r1cs",
                "--sym",
                "--c",
                "--json",
                "-o",
                self.__case_temp_path,
            ]
        elif compare_versions(version, "2.1.8") == -1:
            compile_cmd = [
                self._compiler_path + version,
                "--O0",
                self.__raw_path,
                "--prime",
                prime_name,
                "--r1cs",
                "--sym",
                "--c",
                "--json",
                "-o",
                self.__case_temp_path,
            ]
        else:
            compile_cmd = [
                self._compiler_path + version,
                f"--{polish}",
                self.__raw_path,
                "--prime",
                prime_name,
                "--r1cs",
                "--sym",
                "--c",
                "--json",
                "--simplification_substitution",
                "-o",
                self.__case_temp_path,
            ]

        result = subprocess.run(
            compile_cmd, capture_output=True, text=True, timeout=self.config.process_timeout_seconds
        )
        stdout_text = result.stdout or ""
        stderr_text = result.stderr or ""
        output_text = "\n".join(part for part in [stdout_text.strip(), stderr_text.strip()] if part)

        self.__compile_output_text = output_text
        self.__compile_output_info = self._extract_compile_main_info(output_text)
        self.set_perf_data(
            "template instances",
            self.__compile_output_info.get("template_instances", "N/A")
            if self.__compile_output_info.get("template_instances") is not None
            else "N/A",
        )


        if self.__compile_output_info.get("important_lines"):
            for line in self.__compile_output_info["important_lines"][:20]:
                log_message(line)

        if result.returncode == 0:
            self.__compile_pass = True
            self.set_perf_data("Compile Passed", True)
            return True
        else:
            self.set_perf_data("Compile Passed", False)
            log_message("Compilation failed")
            return False

    def generate_mapping_property(self):
        input_terms = list()
        other_terms = list()
        for signal in self.__information.all_signals_dic.values():
            cpp_signal_info = self.__sym_data[signal.sym_name]
            if cpp_signal_info is None:
                raise KeyError(f"can not find signal {signal.sym_name} in cpp!")
            cpp_signal = self.__cpp_signals[cpp_signal_info[0]]
            term = self.__exp_slv.mkFFTerm_Eq(signal.toSmt(), cpp_signal.toSmt())

            if signal.is_main_input:
                input_terms.append(term)
                if self.config.binary_input:
                    eq_zero = self.__exp_slv.mkFFTerm_Eq(signal.toSmt(), self.__exp_slv.FF_zero())
                    eq_one = self.__exp_slv.mkFFTerm_Eq(signal.toSmt(), self.__exp_slv.FF_one())
                    binary_require = self.__exp_slv.mkBool_Or(eq_zero, eq_one)
                    input_terms.append(binary_require)
            else:
                if signal.is_assigned != cpp_signal.is_assigned():
                    if self.config.require_assignment_consistency:
                        raise ValueError(
                            f"assignment situation for signal {signal.sym_name} is not instant in Circom and Witness calculator"
                        )
                if (
                    signal.is_assigned
                    and cpp_signal.is_assigned()
                    and self.__sym_data[signal.sym_name][1] > -1
                ):
                    other_terms.append(term)
        return input_terms, other_terms

    def get_main_info(self):
        return [
            len(self.__information.constraint_terms),
            len(self.__information.compiled_constraint_terms),
            len(self.__information.computation_terms),
            len(self.__information.compiled_computation_terms),
        ]

    def check_constraint_equality(self, skip_smt_solve=False):
        total_start_time = time.time()
        completeness_time = "N/A"
        soundness_time = "N/A"
        num1 = len(self.__information.constraint_terms)
        num2 = len(self.__information.compiled_constraint_terms)
        num3 = len(self.__information.compiled_substitution_terms)
        log_message(f"circom code constraint num : {num1}")
        log_message(f"R1CS constraint num : {num2}")
        log_message(f"substitution terms num : {num3}")
        self.set_perf_data("Circom Code Constraint Num", num1)
        self.set_perf_data("R1CS Constraint Num", num2)

        circom_constraint = self.__exp_slv.associativeForm(self.__information.constraint_terms)
        compiled_constraint = self.__exp_slv.associativeForm(
            self.__information.compiled_constraint_terms
        )
        all_signals = list(self.__information.all_signals_dic.values())

        if skip_smt_solve:
            total_end_time = time.time()
            self.set_perf_data("Completeness Checking Time", "SKIPPED")
            self.set_perf_data("Soundness Checking Time", "SKIPPED")
            self.set_perf_data(
                "Constraint Equality Checking Time", total_end_time - total_start_time
            )
            self.set_perf_data("Constraint Equivalence", "SKIPPED")
            log_message("Constraint SMT solving skipped (NR/NC skip-only-SMT mode).")
            return "SKIPPED"

        if self.config.constraint_mode == "hybrid":
            from Model.Constraint.Verifier import ConstraintVerifier
            from Tools.Errors import SolverTimeoutError

            verifier = ConstraintVerifier(
                self.__exp_slv,
                record_dir=f"{self.__case_temp_path}/verification",
                progress=self.progress_callback,
            )
            self.constraint_checks = verifier.report
            try:
                report = verifier.run(
                    self.__information.constraint_terms,
                    self.__information.compiled_constraint_terms,
                    self.__information.compiled_substitution_terms,
                )
                status = report["status"]
                result = (
                    True
                    if status == "VERIFIED"
                    else False
                    if status == "NOT_EQUIVALENT"
                    else status
                )
                self.set_perf_data("Constraint Equivalence", result)
                if status == "TIMEOUT":
                    raise SolverTimeoutError("Shared constraint verification budget exhausted")
                return result
            finally:
                self.set_perf_data("Constraint Mode", "hybrid")
                self.set_perf_data(
                    "Constraint Equality Checking Time", time.time() - total_start_time
                )
                for direction, label in [
                    ("completeness", "Completeness"),
                    ("soundness", "Soundness"),
                ]:
                    data = verifier.report["directions"].get(direction, {})
                    self.set_perf_data(label + " Checking Time", data.get("seconds", "N/A"))


        if num3 == 0:
            result = self.__exp_slv.check_equality(
                circom_constraint, compiled_constraint, all_signals
            )
            log_message(
                "Constraint Equivalence Checked! (completeness/soundness merged, optimized)"
            )
            log_message("Completeness/Soundness Checking Time: MERGED")
        else:
            start_time = time.time()
            completeness = self.__exp_slv.check_implies(
                circom_constraint, compiled_constraint, all_signals
            )
            end_time = time.time()
            RE_time = end_time - start_time
            completeness_time = RE_time
            log_message("Completeness Checked!")
            log_message(f"Completeness Checking Time: {RE_time:.4f} s")

            if completeness:
                start_time = time.time()
                soundness = self.__exp_slv.check_implies_with_settings(
                    compiled_constraint,
                    circom_constraint,
                    self.__information.compiled_substitution_terms,
                    all_signals,
                )
                end_time = time.time()
                RE_time = end_time - start_time
                soundness_time = RE_time

                log_message("Soundness Checked!")
                log_message(f"Soundness Checking Time: {RE_time:.4f} s")
                result = soundness
            else:
                result = False

        total_end_time = time.time()
        self.set_perf_data("Completeness Checking Time", completeness_time)
        self.set_perf_data("Soundness Checking Time", soundness_time)
        self.set_perf_data("Constraint Equality Checking Time", total_end_time - total_start_time)
        self.set_perf_data("Constraint Equivalence", result)

        return result

    def check_compute_equality(self, skip_smt_solve=False):
        input_terms, other_terms = self.generate_mapping_property()

        self.set_perf_data("Computation Mode", self.config.computation_mode)
        if self.config.computation_mode == "component" and not skip_smt_solve:
            return self._check_component_computation(input_terms, other_terms)

        input_equal = self.__exp_slv.associativeForm(input_terms)
        z_vector_equal = self.__exp_slv.associativeForm(other_terms)
        circom_compute = self.__exp_slv.associativeForm(self.__information.computation_terms)
        compiled_compute = self.__exp_slv.associativeForm(
            self.__information.compiled_computation_terms
        )

        num1 = len(self.__information.computation_terms)
        num2 = len(self.__information.compiled_computation_terms)

        log_message(f"circom code computation num : {num1}")
        log_message(f"C++ computation num : {num2}")

        self.set_perf_data("Circom Code Computation Num", num1)
        self.set_perf_data("C++ Computation Num", num2)
        start_time = time.time()

        all_SMTs = list()
        for signal in self.__information.all_signals_dic.values():
            all_SMTs.append(signal.toSmt())
        for signal in self.__cpp_signals:
            all_SMTs.append(signal.toSmt())

        not_witness_eq = self.__exp_slv.mkTerm(Kind.NOT, z_vector_equal)

        exp = self.__exp_slv.mkTerm(
            Kind.AND, input_equal, circom_compute, compiled_compute, not_witness_eq
        )

        if skip_smt_solve:
            end_time = time.time()
            self.set_perf_data("Computation Equality Checking Time", end_time - start_time)
            self.set_perf_data("Computation Equivalence", "SKIPPED")
            log_message("Computation SMT solving skipped (NR/NC skip-only-SMT mode).")
            return "SKIPPED"

        is_satisfy = self.__exp_slv.check_satisfy(exp, all_SMTs)
        result = not is_satisfy

        end_time = time.time()
        self.set_perf_data("Computation Equality Checking Time", end_time - start_time)
        self.set_perf_data("Computation Equivalence", result)

        return result

    def _check_component_computation(self, input_terms, other_terms):
        start = time.perf_counter()
        formulas = list(self.__information.computation_terms) + list(
            self.__information.compiled_computation_terms
        )
        self.set_perf_data("Circom Code Computation Num", len(self.__information.computation_terms))
        self.set_perf_data(
            "C++ Computation Num", len(self.__information.compiled_computation_terms)
        )
        pairs = []
        for signal in self.__information.all_signals_dic.values():
            sid, wid = self.__sym_data[signal.sym_name][:2]
            target = self.__cpp_signals[sid]
            if signal.is_main_input or (signal.is_assigned and target.is_assigned()):
                pairs.append(
                    SignalPair(
                        signal.sym_name,
                        signal.sym_name.rsplit(".", 1)[0],
                        signal.toSmt(),
                        target.toSmt(),
                        signal.is_main_input,
                        wid >= 0,
                    )
                )
        partitioner = None
        self.component_checks = []
        self.set_perf_data("Component Fallback", "")
        self.set_perf_data("Component Fallback Time", 0.0)
        try:
            try:
                partitioner = ComponentComputation(
                    self.__exp_slv, formulas, input_terms, pairs, progress=self.progress_callback
                )
            except ValueError as exc:

                self.set_perf_data("Component Fallback", str(exc))
            if partitioner is not None:
                self.component_checks = partitioner.checks
                result = partitioner.run()
                if result is None:
                    self.set_perf_data("Component Fallback", partitioner.fallback_reason)
            else:
                result = None
            if result is None:
                fallback_start = time.perf_counter()
                try:
                    query = self.__exp_slv.associativeForm(
                        input_terms
                        + formulas
                        + [
                            self.__exp_slv.mkTerm(
                                Kind.NOT, self.__exp_slv.associativeForm(other_terms)
                            )
                        ]
                    )
                    result = not self.__exp_slv.check_satisfy(query)
                finally:
                    self.set_perf_data(
                        "Component Fallback Time", time.perf_counter() - fallback_start
                    )
            self.set_perf_data("Computation Equivalence", result)
            return result
        finally:
            self.set_perf_data("Component Query Count", len(self.component_checks))
            self.set_perf_data(
                "Component SMT Time",
                sum(row.get("smt_seconds", 0.0) for row in self.component_checks),
            )
            self.set_perf_data(
                "Component Normalization Time",
                sum(row.get("normalization_seconds", 0.0) for row in self.component_checks),
            )
            self.set_perf_data(
                "Component SMT Call Count",
                sum(
                    row.get("proof_method", "").startswith("SMT_") for row in self.component_checks
                ),
            )
            self.set_perf_data("Computation Equality Checking Time", time.perf_counter() - start)


    def check_calculate_equality(self):
        return self.check_compute_equality()

    def check_signal_tag_equality(self):
        start_time = time.time()

        public_num = self.__R1CS_head_info["n_public_signals"]
        record = list(range(0, public_num + 1))
        for signal in self.__public_IO_signals.values():
            data = self.__sym_data[signal.sym_name][1]
            if data == -1:
                continue
            else:
                if data <= public_num:
                    record[data] = 0

        result = all(x == 0 for x in record)
        end_time = time.time()
        self.set_perf_data("Signal Classification Consistency Checking Time", end_time - start_time)
        self.set_perf_data("Signal Classification Consistency", result)
        return result

    @staticmethod
    def deal_ast(ast_path, exp_slv, template_sources=None):
        with open(ast_path, "r") as f:
            data = json.load(f)

        lower_anonymous_components(data, template_sources)

        js_definitions = data[CBW.definitions.value]
        exp_slv.context.load_definitions(js_definitions)

        log_message("-- DEALING AST FILE --")

        js_main_component = data[CBW.main_component.value]
        main_component = Component.main_component(js_main_component, exp_slv)

        return main_component

    @staticmethod
    def try_deal_ast(ast_path, exp_slv):
        outcome = True
        log_message("=========== DEALING AST FILE ===========")
        log_message(f"AST PATH : {ast_path}")

        try:
            CircuitManager.deal_ast(ast_path, exp_slv)
        except Exception as e:
            log_message("!!!!!!!! Exception Happened !!!!!!!!")
            log_message(e.with_traceback(None))
            outcome = False

        log_message()
        return outcome

    def print_table_output(self):
        if not self.config.table_output:
            return

        for key in CircuitManager.get_perf_key_order(self.config):
            log_message(f"{key}: {self.perf_data.get(key, 'N/A')}")
