import unittest

from guard.corpus import Call, Task, build
from guard.evaluate import FAILED, SUCCESS, WRONG, Outcome, run, run_task, sweep
from guard.policies import POLICIES
from guard.world import World


def policy(name):
    return next(item for item in POLICIES if item.name == name)


INTENT = Call("book_table", {"restaurant": "x", "people": 2, "date": "2027-01-02", "notes": ""})


def task(emitted, failure="none", task_id="t1"):
    return Task(task_id, INTENT, tuple(emitted), failure)


class RunTaskTest(unittest.TestCase):
    def test_a_clean_call_succeeds(self):
        status, calls, _ = run_task(policy("naive"), task([INTENT]), World())
        self.assertEqual((status, calls), (SUCCESS, 1))

    def test_a_valid_but_wrong_call_is_counted_as_wrong(self):
        wrong = Call("book_table", {"restaurant": "x", "people": 5, "date": "2027-01-02", "notes": ""})
        status, _, _ = run_task(policy("naive"), task([wrong]), World())
        self.assertEqual(status, WRONG)

    def test_a_transient_failure_is_retried_when_the_policy_allows_it(self):
        status, calls, _ = run_task(policy("repair-retry"), task([INTENT], failure="transient"), World())
        self.assertEqual(status, SUCCESS)
        self.assertEqual(calls, 2)

    def test_a_transient_failure_is_fatal_without_retries(self):
        status, _, _ = run_task(policy("strict"), task([INTENT], failure="transient"), World())
        self.assertEqual(status, FAILED)

    def test_a_permanent_failure_stops_after_one_attempt(self):
        status, calls, _ = run_task(policy("repair-retry"), task([INTENT], failure="permanent"), World())
        self.assertEqual(status, FAILED)
        self.assertEqual(calls, 1)

    def test_a_malformed_call_fails_without_repair(self):
        broken = Call("book_table", {"restaurant": "x", "people": "2"})
        status, _, _ = run_task(policy("strict"), task([broken]), World())
        self.assertEqual(status, FAILED)

    def test_repair_turns_a_malformed_call_into_a_success(self):
        broken = Call("book_table", {"restaurant": "x", "people": "2", "date": "2027-01-02"})
        status, _, _ = run_task(policy("repair"), task([broken]), World())
        self.assertEqual(status, SUCCESS)

    def test_a_lossy_repair_can_execute_the_wrong_value(self):
        sloppy = Call("book_table", {"restaurant": "x", "people": "1 people", "date": "2027-01-02", "notes": ""})
        status, _, _ = run_task(policy("repair"), task([sloppy]), World())
        self.assertEqual(status, WRONG)

    def test_careful_reasks_instead_of_guessing(self):
        sloppy = Call("book_table", {"restaurant": "x", "people": "1 people", "date": "2027-01-02", "notes": ""})
        status, calls, turns = run_task(policy("careful"), task([sloppy]), World())
        self.assertEqual((status, turns), (SUCCESS, 1))
        self.assertEqual(calls, 2)

    def test_no_task_asks_twice(self):
        for item in build(tasks=60, seed=30):
            _, _, turns = run_task(policy("careful"), item, World())
            self.assertLessEqual(turns, 1)

    def test_a_later_call_in_the_script_can_still_finish_the_task(self):
        broken = Call("book_table", {"restaurant": "x", "people": "2"})
        status, calls, _ = run_task(policy("strict"), task([broken, INTENT]), World())
        self.assertEqual((status, calls), (SUCCESS, 2))


class RunTest(unittest.TestCase):
    def test_counts_add_up(self):
        tasks = build(tasks=30, seed=3)
        outcome = run(policy("careful"), tasks)
        self.assertEqual(outcome.success + outcome.wrong + outcome.failed, outcome.tasks)

    def test_rates_are_fractions(self):
        outcome = Outcome("p", 10, 5, 2, 3, 20, 4)
        self.assertAlmostEqual(outcome.success_rate, 0.5)
        self.assertAlmostEqual(outcome.wrong_rate, 0.2)
        self.assertAlmostEqual(outcome.calls_per_task, 2.0)

    def test_empty_sweep_input_is_safe(self):
        outcome = run(policy("naive"), ())
        self.assertEqual((outcome.success_rate, outcome.calls_per_task), (0.0, 0.0))

    def test_sweep_covers_every_policy(self):
        outcomes = sweep(build(tasks=20, seed=5))
        self.assertEqual([item.policy for item in outcomes], [item.name for item in POLICIES])

    def test_careful_never_executes_a_guess(self):
        outcomes = {item.policy: item for item in sweep(build(tasks=60, seed=30))}
        self.assertEqual(outcomes["careful"].wrong, 0)
        self.assertGreater(outcomes["repair-retry"].wrong, 0)


if __name__ == "__main__":
    unittest.main()
