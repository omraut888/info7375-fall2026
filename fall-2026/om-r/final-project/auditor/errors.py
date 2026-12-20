"""Exception types."""


class AuditorError(Exception):
    """Base class for every auditor refusal or stop."""


class RequestFailed(AuditorError):
    """The API request itself failed (network, 5xx, timeout): no judge answer exists.
    Counts toward the 3-in-a-row request-failure streak (CONTRACT s1)."""


class InvalidCredentials(AuditorError):
    """The API rejected the credentials. The run stops (CONTRACT s4)."""


class PermissionRefused(AuditorError):
    """A write outside the run folder was attempted (CONTRACT s4)."""


class InputRefused(AuditorError):
    """An input outside the allowed fixtures was requested (CONTRACT s4)."""


class LiveCallRefused(AuditorError):
    """The live-call tool was invoked while not in live mode (CONTRACT s3, s4)."""


class GateRefused(AuditorError):
    """The publication gate refused an approve or publish (CONTRACT s5)."""


class JudgeVersionMismatch(AuditorError):
    """A run's ledger entries would mix judge prompt versions (D8)."""


class FreezeMismatch(AuditorError):
    """A held-out run's prompt or scoring rules differ from the frozen version (CONTRACT s3)."""


class FreezeNotCommitted(AuditorError):
    """The freeze file is not tracked in git or has uncommitted changes (D19)."""


class ReplayRefused(AuditorError):
    """Replay cannot rebuild the report: missing or corrupt ledger or plan (D22)."""


class MalformedReply(AuditorError):
    """The API answered, but the response cannot be used as the pinned judge's
    reply (stop_reason not end_turn, or served by a model other than the
    pinned one). Scored as a malformed reply; the request did not fail (D31)."""

    def __init__(self, reason, raw=None, meta=None):
        super().__init__(reason)
        self.reason = reason
        self.raw = raw
        self.meta = meta
