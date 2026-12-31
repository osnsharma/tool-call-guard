"""Run every policy over the same tasks and count what each one got away with."""

from dataclasses import dataclass

from .policies import POLICIES
from .schema import TOOLS
from .world import PermanentError, TransientError, World

SUCCESS = "success"
WRONG = "wrong"
FAILED = "failed"


@dataclass(frozen=True)
class Outcome:
    policy: str
    tasks: int
    success: int
    wrong: int
    failed: int
    calls: int
    turns: int

    @property
    def success_rate(self):
        return self.success / self.tasks if self.tasks else 0.0

    @property
    def wrong_rate(self):
        return self.wrong / self.tasks if self.tasks else 0.0

    @property
    def calls_per_task(self):
        return self.calls / self.tasks if self.tasks else 0.0

    def describe(self):
        return (
            "%-14s success %3d (%5.1f%%)  wrong %3d (%5.1f%%)  failed %3d  calls %4d  turns %4d"
            % (
                self.policy,
                self.success,
                100 * self.success_rate,
                self.wrong,
                100 * self.wrong_rate,
                self.failed,
                self.calls,
                self.turns,
            )
        )


def run_task(policy, task, world):
    """(status, calls used, turns used) for one task under one policy."""
    calls = turns = 0
    attempts = 0
    queue = list(task.emitted)
    while queue:
        call = queue.pop(0)
        calls += 1
        prepared, note = policy.prepare(call, TOOLS)
        if prepared is None:
            if policy.reask and turns == 0:
                turns += 1
                calls += 1
                prepared = task.corrected
            else:
                continue
        attempt = 0
        while True:
            attempt += 1
            attempts += 1
            try:
                result = world.call(task, prepared, attempt)
            except TransientError:
                if not policy.retry or attempt >= policy.max_attempts:
                    break
                calls += 1
                continue
            except PermanentError:
                break
            else:
                same = prepared.arguments == task.intent.arguments and prepared.tool == task.intent.tool
                return (SUCCESS if same else WRONG), calls, turns
    return FAILED, calls, turns


def run(policy, tasks, world=None):
    world = world or World()
    success = wrong = failed = calls = turns = 0
    for task in tasks:
        status, used, asked = run_task(policy, task, world)
        calls += used
        turns += asked
        if status == SUCCESS:
            success += 1
        elif status == WRONG:
            wrong += 1
        else:
            failed += 1
    return Outcome(policy.name, len(tasks), success, wrong, failed, calls, turns)


def sweep(tasks, policies=POLICIES):
    world = World()
    return [run(policy, tasks, world) for policy in policies]
