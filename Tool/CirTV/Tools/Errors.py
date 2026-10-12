


class SolverUnknownError(RuntimeError):
    """The solver could not decide the query; no verification verdict is valid."""

    def __init__(self, explanation):
        self.explanation = explanation
        super().__init__(f"CVC5 returned unknown ({explanation}); verification is inconclusive.")


class SolverTimeoutError(SolverUnknownError):
    """A time limit stopped the query; report TIMEOUT, not generic UNKNOWN."""

    def __init__(self, explanation):
        self.explanation = explanation
        RuntimeError.__init__(self, "CVC5 query timed out; verification is inconclusive.")


class UnsupportedSyntaxError(RuntimeError):
    """The input is outside the implemented semantics; no verdict."""


class ModelingError(RuntimeError):
    """The tool failed to construct a model; not evidence of a compiler bug."""


class UnexpectedCPPWitnessParsingError(ModelingError):
    """An unclassified failure occurred while parsing/modeling the C++ witness calculator."""


class WitnessComputationError(RuntimeError):
    """C++ witness behavior that directly demonstrates computation inequivalence."""

    failure_kind = "WITNESS_COMPUTATION_ERROR"


class WitnessIndexError(WitnessComputationError):
    """C++ witness index failure classified as computation inequivalence.

    This classification follows the project's index-error policy; the diagnostic
    records the model-time failure rather than claiming an SMT counterexample.
    """

    failure_kind = "WITNESS_INDEX_ERROR"


class UnassignedWitnessSignalError(WitnessComputationError):
    """The generated witness calculator reads a signal before assigning it."""

    failure_kind = "UNASSIGNED_WITNESS_SIGNAL"


class ArtifactMappingError(RuntimeError):
    """The emitted witness map disagrees with the declared Sym encoding."""


class ResourceLimitError(RuntimeError):
    """A configured execution/modeling resource bound was reached."""


class UncompiledCircuitError(FileExistsError):
    """Model information was requested before successful compilation."""
