"""The tools, and the arguments each one insists on."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Field:
    name: str
    type: str
    required: bool = True
    default: object = None


@dataclass(frozen=True)
class ToolSpec:
    name: str
    fields: tuple

    def field(self, name):
        for item in self.fields:
            if item.name == name:
                return item
        return None

    def required(self):
        return tuple(item.name for item in self.fields if item.required)

    def defaults(self):
        return {item.name: item.default for item in self.fields if not item.required}


TOOLS = {
    "book_table": ToolSpec(
        "book_table",
        (
            Field("restaurant", "string"),
            Field("people", "int"),
            Field("date", "string"),
            Field("notes", "string", required=False, default=""),
        ),
    ),
    "send_invoice": ToolSpec(
        "send_invoice",
        (
            Field("customer", "string"),
            Field("amount", "float"),
            Field("currency", "string", required=False, default="INR"),
        ),
    ),
    "set_reminder": ToolSpec(
        "set_reminder",
        (
            Field("label", "string"),
            Field("minutes", "int"),
            Field("channels", "list", required=False, default=["app"]),
        ),
    ),
}
