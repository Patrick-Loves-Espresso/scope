# Plan: proportionate test runs (U52–U54)

Status: draft, 2026-12-11. The owner asked for a plan of changes a, b and c from the Sagara backend overseer's proposal
(`sagara/tmp_debug/scope-test-speed-proposal.md`; Scope's reply: `tmp_debug/scope-test-speed-reply.md`). Nothing is
built yet.

## Problem

Sagara's full unit suite now takes 24–30 minutes, and an epic runs it 4 to 5 times:

- at every milestone;
- in the final run;
- once per audit fix round (`remediation`);
- once more at merge (an overseer practice, outside Scope).

Scope already lets a plan mark a command `final_only`, but planners use it only for live or benchmark commands, and
`remediation` runs ignore it.

## Goal

A slow suite runs in full once before the audit and once when the audit settles; scoped tests cover the steps in between.
Gate 2 still needs a passing run of every command on the merged-ready branch.

## U52 — Planner guidance: a slow suite waits for the final run (change a)

Text only. No runner change: `final_only` already exists.

**`src_shared/workers/planner.md`**, the Validation bullet. It adds that when the project's full test suite is slow
(it takes several minutes; the project's AGENTS.md or CLAUDE.md, or the baseline, says how long):

- the planner marks it `final_only` and adds a scoped entry for the other runs;
- the scoped entry covers the test folders of the packages the epic touches, plus **every test file mapped to a
  criterion**. Otherwise a criterion due at a milestone or in a remediation run reports `missing`;
- the coverage check of new and changed code is marked `final_only` too, because a scoped run writes partial coverage.

**`…/epic/plan.md` template**, the Validation section and its example. It shows the pattern: `unit` marked
`final_only`, a `unit_scoped` entry, and `diff_cover` marked `final_only`.

**No threshold in config.** "Several minutes" stays a judgment for the planner. A number would need a policy key, and
nothing reads it.

## U53 — Remediation runs skip final-only commands; Gate 2 needs a full run (change b)

**`src_shared/scripts/scope_verify.py`**:

- **`cmd_run`:**
  - Only the `final` run executes `final_only` entries. Named milestones and `remediation` record them as
    `not_run: final only`.
  - The stop-at-first-failure rule stays as it is: named milestones stop, while `final` and `remediation` run every
    command they execute.
  - Required criteria:
    - `final`: all criteria;
    - `remediation`: all criteria except those that only a final-only command proves (the existing `later` set);
    - named milestones: unchanged.
- **`coverage()`** (used by `covers`, `/audit_epic` and `gate2`):
  - The run that covers HEAD must have run every entry: no row may say `not_run: final only`. The reason it reports
    is "the latest run skipped final-only commands; run `--milestone final`".
  - A remediation run of a plan with no `final_only` entries still covers HEAD, as it does today.

**`src_shared/commands/audit_epic.md`** (121 lines; about 3 lines are added). Once the status is settled, if `covers`
fails:

- run `scope_verify.py run --milestone final`;
- on failure, take the `needs_disposition` route: a fresh implementer, then remediation, then a full audit;
- the audit passes only when `covers` passes.

**Effect:**

- One full run before the audit (`/implement`'s final run, unchanged).
- Scoped remediation runs during the fix rounds.
- One full run once the audit settles. That run commits only `verification.yaml`, which is evidence, so the audit still
  covers the branch.
- An epic with no fix rounds stays at a single full run, because `covers` already passes.

## U54 — Each command's duration in verification.yaml (change c)

In `_run_command`, `row["seconds"] = result["duration_seconds"]`. `scope_providers.run` already measures it.

The figure is `time.monotonic` time, which stops while macOS sleeps (see open item 01M8W81QR8MFBVPRTTE875B401). A run
that spans a sleep under-reports, and the docs will say so.

## Docs

- `docs/scope-architecture.md` and `src_codex/docs/scope-architecture.md`, the verification paragraph:
  - only the final run executes final-only commands;
  - remediation runs skip them;
  - `covers` and Gate 2 need a run that executed every command;
  - each row records its seconds.
- `docs/lean-lifecycle-execplan.md`: rows U52, U53 and U54.
- `src_shared/commands/implement.md` is unchanged: its final run already executes everything.

All changes live in `src_shared/` or in both architecture copies, so no Claude/Codex mirroring is needed.

## Tests (`tests/unit/test_verify.py`, `tests/unit/test_check.py`, `tests/workflow/test_lifecycle.py`)

1. A remediation run skips a `final_only` command, records it as `not_run: final only`, and leaves the criteria only it
   proves pending. A criterion mapped to a test that the scoped entry ran passes.
2. `covers` rejects a passing remediation run that skipped a final-only command, then accepts it after a `final` run on
   the same commit.
3. A remediation run of a plan without `final_only` entries still covers HEAD (today's behaviour).
4. `gate2` is blocked while the latest run skipped final-only commands.
5. Every command row in `verification.yaml` carries `seconds`. A timed-out command records the elapsed time too.
6. The lifecycle workflow test adds a `final_only` command and checks the run sequence `M1, M2, final, remediation,
   final`.

## Validation and delivery

- Branch `feat/test-speed` in a worktree under `tmp_debug/`.
- Before committing, run `git diff --check`, the install smoke test, and
  `SCOPE_PYTHON=$PWD/tmp_debug/ci-venv/bin/python scripts/validate-pr-checks.sh` (100% coverage).
- One commit per U-number.
- No merge or push without the owner's word.
- Sagara gets these only after a Scope reinstall, which the owner is holding. Its planner then needs a slow-suite figure:
  AGENTS.md still says 4m43s, and the backend overseer is updating that.

## Out of scope

- Proposal d (a rerun in `/wrap_epic` when main moved).
- Test selection tools (codegraph, testmon).
- Sagara's suite profiling and its AGENTS.md text.
