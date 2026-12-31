"""A tool layer that fails the way real ones do: sometimes, and sometimes for good."""


class TransientError(Exception):
    """Rate limit, timeout, a replica that will catch up. Worth another attempt."""


class PermanentError(Exception):
    """The resource does not exist and never will. Another attempt wastes a call."""


class World:
    def __init__(self):
        self.calls = []

    def call(self, task, call, attempt):
        self.calls.append((task.task_id, call.describe(), attempt))
        if task.failure == "permanent":
            raise PermanentError("%s: no such resource" % call.tool)
        if task.failure == "transient" and attempt == 1:
            raise TransientError("%s: timed out" % call.tool)
        return {"ok": True, "tool": call.tool, "arguments": dict(call.arguments)}
