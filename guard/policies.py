"""Five ways to handle a call that is not clean, from doing nothing to asking again."""

from dataclasses import dataclass

from .repair import repair as repair_call
from .validate import validate


@dataclass(frozen=True)
class Policy:
    name: str
    check: bool
    repair: str
    retry: bool
    reask: bool
    max_attempts: int = 2

    def prepare(self, call, tools):
        """(call to execute, lossless) or (None, reason) when the call is refused."""
        if not self.check:
            return call, True
        problems = validate(call, tools)
        if not problems:
            return call, True
        if self.repair is None:
            return None, "invalid: %s" % problems[0].describe()
        fixed, lossless = repair_call(call, tools, mode=self.repair)
        if self.repair == "lossless" and not lossless:
            return None, "needs a guess: %s" % problems[0].describe()
        remaining = validate(fixed, tools)
        if remaining:
            return None, "unrepairable: %s" % remaining[0].describe()
        return fixed, lossless


POLICIES = (
    Policy("naive", check=False, repair=None, retry=False, reask=False),
    Policy("strict", check=True, repair=None, retry=False, reask=False),
    Policy("repair", check=True, repair="lossy", retry=False, reask=False),
    Policy("repair-retry", check=True, repair="lossy", retry=True, reask=False),
    Policy("careful", check=True, repair="lossless", retry=True, reask=True),
)
