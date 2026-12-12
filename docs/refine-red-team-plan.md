# Plan: a red-team pass at the end of /epic_refine (U55)

Status: built, 2026-12-11, on branch `feat/refine-red-team`. The owner asked: "should we add something similar
at the end of epic_refine? If yes, I would use gpt-6.3-astra", then "Plan it", then "Build it" with the three
recommended choices below. As built, the red team is a bullet of `/epic_refine`'s resolve loop rather than its own step,
which keeps the command within its line budget.

## Why

After `/epic_refine` settled, the owner often asked by hand for "a red team (codex cli gpt-6.2-sol) to review this
plan". On 12 recent Sagara epics, about 21 such runs raised about 200 findings, and about 90% were accepted. They led
to 6 renewed Gate 1 approvals and 5 epic splits. The size estimate went up on 7 epics (by 12% to 44%) and down on 1.

The U47 challenge did not remove the need. Since 2026-12-05, Sagara has had U47 installed. Post-plan red teams on
SAG-157f, 184a, 186 and 148h1 still found 15 to 18 new issues each:

- 184a: 3 blocking and 13 major, none rejected;
- 186: 3 blocking and 11 major;
- 148h1: 12 high and 5 medium.

These results fail U47's own success criteria (`docs/criteria-challenge-plan.md`), which allowed no blocking finding
and at most one major. The challenge reads only the criteria, before Gate 1. The refine review reads the plan, but its
focus is coverage and feasibility.

The difference is the brief, not the model. The owner asked for gpt-6.2-sol, the refine reviewer's own model;
SAG-157f's ran gpt-6.2-astra at high effort. The manual briefs differed from Scope's in five ways:

- they were adversarial ("do not assume the plan is right");
- they carried the owner's constraints and named attack angles;
- they treated settled decisions as fixed and skipped findings already in `review.md`;
- they demanded a concrete scenario with file:line evidence and the smallest fix;
- they ended with a "safe to approve?" verdict.

## Goal and success criteria

`/epic_refine` runs one red-team pass after the review settles, so the owner no longer runs one by hand.

Measured on the next two Sagara epics refined with this step:

- A manual red team run after `/epic_refine` finishes, at the same model and effort, finds no blocking finding that the
  built-in one missed. Running that manual check is the owner's choice.
- Most of the red team's findings are fixed or upheld, not rejected. None repeats a finding already in `review.md`.

## Design

### Where it runs

There is a new step 6 in `/epic_refine`, between "Resolve until settled" and "Finish". Once status is `settled`, it
runs one red-team round:

```bash
$PY "$S/scope_launch.py" review --host $HOST --workflow refine --mission redteam --epic $EPIC \
  [--context "<the user's concerns for this epic, in their words>"]
```

- Its findings go back into the step 5 loop like any other finding:
  - a planner disposes of them;
  - the raiser verifies each fix;
  - a maintained rejection goes to the adjudicator;
  - a criteria change needs renewed Gate 1 approval, through `scope_check.py criteria`, as today.
- The epic is finished when status is `settled` again.
- There is one pass per refinement. More passes run only when the user asks: "A round the user asks for always
  runs" covers this.
- It is skipped only when the user says so, as with the U47 challenge.
- A failed red team is retried once, like any mandatory reviewer. If it fails again, ask the user whether to rerun it
  later or skip it.
- It runs through `run_read_only` and then `providers.run`. Those close the CLI's stdin after writing the prompt, so it
  cannot hang the way the manual `codex exec` runs did (tested 2026-12-11).

### Who runs it

A new `red_team` entry sits beside the adjudicator, for the refine workflow only:

- **Policy default** (`src_shared/config/scope-policy.yaml`): `default_red_team: {cli: codex, model: gpt-6.3-astra,
  effort: high}`. Projects without a `red_team` key get it, so Sagara and sagara-web need no edit.
- **Project choice**, in `.scope/reviewers.yaml`: `refine: {reviewers: […], adjudicator: {…}, red_team: {…}}`.
- **Per epic**: `scope_reviewers.py epic --red-team CLI MODEL EFFORT`.
- **Visibility**: `show` lists it, the preflight checks it, and `set` writes it.
- **Name**: role `red_team`, name `red-team-<model>`, for example `red-team-gpt-6-3-astra`.
  - The prefix keeps it apart from a refine reviewer on the same model. Once U51 merges, the default Codex reviewer is
    also gpt-6.3-astra.
  - Its findings are `R<n>.red-team-gpt-6-3-astra.<i>`, and the metrics table shows it in its own row.
- **No warning** when it shares a reviewer's model: the evidence above says the brief, not the model, makes the
  difference.

### The brief (new file `src_shared/commands/epic_refine/reviewer-redteam.md`)

The draft text below follows the briefs that worked (SAG-157f, SAG-148h1):

> ## Focus: red team
>
> You are the red team for this epic's refinement. The criteria are approved, and the plan has passed the refine
> review. Assume nothing in it is right, and find what would break once it is built. The code does not exist yet:
> missing implementation is not a finding, but a plan that would build something wrong is.
>
> Read:
>
> - `acceptance-criteria.md`, starting with its Owner's goals and "Not building" list;
> - `plan.md`;
> - `review.md`: every finding with its disposition and outcomes, and every user decision;
> - the code the plan changes and the code it relies on;
> - the durable docs it cites;
> - the config that sets its limits, prices and timeouts.
>
> **Settled ground.**
>
> - The approved criteria's product choices and the user's decisions in `review.md` are settled.
> - Do not reopen them. Raise a `product_decision` finding only when an Owner's goal cannot be met without one.
> - Do not repeat a finding that is already in `review.md`.
> - A finding that was closed by a fix counts again only when the fix is wrong or incomplete. Cite its ID and say
>   what the fix misses.
>
> **Attack the angles this epic exposes:**
>
> 1. **Trust boundaries.** Untrusted input reaches a request, query, file or decision without a check bound to the
>    real boundary. Untrusted input includes page content, model output, user data and external responses.
> 2. **Concurrency and state:**
>    - lock order;
>    - leases that expire during a slow call;
>    - retries and duplicate work;
>    - a crash between two writes;
>    - idempotency.
> 3. **Limits and cost:** spend caps, quotas, timeouts and sizes. Redo the arithmetic yourself from the config and
>    the plan.
> 4. **Dependencies.** An external service, model call or job fails, is slow, or returns a valid but wrong answer.
> 5. **Tests.** A mapped test would pass with the defect present, or bypasses the boundary it claims to prove.
> 6. **Merge state.** A story or the merge leaves the system broken. Check migrations, config, and callers the plan
>    forgets.
> 7. **Size.** Is the estimate credible against the stories and the code? What does the plan build that the goals do
>    not need?
>
> **For each finding**, give:
>
> - the scenario that breaks: inputs, sequence and numbers;
> - the evidence, as file:line in the plan and in the code;
> - the smallest fix.
>
> Say what you could not verify.
>
> **End with `## Verdict`:** is the plan safe to implement as it stands? Answer yes or no first. Then give the top
> reasons in at most five lines.
>
> Keep the report under about 1,500 words.

`--context` adds the user's concerns for this epic as `## Owner's concerns`. The orchestrator passes them only when
the user gave some in the session, and never invents them.

### Code changes (all in `src_shared/`)

**`scope_launch.py`** (363 code lines now; target 350, limit 450; this adds about 12):

- the `redteam` mission joins `MISSIONS["refine"]`, and `DECISIONS["redteam"] = {approve, changes_required}`;
- `FOCUS["redteam"]`;
- `_assignments` gives the mission to `chosen["red_team"]`, and a red-team finding's verification goes back to the
  red team;
- its findings are parsed like a `full` round's;
- the `## Verdict` section is recorded in `review.md`, as `Suggestions` is;
- `--context` is optional for `redteam`.

**`scope_review.py`:**

- the `ROW` and `CHOSEN` regexes accept the `red_team` role;
- `redteam` joins `REVIEWING`, so a red-team round on the current commit counts as fresh;
- `summary` reports `red_team_ran`, so the loop still knows after a context compaction.

**`settled` does not require the red team.** Like the U47 challenge, the command text enforces the step:

- `/implement` checks `settled`, so a code gate would block epics that are already settled and waiting for
  implementation;
- the only marker that could exempt them is a date.

**`scope_common.py` and `scope_reviewers.py`:**

- `project_settings` reads `red_team`, with the policy default;
- the `epic --red-team` option;
- `show`, `set` and the preflight include it;
- `metrics` lists it.

### Command and doc changes

- **`src_shared/commands/epic_refine.md`:**
  - the new step 6;
  - "Finish" becomes step 7;
  - the final response adds the red team's verdict, or the user's words when they skipped it.
- **Command budget:**
  - the file is at 148 lines, its budget is 150 (enforced by `validate-pr-checks.sh`), and the step adds about 9;
  - to stay within budget, I propose deleting the 4-line "planned by an older Scope version" cleanup paragraph;
  - only Sagara's abandoned `SAG-127` (in `_deferred-abandonned/`) still has that format.
- **`src_shared/commands/reviewers.md`**: the `red_team` key and `--red-team`.
- **`docs/scope-architecture.md` and `src_codex/docs/scope-architecture.md`**:
  - the reviewer roles;
  - the refine flow: challenge, Gate 1, plan, review, settled, red team, settled.
- **`docs/lean-lifecycle-execplan.md`**: row U55.
- **`README.md` and `src_codex/docs/SCOPE-README.md`**, where they list the refine steps and the defaults.

No Claude/Codex mirroring is needed: everything is in `src_shared/` or in both copies of each doc.

## Tests

1. **`tests/unit/test_launch.py`: the `redteam` mission.**
   - It runs only the red team, using the policy default when the project sets none.
   - Its prompt carries the red-team focus and `## Owner's concerns` from `--context`.
   - It records findings as `R<n>.red-team-<model>.<i>` and records the Verdict section.
2. **A fixed red-team finding goes to the red team for verification.** A maintained rejection goes to the
   adjudicator.
3. **The audit workflow rejects the `redteam` mission.**
4. **`tests/unit/test_review_state.py`:**
   - `red_team_ran` is false before the round and true after it;
   - `settled` behaves as before;
   - a `review.md` written before U55 parses unchanged.
5. **`tests/unit/test_reviewers.py`:**
   - `show`, `set` and `epic --red-team`;
   - the preflight covers the red team;
   - a red team on the same model as a reviewer gets a different name;
   - the metrics table has its row.
6. **`tests/workflow/test_lifecycle.py`.** The refine flow adds the sequence red team, fix, verify, settled.

## Validation and delivery

- Branch `feat/refine-red-team`, from main, in a worktree under `tmp_debug/`. It does not depend on U51 or on
  U52–U54.
- Before committing, run:
  - `git diff --check`;
  - the install smoke test, checking that `reviewer-redteam.md` lands in `.claude/commands/epic_refine/` and
    `plugins/scope/commands/epic_refine/`;
  - `SCOPE_PYTHON=$PWD/tmp_debug/ci-venv/bin/python scripts/validate-pr-checks.sh`, with 100% coverage.
- Make one commit for U55.
- Do not merge or push without the owner's word.
- Sagara gets this only after a Scope reinstall, which the owner is holding.

## Choices for the owner

1. **Who verifies a red-team fix.**
   - Recommended: the red team itself, which is how every other finding works.
   - The alternative is the refine reviewers. That costs nothing extra, but they did not see the problem.
2. **Enforcing the step.**
   - Recommended: the command text plus a `red_team_ran` status field, as for U47.
   - A `settled` gate in code would also stop epics that are already refined.
3. **The 150-line budget.**
   - Recommended: delete the old-format cleanup paragraph.
   - Otherwise, I will find about 7 lines to tighten elsewhere in `epic_refine.md`.

## Out of scope

- Merging the U47 challenge into the red team. The challenge works on the criteria before Gate 1. The red team works
  on the plan after the review.
- Red teams in `/audit_epic` or `/prd_refine`.
- Adding a red team to epics that are already refined.
