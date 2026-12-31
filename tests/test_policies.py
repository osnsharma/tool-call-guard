import unittest

from guard.corpus import Call
from guard.policies import POLICIES, Policy
from guard.schema import TOOLS


def policy(name):
    return next(item for item in POLICIES if item.name == name)


class PrepareTest(unittest.TestCase):
    def test_naive_accepts_anything(self):
        call = Call("book_table_v2", {})
        prepared, _ = policy("naive").prepare(call, TOOLS)
        self.assertIs(prepared, call)

    def test_strict_refuses_a_malformed_call(self):
        prepared, note = policy("strict").prepare(Call("book_table", {"restaurant": "x"}), TOOLS)
        self.assertIsNone(prepared)
        self.assertIn("missing-argument", note)

    def test_strict_passes_a_clean_call(self):
        call = Call("book_table", {"restaurant": "x", "people": 2, "date": "2027-01-02"})
        prepared, _ = policy("strict").prepare(call, TOOLS)
        self.assertIs(prepared, call)

    def test_repair_coerces_a_stringified_int(self):
        prepared, _ = policy("repair").prepare(
            Call("book_table", {"restaurant": "x", "people": "2", "date": "2027-01-02"}), TOOLS
        )
        self.assertEqual(prepared.arguments["people"], 2)

    def test_careful_refuses_what_needs_a_guess(self):
        prepared, note = policy("careful").prepare(
            Call("book_table", {"restaurant": "x", "people": "2 people", "date": "2027-01-02"}), TOOLS
        )
        self.assertIsNone(prepared)
        self.assertIn("guess", note)

    def test_careful_repairs_what_does_not(self):
        prepared, _ = policy("careful").prepare(
            Call("book_table", {"restaurant": "x", "people": "2", "date": "2027-01-02"}), TOOLS
        )
        self.assertEqual(prepared.arguments["people"], 2)

    def test_repair_refuses_a_call_it_cannot_complete(self):
        prepared, note = policy("repair").prepare(Call("book_table", {"people": 2}), TOOLS)
        self.assertIsNone(prepared)
        self.assertIn("unrepairable", note)

    def test_every_policy_has_a_name(self):
        self.assertEqual([item.name for item in POLICIES], ["naive", "strict", "repair", "repair-retry", "careful"])


if __name__ == "__main__":
    unittest.main()
