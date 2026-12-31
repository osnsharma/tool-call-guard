import contextlib
import io
import unittest

from guard.cli import build_parser, main


def run(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(argv)
    return code, out.getvalue()


class CliTest(unittest.TestCase):
    def test_bench_exits_clean(self):
        code, text = run(["bench"])
        self.assertEqual(code, 0)
        self.assertIn("60 tasks", text)

    def test_bench_lists_every_policy(self):
        _, text = run(["bench"])
        for name in ("naive", "strict", "repair", "repair-retry", "careful"):
            self.assertIn(name, text)

    def test_bench_closes_with_the_comparison(self):
        _, text = run(["bench"])
        self.assertIn("wrong actions", text)

    def test_task_count_flag(self):
        _, text = run(["bench", "--tasks", "24"])
        self.assertIn("24 tasks", text)

    def test_parser_requires_a_subcommand(self):
        with self.assertRaises(SystemExit):
            build_parser().parse_args([])


if __name__ == "__main__":
    unittest.main()
