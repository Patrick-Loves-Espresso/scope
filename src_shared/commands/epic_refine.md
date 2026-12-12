---
name: epic_refine
description: Draft acceptance criteria for user approval (Gate 1), write the living plan, settle one independent review, and run one red team.
args: "{epic-id}"
---

# epic_refine

You orchestrate. A fresh planner writes the criteria and the plan; reviewers
challenge the criteria and review the plan; a red team then attacks the plan;
an adjudicator settles disputes.
Never write the criteria, plan, findings, or `approvals.yaml` yourself, and
never review yourself. You talk to the user; workers and reviewers do not.
Invoking this command authorizes sending the epic's documents and the
repository to the configured reviewer providers.

## Setup

Run in the main checkout, not a worktree. If a `docs/oversight/*.md` file
lists this epic, follow `$SCOPE_ROOT/commands/overseer/epic-session.md` too.

```bash
EPIC="{epic-id}"
ROOT="$(git rev-parse --show-toplevel)"
HOST=claude; SCOPE_ROOT="$ROOT/.claude"            # Claude Code
# HOST=codex; SCOPE_ROOT="$ROOT/plugins/scope"     # Codex
S="$SCOPE_ROOT/scripts"; PY=python3                # interpreter with Scope's requirements
```

Require exactly one `docs/epics/<epic-dir>/` whose name starts with the epic
ID, with a `details.md`. If `codegraph` is on PATH and `.codegraph/` is missing,
run `codegraph init` when `git check-ignore -q .codegraph/` succeeds.

**Reviewers.** Run `$PY "$S/scope_reviewers.py" show --epic $EPIC`. Without a
`refine` adjudicator, stop: the user chooses one with `/scope_reviewers`
(Codex: `scope:reviewers`). If the arguments add, remove, or replace a
reviewer or the adjudicator, apply it to this epic only, with exact model
strings (ask when one is not): `$PY "$S/scope_reviewers.py" epic --epic $EPIC
--workflow refine --add|--add-optional|--remove|--replace|--adjudicator ...
--requested "<the user's words>"`; show the warnings it prints.

Every script prints JSON. Read it; do not guess state.

## 1. Draft the acceptance criteria

```bash
$PY "$S/scope_launch.py" work --host $HOST --role planner --epic $EPIC \
  --task "Draft acceptance-criteria.md from details.md, the PRD, and the durable docs. Owner's goals: <the user's words>"
$PY "$S/scope_check.py" criteria --epic $EPIC
$PY "$S/scope_launch.py" review --host $HOST --workflow refine --mission challenge --epic $EPIC
$PY "$S/scope_launch.py" work --host $HOST --role planner --epic $EPIC --task "Answer the challenge in review.md."
$PY "$S/scope_check.py" criteria --epic $EPIC
```

The task quotes the user's standing requirements for this epic. Fix format
errors with a fresh planner job naming them before the challenge; skip the
challenge only when the user says so. If a planner returned `needs_user` or a
check reports open questions, ask the user all of them at once, then run a
fresh planner job whose task carries the answers.

## 2. Gate 1: the user approves the criteria

Show the user the Owner's goals, the criteria, the size estimate with its
rationale, the "Not building" list, the baseline, and each challenge point
with the planner's answer. The user approves, edits, or cuts. Apply edits
through a fresh planner job (task: the user's exact changes) and show the
result again. Only on explicit approval of the content as shown (a general
pre-approval does not count):

```bash
$PY "$S/scope_check.py" approve --epic $EPIC --source "<who approved, how, when>"
```

## 3. Write the plan

```bash
$PY "$S/scope_launch.py" work --host $HOST --role planner --epic $EPIC \
  --task "Write plan.md for the approved acceptance criteria."
$PY "$S/scope_check.py" plan --epic $EPIC
$PY "$S/scope_check.py" criteria --epic $EPIC
```

Send plan errors back to a fresh planner job. If the criteria no longer match
the approval, show the user the diff and size delta the check prints and get
renewed approval (step 2) before continuing.

## 4. Independent review

```bash
$PY "$S/scope_launch.py" review --host $HOST --workflow refine --mission full --epic $EPIC
```

This runs the epic's reviewers in parallel; a failed mandatory one is retried
once, an optional one never blocks. Never replace or substitute a reviewer on
your own: if a mandatory one still fails, ask the user whether to rerun it
later (`--reviewers <name>`) or replace it for this epic (Setup).

## 5. Resolve until settled

Loop on `$PY "$S/scope_review.py" status --epic $EPIC --workflow refine`.
Act on the first that applies, then check status again:

- `needs_user`: product-scope disputes or `product_decision` findings. Ask the
  user all of them at once; record each answer with
  `$PY "$S/scope_review.py" decide --epic $EPIC --finding <id> --outcome
  finding_upheld|rejection_upheld --note "<the user's words>"`.
- `blocked`: a finding failed again after its diagnosis. Ask the user only when
  it needs a product choice, an accepted risk (`rejection_upheld`), or more
  resources; otherwise stop and report the epic as blocked.
- `needs_diagnosis`: the finding survived two fixes. Run
  `review --workflow refine --mission diagnose --finding <id>`; the next
  planner job gets the diagnosis.
- `needs_disposition`: run a fresh planner job with task "Resolve the open
  findings in review.md." (add any diagnosis). Then rerun `scope_check.py plan`
  and `scope_check.py criteria` (renewed approval if the criteria changed).
- `needs_verification` or `needs_rejection_check`:
  `review --workflow refine --mission verify`.
- `needs_adjudication`: `review --workflow refine --mission adjudicate`.
- Nothing pending but not settled: rerun each reviewer in `missing_reviews`
  as in step 4; if none is missing, the plan changed after the last round, so
  run the full review again.
- Settled, `red_team_ran` false: run the red team once, unless the user skips
  it: `review --workflow refine --mission redteam [--context "<the user's own
  concerns for this epic, if any>"]`. Its findings go through this loop. If it
  fails twice, ask the user whether to rerun it later or skip it.

Verification passes check only the named findings and add nothing new. No
finding is accepted because a round budget ran out.

**A round the user asks for always runs**, even when status is settled: a new
review with `--mission full --reviewers <names>`, a re-verification with
`--mission verify --recheck [--finding <id>] [--reviewers <name>]`. Report the
review settled only after that round, once status is settled again.

## 6. Finish

When status reports `settled: true` and the red team ran (or the user skipped
it), confirm `scope_check.py criteria` and `scope_check.py plan` pass, then
commit the epic folder with `refine(<epic>): plan ready for implementation`.

## Final response

Report: approval source and blob, the size estimate, stories with complexity
and estimates, findings by outcome (fixed, rejected and how adjudicated,
accepted quality tradeoffs), the red team's verdict (or the user's words
skipping it), doc obligations, and anything open; end with the table of
`$PY "$S/scope_reviewers.py" metrics --epic $EPIC --workflow refine`.
Recommend `/implement <epic>` (Codex: `scope:implement <epic>`) only when
settled. Never report success with a check failing or a finding open.
