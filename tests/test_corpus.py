import re
import unittest

from guard.corpus import build
from guard.schema import TOOLS
from guard.validate import validate


class BuildTest(unittest.TestCase):
    def test_count_and_determinism(self):
        first = build(tasks=20, seed=4)
        second = build(tasks=20, seed=4)
        self.assertEqual(len(first), 20)
        self.assertEqual([task.emitted[0].describe() for task in first], [task.emitted[0].describe() for task in second])

    def test_another_seed_changes_the_scripts(self):
        first = build(tasks=20, seed=4)
        second = build(tasks=20, seed=5)
        self.assertNotEqual([task.intent.describe() for task in first], [task.intent.describe() for task in second])

    def test_intents_are_valid_calls(self):
        for task in build(tasks=40, seed=2):
            self.assertEqual(validate(task.intent, TOOLS), [])

    def test_some_emitted_calls_are_malformed(self):
        tasks = build(tasks=40, seed=2)
        self.assertTrue(any(validate(task.emitted[0], TOOLS) for task in tasks))
        self.assertTrue(any(not validate(task.emitted[0], TOOLS) for task in tasks))

    def test_the_wrong_number_case_exists(self):
        tasks = build(tasks=60, seed=30)
        wrong = []
        for task in tasks:
            for name, value in task.emitted[0].arguments.items():
                if not isinstance(value, str):
                    continue
                found = re.match(r"^(\d+) ", value)
                if found and name in task.intent.arguments:
                    if int(found.group(1)) != task.intent.arguments[name]:
                        wrong.append(task.task_id)
        self.assertTrue(wrong)

    def test_failures_are_drawn_from_the_known_kinds(self):
        kinds = {task.failure for task in build(tasks=30, seed=2)}
        self.assertTrue(kinds <= {"none", "transient", "permanent"})
        self.assertIn("transient", kinds)
        self.assertIn("permanent", kinds)

    def test_corrected_call_is_the_intent(self):
        task = build(tasks=5, seed=2)[0]
        self.assertEqual(task.corrected, task.intent)


if __name__ == "__main__":
    unittest.main()
