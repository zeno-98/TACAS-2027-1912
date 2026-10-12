"""Structured verdicts; durations remain numeric until reporting."""

from dataclasses import dataclass, field
from enum import Enum


class VerificationStatus(str, Enum):
    NOT_RUN = "NOT_RUN"
    SKIPPED = "SKIPPED"
    VERIFIED = "VERIFIED"
    NOT_EQUIVALENT = "NOT_EQUIVALENT"
    PARTIAL = "PARTIAL"
    COMPILE_ERROR = "COMPILE_ERROR"
    TIMEOUT = "TIMEOUT"
    UNKNOWN = "UNKNOWN"
    ARTIFACT_MISMATCH = "ARTIFACT_MISMATCH"
    UNSUPPORTED = "UNSUPPORTED"
    RESOURCE_LIMIT = "RESOURCE_LIMIT"
    MODELING_ERROR = "MODELING_ERROR"


@dataclass
class CheckResult:
    status: VerificationStatus = VerificationStatus.NOT_RUN
    duration_seconds: float | None = None
    diagnostic: str = ""


@dataclass
class VerificationResult:
    status: VerificationStatus = VerificationStatus.NOT_RUN
    constraint: CheckResult = field(default_factory=CheckResult)
    computation: CheckResult = field(default_factory=CheckResult)
    diagnostic: str = ""
    failed_stage: str | None = None

    def record_check(self, name, value, duration):
        status = (
            VerificationStatus.VERIFIED
            if value is True
            else VerificationStatus.NOT_EQUIVALENT
            if value is False
            else VerificationStatus.SKIPPED
            if value == "SKIPPED"
            else VerificationStatus.PARTIAL
        )
        setattr(
            self,
            name,
            CheckResult(status, duration if isinstance(duration, (int, float)) else None),
        )
