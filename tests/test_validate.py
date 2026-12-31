import unittest

from guard.corpus import Call
from guard.schema import Field, ToolSpec
from guard.validate import MISSING, UNKNOWN_ARGUMENT, UNKNOWN_TOOL, WRONG_TYPE, matches, validate

TOOLS = {
    "book_table": ToolSpec(
        "book_table",
        (
            Field("restaurant", "string"),
            Field("people", "int"),
            Field("notes", "string", required=False, default=""),
        ),
    )
}


def kinds(problems):
    return [(problem.kind, problem.argument) for problem in problems]


class MatchesTest(unittest.TestCase):
    def test_bool_is_not_an_int(self):
        self.assertFalse(matches(True, "int"))
        self.assertTrue(matches(1, "int"))

    def test_int_is_a_float(self):
        self.assertTrue(matches(3, "float"))

    def test_string_is_not_a_number(self):
        self.assertFalse(matches("3", "int"))

    def test_list_is_a_list(self):
        self.assertTrue(matches(["a"], "list"))
        self.assertFalse(matches("a", "list"))


class ValidateTest(unittest.TestCase):
    def test_a_clean_call_has_no_problems(self):
        self.assertEqual(validate(Call("book_table", {"restaurant": "x", "people": 2}), TOOLS), [])

    def test_missing_required_argument(self):
        self.assertEqual(kinds(validate(Call("book_table", {"restaurant": "x"}), TOOLS)), [(MISSING, "people")])

    def test_optional_argument_may_be_absent(self):
        problems = validate(Call("book_table", {"restaurant": "x", "people": 2}), TOOLS)
        self.assertEqual(problems, [])

    def test_unknown_argument(self):
        problems = validate(Call("book_table", {"restaurant": "x", "people": 2, "vip": True}), TOOLS)
        self.assertEqual(kinds(problems), [(UNKNOWN_ARGUMENT, "vip")])

    def test_unknown_tool(self):
        problems = validate(Call("book_table_v2", {"restaurant": "x"}), TOOLS)
        self.assertEqual(kinds(problems), [(UNKNOWN_TOOL, "")])

    def test_wrong_type(self):
        problems = validate(Call("book_table", {"restaurant": "x", "people": "2"}), TOOLS)
        self.assertEqual(kinds(problems), [(WRONG_TYPE, "people")])

    def test_problem_describe_names_the_argument(self):
        problem = validate(Call("book_table", {"restaurant": "x", "people": "2"}), TOOLS)[0]
        self.assertIn("people", problem.describe())


if __name__ == "__main__":
    unittest.main()
