"""Library diagnostics are silent unless the caller configures logging."""

import logging
import sys

logger = logging.getLogger("cirtv")
logger.addHandler(logging.NullHandler())
_input_assert_warning_emitted = False


def log_message(*values, sep=" ", end="\n", flush=False):
    logger.info("%s", sep.join(str(value) for value in values))


def warn_input_dependent_assert_once():
    """Report the witness-domain abstraction once per process."""
    global _input_assert_warning_emitted
    if _input_assert_warning_emitted:
        return
    _input_assert_warning_emitted = True
    message = "Warning: assert depends on an input; the runtime check is skipped"
    if sys.stderr.isatty():
        message = f"\033[33m{message}\033[0m"
    print(message, file=sys.stderr, flush=True)
