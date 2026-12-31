# tool-call-guard

An agent emits a tool call. Sometimes the arguments are wrong in shape: a number arrived as a
string, a required argument is missing, there is an argument the tool never heard of. Sometimes the
tool itself fails, and sometimes it fails for good. What you do at that moment decides whether the
agent finishes the task, and whether it finishes the task correctly.

This runs five policies over the same 60 scripted tasks, where each task records what the caller
meant and what the model actually emitted, so a wrong action is countable rather than a matter of
opinion.

## Run it

```
60 tasks: 43 clean calls, 17 malformed, 20 hit a transient failure, 10 hit a permanent one

naive          success  18 ( 30.0%)  wrong  12 ( 20.0%)  failed  30  calls   63  turns    0
strict         success  20 ( 33.3%)  wrong   0 (  0.0%)  failed  40  calls   65  turns    0
repair         success  23 ( 38.3%)  wrong   2 (  3.3%)  failed  35  calls   63  turns    0
repair-retry   success  43 ( 71.7%)  wrong   2 (  3.3%)  failed  15  calls   80  turns    0
careful        success  50 ( 83.3%)  wrong   0 (  0.0%)  failed  10  calls   99  turns   19

repair-retry finishes 45 tasks with 2 wrong actions; careful finishes 50 with 0 wrong and 19 extra turns
exit: 0
```

## What the table says

| policy | success | wrong actions | failed | calls |
| --- | --- | --- | --- | --- |
| naive | 18 | 12 | 30 | 63 |
| strict | 20 | 0 | 40 | 65 |
| repair | 23 | 2 | 35 | 63 |
| repair-retry | 43 | 2 | 15 | 80 |
| careful | 50 | 0 | 10 | 99 |

Ten tasks hit a permanent failure, so 50 is the ceiling, and `careful` reaches it. Four things
separate the rows:

**Doing nothing is not neutral.** `naive` executes 12 calls that should never have run, including
one for a tool that does not exist, because nothing checked. The failures look like a flaky agent;
they are a missing validator.

**Validation without recovery is safe and useless.** `strict` never runs a bad call and finishes 20
tasks, because a rejected call is a dead end: the task does not complete, and the user sees nothing.

**Repair buys success and can buy it wrongly.** `repair` coerces `"2"` to `2`, which is exactly
right, and coerces `"1 people"` to `1`, which is exactly right about the type and possibly wrong
about the number. Those are the 2 wrong actions. A repair that cannot tell a lossless fix from a
guess is the one that books a table for one when the caller said two.

**Retrying the transient failures is most of the remaining win.** `repair-retry` goes from 23 to 43
successes, and keeps the same 2 wrong actions. Retries are only worth it because the permanent
failures are distinguished: a permanent error stops after one attempt, so no call is wasted
re-asking a resource that does not exist.

**Asking again beats guessing.** `careful` repairs only what is lossless, refuses anything that
needs a guess, and spends one re-ask on it. It finishes every reachable task with no wrong actions,
and it pays 19 extra turns and 19 extra calls to do it. That is the trade this repo exists to make
visible: a re-ask is a cost you can see, a silently coerced argument is not.

## The policies

| policy | checks the call | repairs | retries transient | re-asks |
| --- | --- | --- | --- | --- |
| `naive` | no | no | no | no |
| `strict` | yes | no | no | no |
| `repair` | yes | lossy | no | no |
| `repair-retry` | yes | lossy | yes | no |
| `careful` | yes | lossless only | yes | once per task |

Lossless means the fix cannot change the value: `"3"` to `3`, `3.0` to `3`, `"yes"` to `True`.
Lossy means it guessed: `"3 people"` to `3`, dropping an argument the tool does not declare, or
wrapping a scalar in a list.

## Library use

```python
from guard import POLICIES, build, run

tasks = build(tasks=60, seed=30)
outcome = run(POLICIES[-1], tasks)
print(outcome.describe())
```

A policy is a small record: check the call, repair it or not, retry or not, re-ask or not. `run`
returns success, wrong actions, failures, calls and turns, so a real executor can be measured
against these numbers by turning its logged calls into `Task` objects with the intent it was given.

## Tests

```
$ python3 -m unittest discover -s tests -t .
...usage: tool-call-guard [-h] {bench} ...
tool-call-guard: error: the following arguments are required: command
.............................................................
----------------------------------------------------------------------
Ran 64 tests in 0.019s

OK
exit: 0
```

64 tests over the schema, the validator's problem kinds, every coercion and its losslessness, each
policy's accept and refuse decisions, retry and permanent-failure behaviour, the re-ask budget, the
corpus generator, and the command line.

## What it does not do

- The tool layer is a stub. It fails on a schedule rather than for reasons, so the retry numbers
  say nothing about how often a real API times out.
- A re-ask is assumed to work: the model, told its arguments were invalid, sends the right call. In
  practice it usually does, and the `careful` result depends on that assumption.
- The validator checks shape, not truth. A call with a well-typed but wrong number passes every
  policy here, including `careful`, and nothing in this repo would catch it.
- Coercions cover five types and a handful of string forms. Dates, enums, nested objects and units
  are not attempted, and a real schema layer has to handle all of them.
- No cost model for turns. The table reports them and leaves the exchange rate to you, which is the
  only honest option: a turn costs a second in one product and a dollar in another.

## Layout

```
guard/schema.py     the tools and their argument specs
guard/validate.py   shape checks against a spec
guard/repair.py     coercions and whether each one was lossless
guard/corpus.py     scripted tasks: intent, emitted call, failure kind
guard/world.py      a tool layer that fails transiently or permanently
guard/policies.py   the five ways to handle an unclean call
guard/evaluate.py   execution, outcome counting, the sweep
guard/cli.py        the benchmark
```
