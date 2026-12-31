import unittest

from guard.corpus import Call
from guard.repair import coerce, repair
from guard.schema import Field, ToolSpec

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


class CoerceTest(unittest.TestCase):
    def test_numeric_string_is_a_lossless_int(self):
        self.assertEqual(coerce("3", "int"), (3, True))

    def test_number_inside_a_sentence_is_a_guess(self):
        self.assertEqual(coerce("3 people", "int"), (3, False))

    def test_negative_numbers_survive(self):
        self.assertEqual(coerce("-4", "int"), (-4, True))

    def test_text_is_left_alone(self):
        self.assertEqual(coerce("lots", "int"), ("lots", False))

    def test_float_from_string(self):
        self.assertEqual(coerce("12.50", "float"), (12.5, True))

    def test_integral_float_is_a_lossless_int(self):
        self.assertEqual(coerce(3.0, "int"), (3, True))

    def test_fractional_float_is_a_guess(self):
        self.assertEqual(coerce(3.5, "int"), (3, False))

    def test_bool_from_words(self):
        self.assertEqual(coerce("yes", "bool"), (True, True))
        self.assertEqual(coerce("off", "bool"), (False, True))

    def test_bool_from_int(self):
        self.assertEqual(coerce(1, "bool"), (True, True))
        self.assertEqual(coerce(2, "bool"), (2, False))

    def test_string_from_number_is_not_lossless(self):
        self.assertEqual(coerce(3, "string"), ("3", False))

    def test_list_wraps_a_scalar(self):
        self.assertEqual(coerce("app", "list"), (["app"], False))


class RepairTest(unittest.TestCase):
    def test_fixes_a_stringified_int(self):
        fixed, lossless = repair(Call("book_table", {"restaurant": "x", "people": "2"}), TOOLS)
        self.assertEqual(fixed.arguments["people"], 2)
        self.assertTrue(lossless)

    def test_fills_an_optional_default(self):
        fixed, lossless = repair(Call("book_table", {"restaurant": "x", "people": 2}), TOOLS)
        self.assertEqual(fixed.arguments["notes"], "")
        self.assertTrue(lossless)

    def test_drops_an_unknown_argument_and_calls_it_a_guess(self):
        fixed, lossless = repair(Call("book_table", {"restaurant": "x", "people": 2, "vip": True}), TOOLS)
        self.assertNotIn("vip", fixed.arguments)
        self.assertFalse(lossless)

    def test_lossless_mode_refuses_a_guess(self):
        call = Call("book_table", {"restaurant": "x", "people": "2 people"})
        fixed, lossless = repair(call, TOOLS, mode="lossless")
        self.assertIs(fixed, call)
        self.assertFalse(lossless)

    def test_lossy_mode_takes_the_guess(self):
        fixed, lossless = repair(Call("book_table", {"restaurant": "x", "people": "2 people"}), TOOLS)
        self.assertEqual(fixed.arguments["people"], 2)
        self.assertFalse(lossless)

    def test_unknown_tool_is_left_alone(self):
        call = Call("nope", {"a": 1})
        fixed, lossless = repair(call, TOOLS)
        self.assertIs(fixed, call)
        self.assertFalse(lossless)


if __name__ == "__main__":
    unittest.main()
