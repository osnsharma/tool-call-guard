"""Command line: run the five policies over the same scripted tasks."""

import argparse
import sys

from .corpus import build
from .evaluate import sweep


def cmd_bench(args):
    tasks = build(tasks=args.tasks, seed=args.seed)
    failures = {}
    for task in tasks:
        failures[task.failure] = failures.get(task.failure, 0) + 1
    print(
        "%d tasks: %d clean calls, %d malformed, %d hit a transient failure, %d hit a permanent one"
        % (
            len(tasks),
            sum(1 for task in tasks if task.emitted[0].arguments == task.intent.arguments),
            sum(1 for task in tasks if task.emitted[0].arguments != task.intent.arguments),
            failures.get("transient", 0),
            failures.get("permanent", 0),
        )
    )
    print("")
    for outcome in sweep(tasks):
        print(outcome.describe())
    print("")
    outcomes = {outcome.policy: outcome for outcome in sweep(tasks)}
    print(
        "repair-retry finishes %d tasks with %d wrong actions; careful finishes %d with %d wrong "
        "and %d extra turns"
        % (
            outcomes["repair-retry"].success + outcomes["repair-retry"].wrong,
            outcomes["repair-retry"].wrong,
            outcomes["careful"].success + outcomes["careful"].wrong,
            outcomes["careful"].wrong,
            outcomes["careful"].turns - outcomes["repair-retry"].turns,
        )
    )
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="tool-call-guard",
        description="Compare policies for validating, repairing and retrying tool calls.",
    )
    subs = parser.add_subparsers(dest="command", required=True)
    bench = subs.add_parser("bench", help="run every policy over the scripted tasks")
    bench.add_argument("--tasks", type=int, default=60)
    bench.add_argument("--seed", type=int, default=30)
    bench.set_defaults(func=cmd_bench)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
