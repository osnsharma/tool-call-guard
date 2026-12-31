"""Scripted tasks: what the caller meant, and what the model actually emitted.

The intent is the ground truth a silent mis-execution is measured against. The
emitted calls carry defects that a real model produces: numbers as strings, a number
inside a sentence, a number inside a sentence that is also the wrong number, a
missing required argument, an extra argument, a tool that does not exist.

The wrong-number case is the one that matters. Coercing "3 people" to 3 makes an
invalid call valid and an incorrect call invisible.
"""

import random
from dataclasses import dataclass

from .schema import TOOLS

RESTAURANTS = ("the copper pot", "tandoor house", "the willow room", "salt and ember")
CUSTOMERS = ("northwind", "harbor logistics", "lantern retail", "quarry works")
LABELS = ("standup", "call the dentist", "water the plants", "review the invoice")

DEFECTS = (
    "clean",
    "clean",
    "string-number",
    "sloppy-number",
    "sloppy-wrong-number",
    "missing-argument",
    "unknown-argument",
    "unknown-tool",
)
FAILURES = ("none", "none", "none", "transient", "transient", "permanent")


@dataclass(frozen=True)
class Call:
    tool: str
    arguments: dict

    def describe(self):
        return "%s(%s)" % (self.tool, ", ".join("%s=%r" % item for item in sorted(self.arguments.items())))


@dataclass(frozen=True)
class Task:
    task_id: str
    intent: Call
    emitted: tuple
    failure: str

    @property
    def corrected(self):
        """What the model sends when told its arguments were invalid."""
        return self.intent


def _intent(rng, index):
    """The content comes from the seed; the tool rotates by index so the mix stays even."""
    tool = ("book_table", "send_invoice", "set_reminder")[index % 3]
    if tool == "book_table":
        arguments = {
            "restaurant": rng.choice(RESTAURANTS),
            "people": rng.randint(2, 8),
            "date": "2027-01-%02d" % rng.randint(1, 28),
            "notes": rng.choice(("", "window seat", "high chair")),
        }
    elif tool == "send_invoice":
        arguments = {
            "customer": rng.choice(CUSTOMERS),
            "amount": round(rng.uniform(400, 9000), 2),
            "currency": rng.choice(("INR", "USD")),
        }
    else:
        arguments = {
            "label": rng.choice(LABELS),
            "minutes": rng.randint(5, 120),
            "channels": rng.choice((["app"], ["app", "email"], ["app", "email", "sms"])),
        }
    return Call(tool, arguments)


def _defective(rng, call, defect):
    arguments = dict(call.arguments)
    if defect == "clean":
        return call
    if defect == "string-number":
        for name, value in arguments.items():
            if isinstance(value, int) and not isinstance(value, bool):
                arguments[name] = str(value)
                return Call(call.tool, arguments)
        return call
    if defect == "sloppy-number":
        for name, value in arguments.items():
            if isinstance(value, int) and not isinstance(value, bool):
                arguments[name] = "%d %s" % (value, name)
                return Call(call.tool, arguments)
        return call
    if defect == "sloppy-wrong-number":
        # the model put a number in a sentence and got the number wrong
        for name, value in arguments.items():
            if isinstance(value, int) and not isinstance(value, bool):
                arguments[name] = "%d %s" % (max(1, value - 1), name)
                return Call(call.tool, arguments)
        return call
    if defect == "missing-argument":
        spec = TOOLS[call.tool]
        for name in spec.required():
            if name in arguments:
                del arguments[name]
                return Call(call.tool, arguments)
        return call
    if defect == "unknown-argument":
        arguments["priority"] = "high"
        return Call(call.tool, arguments)
    if defect == "unknown-tool":
        return Call(call.tool + "_v2", arguments)
    return call


def build(tasks=60, seed=30):
    rng = random.Random(seed)
    out = []
    for index in range(tasks):
        intent = _intent(rng, index)
        defect = DEFECTS[index % len(DEFECTS)] if index % 3 else "clean"
        first = _defective(rng, intent, defect)
        emitted = [first]
        if defect != "clean" and index % 4 == 0:
            # the model notices on its own and sends the call again
            emitted.append(intent)
        out.append(
            Task(
                "task-%03d" % index,
                intent,
                tuple(emitted),
                FAILURES[index % len(FAILURES)],
            )
        )
    return tuple(out)
