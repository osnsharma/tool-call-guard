"""Check a call against its tool spec, without changing it."""

from dataclasses import dataclass

from .schema import TOOLS

MISSING = "missing-argument"
UNKNOWN_ARGUMENT = "unknown-argument"
UNKNOWN_TOOL = "unknown-tool"
WRONG_TYPE = "wrong-type"


@dataclass(frozen=True)
class Problem:
    kind: str
    argument: str
    detail: str

    def describe(self):
        return "%s %s (%s)" % (self.kind, self.argument, self.detail) if self.argument else "%s (%s)" % (
            self.kind,
            self.detail,
        )


def matches(value, expected):
    if expected == "string":
        return isinstance(value, str)
    if expected == "int":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "float":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "bool":
        return isinstance(value, bool)
    if expected == "list":
        return isinstance(value, list)
    return True


def validate(call, tools=None):
    tools = tools or TOOLS
    spec = tools.get(call.tool)
    if spec is None:
        return [Problem(UNKNOWN_TOOL, "", "no tool named %r" % call.tool)]
    problems = []
    for name in spec.required():
        if name not in call.arguments:
            problems.append(Problem(MISSING, name, "required"))
    for name, value in call.arguments.items():
        field = spec.field(name)
        if field is None:
            problems.append(Problem(UNKNOWN_ARGUMENT, name, "not in the spec"))
        elif not matches(value, field.type):
            problems.append(Problem(WRONG_TYPE, name, "wanted %s, got %s" % (field.type, type(value).__name__)))
    return problems
