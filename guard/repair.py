"""Fix a call in place, and say whether the fix kept the meaning.

Lossless repairs only unwrap what the type already says: "3" is 3. Lossy repairs
guess: "3 boxes" becomes 3, which may be exactly what the caller meant or may drop
the reason the number was in a sentence. A repair that cannot say which of those it
did is the one that quietly books the wrong table.
"""

import re

INT_PATTERN = re.compile(r"^\s*(-?\d+)\s*$")
FLOAT_PATTERN = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*$")
LEADING_NUMBER = re.compile(r"^\s*(-?\d+(?:\.\d+)?)")

TRUE_WORDS = frozenset({"true", "yes", "y", "1", "on"})
FALSE_WORDS = frozenset({"false", "no", "n", "0", "off"})


def coerce(value, expected):
    """(coerced value, lossless). A value already of the right type is lossless."""
    if expected == "string":
        return str(value), isinstance(value, str)
    if expected == "int":
        if isinstance(value, bool):
            return int(value), False
        if isinstance(value, int):
            return value, True
        if isinstance(value, float):
            return int(value), float(value).is_integer()
        if isinstance(value, str):
            if INT_PATTERN.match(value):
                return int(value), True
            found = LEADING_NUMBER.match(value)
            if found:
                return int(float(found.group(1))), False
        return value, False
    if expected == "float":
        if isinstance(value, bool):
            return float(value), False
        if isinstance(value, float):
            return value, True
        if isinstance(value, int):
            return float(value), True
        if isinstance(value, str):
            if FLOAT_PATTERN.match(value):
                return float(value), True
            found = LEADING_NUMBER.match(value)
            if found:
                return float(found.group(1)), False
        return value, False
    if expected == "bool":
        if isinstance(value, bool):
            return value, True
        if isinstance(value, str) and value.strip().lower() in TRUE_WORDS | FALSE_WORDS:
            return value.strip().lower() in TRUE_WORDS, True
        if isinstance(value, int) and value in (0, 1):
            return bool(value), True
        return value, False
    if expected == "list":
        if isinstance(value, list):
            return value, True
        return [value], False
    return value, True


def repair(call, tools, mode="lossy"):
    """(fixed call, lossless) where lossless is False if any fix guessed."""
    from .corpus import Call

    spec = tools.get(call.tool)
    if spec is None:
        return call, False
    arguments = dict(call.arguments)
    lossless = True
    for name, field in ((item.name, item) for item in spec.fields):
        if name in arguments:
            value, exact = coerce(arguments[name], field.type)
            arguments[name] = value
            lossless = lossless and exact
        elif not field.required:
            arguments[name] = field.default
    for name in list(arguments):
        if spec.field(name) is None:
            del arguments[name]
            lossless = False
    if mode == "lossless" and not lossless:
        return call, False
    return Call(call.tool, arguments), lossless
