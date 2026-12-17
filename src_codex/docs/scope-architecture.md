# SCOPE - Simple Claude/Codex Orchestrator for Product Engineering

**Status:** Implementation (Scope 2.0, the lean lifecycle)

The design rationale and the evidence behind it are in the Scope repository's
`docs/scope-simplification-plan.md`. This document describes how Scope works
now. For Codex, read `/command` as `scope:command`.

---

## Table of Contents

- [1. Overview](#1-overview)
- [2. File Structure](#2-file-structure)
- [3. Commands](#3-commands)
- [4. The Epic Lifecycle](#4-the-epic-lifecycle)
- [5. Epic Artifacts](#5-epic-artifacts)
- [6. Launcher, Runner, and Checker](#6-launcher-runner-and-checker)
- [7. Review Rules](#7-review-rules)
- [8. Verification Rules](#8-verification-rules)
- [9. Simplicity and Size](#9-simplicity-and-size)
- [10. Agents and Skills](#10-agents-and-skills)
- [11. Documentation Structure](#11-documentation-structure)
- [12. Architectural Decisions](#12-architectural-decisions)
- [13. Guardrails Against Regrowth](#13-guardrails-against-regrowth)

---

## 1. Overview

Scope makes AI coding agents work like a disciplined product team that the
user directs rather than babysits: aligned with the user's intent, grounded in
durable documentation, and independently verified before anything is merged.

What carries the value, and is kept:

- the user approves the acceptance criteria (Gate 1) and the exact merged
  commit (Gate 2);
- durable documentation is an output of every epic, and the audit checks the
  docs against the code in both directions;
- a different provider reviews the plan and audits the result, and rejected
  findings are adjudicated by someone other than the author;
- tests are executed by Scope's runner, never reported by a model;
- implementation happens in a git worktree.

What Scope no longer does: story groups, debugging jobs, hash-bound receipts,
seals, manifests and their legacy readers, full-tree snapshots, all-provider
preflight barriers, and custom proof parsers. Git records what changed and
when; a small set of epic files records what was approved, reviewed, and
verified.

```
 user ──► command (Claude Code or Codex session: the only orchestrator)
               │
               ├── scope_launch.py work    ──► planner / implementer (host provider)
               ├── scope_launch.py review  ──► the epic's reviewers and adjudicator (read-only)
               ├── scope_reviewers.py      ──► reviewer settings, preflight, metrics
               ├── scope_oversee.py audit  ──► an overseer's drift audit by the audit reviewers (read-only)
               ├── scope_verify.py         ──► runs the plan's validation commands
               ├── scope_review.py         ──► finding states from review.md
               └── scope_check.py          ──► criteria, plan, Gate 1, Gate 2, merge
```

---

## 2. File Structure

### 2.1 This Repository

```
scope/
├── src_shared/
│   ├── commands/        # Workflow commands (shared by Claude and Codex)
│   ├── workers/         # planner.md, implementer.md, reviewer.md
│   ├── scripts/         # scope_launch, scope_providers, scope_review, scope_verify, scope_check, scope_oversee, scope_common
│   ├── config/          # scope-policy.yaml (the only policy file)
│   ├── governance/      # simplicity-and-size.md, criteria-writing.md, developer-checklist.md
│   ├── agents/          # Standalone roles
│   ├── skills/          # project-documentation, project-tracking
│   └── docs/            # Reference docs installed for Codex
├── src_claude/agents/   # Claude model routing for the developer agent
├── src_codex/           # Codex plugin manifest, workflow skill, docs, developer agent
├── tests/
│   ├── workflow/        # Black-box lifecycle test with fake provider CLIs
│   └── unit/            # Focused tests of the scripts
└── docs/                # This document, the simplification plan, lessons
```

### 2.2 Target Project

```
your-project/
├── .claude/ or plugins/scope/   # commands, workers, scripts, config, governance, agents, skills
├── docs/
│   ├── product/                 # strategy, definition, reference, decisions.md (PDRs)
│   ├── architecture/            # current state only: arc42 01-13, ADRs, 13-specs
│   ├── epics/<epic>/            # the epic's files while it is being refined and built
│   ├── epics/_implemented/<epic>/
│   ├── oversight/<name>.md      # an overseer's state and handoff; <name>/checks/ and <name>/notes/ beside it
│   └── lessons-learned/
├── wip/<epic-id>/               # worktree on branch epic/<epic-id>
└── tmp_debug/scope-runs/<epic>/ # git-ignored prompts, transcripts, and test logs, worktree jobs' included
```

---

## 3. Commands

| Command | What it does |
|---|---|
| `/prd_create` | Interview the user for a first-pass PRD |
| `/prd_refine` | Refine the PRD with a checklist |
| `/prd_breakdown` | Break the PRD into epics with dependencies |
| `/epic_refine {epic}` | Criteria and Gate 1, plan, one review by the epic's reviewers |
| `/implement {epic}` | Worktree, one implementer, runner verification, then the audit |
| `/audit_epic {epic}` | Audit by the epic's reviewers with fix, verify, and adjudication |
| `/wrap_epic {epic}` | Gate 2 on the exact commit and the pinned merge |
| `/sync_product [epic]` | Update product docs after scope-changing work |
| `/overseer {name} [epics]` | Oversee a program of epics: drift audits at Gate 1, plan and merge, the user's decisions prepared |
| `/scope_reviewers` (Codex: `scope:reviewers`) | Choose the reviewers and adjudicator per workflow, with a preflight |
| `/re_documentation`, `/re_ops` | Reverse engineer docs from an existing codebase |
| `/decision`, `/lesson`, `/audit_decisions` | Capture decisions and lessons |
| `/session-handoff` | Write an ephemeral handoff for a fresh session |

Each lifecycle command prompt is at most 150 lines. The prompts describe the
orchestration; the scripts do the deterministic work.

---

## 4. The Epic Lifecycle

```text
/prd_breakdown ─► details.md
/epic_refine
  1. planner drafts acceptance-criteria.md (size estimate, "not building")
  2. GATE 1: user approves → approvals.yaml (blob hash + commit)
  3. planner writes plan.md
  4. the epic's reviewers review; fix or reject; verify; adjudicate
     then the red team attacks the settled plan once; same loop
/implement  (worktree wip/<epic>, branch epic/<epic>)
  5. one implementer: commit per story, size check per story, runner per milestone
  6. docs finalized, epic folder archived on the branch
  7. final runner verification
/audit_epic
  8. the epic's reviewers audit (docs <-> code); fix, verify, adjudicate until settled
/wrap_epic
  9. GATE 2: user approves the exact commit
 10. --no-ff merge of that commit with approval trailers; worktree removed
```

### 4.1 `/epic_refine`

Runs in the main checkout. A planner job drafts `acceptance-criteria.md`;
`scope_check.py criteria` checks its structure; product questions go to the
user in one batch. Before Gate 1 the planner runs the project's existing
tests, lint, and type checks and records pre-existing failures under
"Baseline"; whether to fix them is a product question. The draft carries
the user's standing requirements as "Owner's goals". The epic's refine
reviewers then challenge it (`review --mission challenge`, U47): what breaks or
is missing against those goals, and what is over-built or could safely be
smaller. A challenge round is recorded in `review.md` but tracks no findings
and counts as no review; a planner job answers each point (revised, declined,
or a question for the user). At Gate 1 the user approves the Owner's goals,
the criteria, the size estimate, the "not building" list, and the baseline as
shown, having seen each challenge point and its answer; `scope_check.py approve` commits the file and records its
git blob hash and commit in `approvals.yaml`.
A planner job then writes `plan.md`, which `scope_check.py plan` checks; its
validation must declare a `lint` and a `types` check (`required_checks` in the
policy) with the project's own commands (for example `ruff check .` and `mypy`,
or `eslint .` and `tsc --noEmit`). A language the epic changes without such a
tool, or with the tool not installed, is a Gate 1 question: add the standard
tool in the epic, or list the check in `unavailable_evidence` with the user's
reason (U44). One
full review by the epic's reviewers follows, and the orchestrator loops on
`scope_review.py status` (section 7) until the review is settled.

The epic's red team then attacks the settled plan once (`review --mission
redteam`, U55) unless the user skips it. Its brief
(`commands/epic_refine/reviewer-redteam.md`) is adversarial: the approved
criteria and the user's decisions in `review.md` are settled ground, findings
already there are not repeated, and each finding gives a concrete failure
scenario with file:line evidence and the smallest fix; it ends with a verdict
on whether the plan is safe to implement, recorded in `review.md`. Its
findings are tracked like any other and loop through section 7 until the
review is settled again; the red team verifies its own fixes. `status`
reports `red_team_ran`; settlement does not require it, so epics refined
before U55 stay settled.

### 4.2 `/implement`

Requires approved, unchanged criteria, a valid plan, and a settled refinement
review. It creates `wip/<epic>` on branch `epic/<epic>` and launches one
implementer, which works through the plan, commits per story, runs
`scope_verify.py size` after each story and `scope_verify.py run` at each
milestone, finalizes the durable docs, and archives the epic folder to
`docs/epics/_implemented/`. It stops with `needs_check` for a size overrun or
a departure from the reviewed plan (a new migration, a changed permission
boundary, a new or changed external contract, a dropped proof or doc
obligation); another provider classifies it. Scope growth goes to the user;
implementation growth continues and is shown at Gate 2. A change to the
criteria is re-approved on the branch. The orchestrator then runs the final
verification and executes `/audit_epic`.

### 4.3 `/audit_epic`

The epic's reviewers audit the branch: the diff against the criteria, the
plan and its decision log, the verification record and its logs, and the final
docs against the code in both directions. They also flag over-engineering in
the delivered code. The implementer fixes or rejects findings, the runner
re-verifies, and the loop of section 7 continues until settled. A failed
mandatory reviewer is retried once; an optional one never blocks; a reviewer
is replaced only at the user's request for that epic. Until every mandatory
reviewer completes, the audit is incomplete and blocks Gate 2.

### 4.4 `/wrap_epic`

`scope_check.py gate2` confirms that the criteria match their approval, the
audit is complete, settled, and still covers the branch, and the verification
covers the branch head, then prints the Gate 2 summary. After the user
approves that exact SHA, `scope_check.py merge` re-checks, refuses if the
branch moved, merges the commit into the base branch with `--no-ff` and the
trailers `Scope-Approved-Commit`, `Scope-Approved-By`, and `Scope-Approved-On`,
and removes the worktree; its report ends with the remaining post-epic tasks
(U50). The approved branch is never modified. Only an
explicit user request records a waiver for an incomplete audit, one per
missing provider review, and only when at least one independent review
completed; it is a quality risk, never a pass. Gate 2 also lists each
criterion missed and accepted (below), with its figure and the user's words.

### 4.5 `/overseer`

When several epics are refined and implemented in parallel by separate
sessions, one overseer session holds them to the program's decided items and
interfaces. `docs/oversight/<name>.md` is its state and handoff: the user's
mandate, the sources of truth, the decided items with their sources, the
epics and their checkpoints, the interfaces and shared files, the queue, and
the user's decisions. At Gate 1, when a plan is ready (one comparison of all
plans refined in parallel), and before merge, the overseer fills
`commands/overseer/drift-audit.md` and runs `scope_oversee.py audit`: the
project's audit reviewers audit the same prompt, read-only and in parallel.
It verifies every major finding before keeping it, writes the check under
`docs/oversight/<name>/checks/`, puts decisions to the user, and relays
corrections in `docs/oversight/<name>/notes/<epic>.md`. `/epic_refine`,
`/implement` and `/wrap_epic` read an overseen epic's note through
`commands/overseer/epic-session.md`, apply the drift rule (no change to a
decided item, scope between epics, or an interface without the user), and
say when a check is due. The overseer flags; the user decides. It never
edits an epic's criteria, plan, review, or approvals.

---

## 5. Epic Artifacts

| File | Written by | Content |
|---|---|---|
| `details.md` | `/prd_breakdown` | Goal, scope, non-goals |
| `acceptance-criteria.md` | Planner; approved by the user | `AC-NNN` criteria, size estimate, "not building", baseline, open questions |
| `approvals.yaml` | `scope_check.py approve` only | Blob hash and commit of the approved criteria, source, date |
| `plan.md` | Planner, then implementer | ExecPlan: approach, milestones, stories, validation, criterion→test map, doc obligations, concepts, logs |
| `review.md` | `scope_launch.py` (rounds), authors (dispositions) | All findings with dispositions, verification, adjudication, checks, user decisions |
| `verification.yaml` | `scope_verify.py run` only | One run per milestone: tested commit, commands, counts, criteria, size, problems |

Machine-read parts of `acceptance-criteria.md` and `plan.md` are fenced blocks
tagged `yaml scope`. **Evidence commits:** `verification.yaml` names the tested
commit; a later commit stays covered only when it changes nothing but
`verification.yaml` or `review.md`.

---

## 6. Launcher, Runner, and Checker

| Script | Responsibility |
|---|---|
| `scope_providers.py` | Provider command lines, preflight, run with timeout and process-tree kill, a private data directory per OpenCode run |
| `scope_launch.py` | `work` (planner, implementer) and `review` (full, challenge, verify, adjudicate, check, diagnose) jobs |
| `scope_review.py` | `review.md` parsing, finding states, `status`, user `decide` |
| `scope_verify.py` | `run`, `size`, `covers`, `lines` |
| `scope_check.py` | `criteria`, `approve`, `plan`, `gate2`, `merge`, `waive`, `accept-miss` |
| `scope_reviewers.py` | `show` (with `--preflight`), `set` (the project's), `epic` (one epic's request, in `review.md`), `metrics` (one epic or `--all`) |
| `scope_oversee.py` | `audit`: the project's audit reviewers, read-only and in parallel, on an overseer's filled drift-audit prompt; reports under `tmp_debug/scope-runs/oversight-<name>/`, nothing committed |

Every script prints JSON. Provider invocation keeps the flags proven in Scope
1.x: Claude runs with `--print --safe-mode --strict-mcp-config --no-chrome
--no-session-persistence --permission-mode dontAsk`, and its reviewers may use
only read tools and read-only `git`/`codegraph` commands; Codex runs `exec
--ephemeral --ignore-user-config` with a `read-only` sandbox for reviewers and
`workspace-write` for workers (implementers in a worktree also get the git
directory via `--add-dir` so they can commit), and its reviewers get the
CodeGraph MCP server through `-c mcp_servers.codegraph.*` when the checkout has
an index (U40); OpenCode 2 runs `--standalone --agent
plan` with the effort as the model's `#variant` and a private data directory
per run, because concurrent runs on its shared SQLite database fail; without
`--standalone` that private directory would start a second background service
on the user's port and fail (U48). Claude workers run with background tasks
disabled and shell timeouts raised to the job's limits, so a long test run
stays in the foreground instead of dying when the `--print` session ends. Preflight checks each CLI's version (against
`min_cli_versions` in the policy), flags, authentication, or model catalog.
Every process the launcher starts runs with `DIRECTOR_BIN` set to a missing
path, so an installed Director's hooks reach only the orchestrating session
(U31, L38); `repo_root()` adds `.director/` to the exclude in the git common
directory, which every worktree reads (L39). Both are no-ops without Director.
Reviewers run in parallel; there is no all-provider barrier. In refinement and
audit, a failed mandatory reviewer or adjudicator is retried once. Scope never
replaces a reviewer on its own: only the user's request, recorded with their
words in `review.md`, changes one epic's reviewers. Reviewer output is parsed
leniently about Markdown decoration and separators (`verified.`,
`**R1.claude.1**`, `**DECISION:**`) and strictly about content: only assigned
finding IDs and allowed outcome words count.

**Reviewers.** A reviewer is a CLI (`claude`, `codex`, or `opencode`), the
exact model string it takes, and an effort; its name, used in finding IDs,
derives from the model (`zai/glm-5.3` → `glm-5-3`). Each workflow (`refine`;
`audit`, which also serves `/implement`'s checks) has mandatory and optional
reviewers and one adjudicator; `refine` also has one red team, named
`red-team-<model>` so it may share a reviewer's model, defaulting to the
policy's `default_red_team` (Codex GPT-6.3 Astra, high). The project's choices
live in
`.scope/reviewers.yaml`, written only by `/scope_reviewers` and never touched
by the installers. Without it the policy's defaults apply (Claude and Codex)
with no adjudicator, so refinement and audit stop until the user chooses one;
Scope assumes no model. `max` effort is used only when the user asks for it.
`/epic_refine` and `/audit_epic` end with `scope_reviewers.py metrics`: per
reviewer the model and effort, runs (failed ones noted), time, findings by
severity as `n (unique)`, fixed and rejected, and the adjudicator's runs and
findings judged; `--all` adds up every epic.

The launcher appends `governance/simplicity-and-size.md` to every worker and
reviewer prompt, so the rules reach the model without depending on it choosing
to read them. It appends `governance/criteria-writing.md` to the planner's
prompt as well (U45). `config/scope-policy.yaml` holds the worker model routing per
host provider, the default reviewers per workflow, the retry count, the
minimum CLI versions, timeouts, and the size limits.

---

## 7. Review Rules

Reviewer rounds are appended to `review.md`, each with the commit it reviewed.
Findings are `blocking`, `major`, or `minor`; severity is not maximized across
reviewers. Suggestions are optional and untracked.

- **Dispositions.** The author (planner or implementer) sets `fixed`,
  `rejected` (with a reason), `disproportionate` (a minor fix that would add a
  requirement or mechanism), or `duplicate of <id>`, and may raise a minor to
  major.
- **Verification.** The reviewer that raised a finding verifies the fix. A
  verification pass checks only named findings and adds nothing new; it
  repeats only for findings still open. Fixed minors ride along with a pass
  that runs anyway; otherwise they close unverified.
- **Rejections.** A rejected blocking or major finding, any
  `disproportionate` rejection, and any security or data-integrity rejection go
  back to the raising reviewer. If it maintains the finding, the adjudicator
  examines it from scratch. Product-scope disputes go to the user. Other
  rejected minors stand as accepted quality tradeoffs, shown at Gate 2.
- **Optional reviewers and replacements.** An optional reviewer's blocking
  and major findings must be resolved; its minor findings never block. A
  finding is resolved whoever raised it: a replaced reviewer's findings are
  verified by its replacement, a removed reviewer's by the first remaining
  mandatory reviewer that did not raise them, credited to the raiser. Authors
  mark repeats across reviewers as duplicates; the metrics count unique
  findings from these marks.
- **Stuck findings.** Two failed fixes trigger an independent diagnosis and a
  fresh author; a failure after the diagnosis goes to the user only for a
  product choice, an accepted risk, or more resources, and otherwise blocks
  the epic. No finding is accepted because a budget ran out.
- **Complete, fresh, settled.** A round succeeds when every mandatory
  reviewer in it completed (or, in an audit, was waived); an optional reviewer
  may fail, and failed rounds count for nothing. A review is complete when
  every mandatory reviewer completed a full round on the content of the latest
  full round (a rerun of a missing reviewer counts), fresh when nothing but evidence
  changed since the last successful reviewing round, and settled when it is
  complete, fresh, and every finding is closed. A finding's duplicates add their raisers, severity, and
  category to it; two failed verification rounds, not two reviewer answers,
  trigger a diagnosis. An explicit `--reviewers` choice cannot break these
  rules: a verifier must have raised the finding or replace its raiser, and
  adjudication always goes to the adjudicator.
- **Requested rounds.** A round the user asks for always runs, even when the
  review is settled: a new full round, or `--mission verify --recheck`, which
  re-sends closed findings to the reviewer that raised them (`still_open`
  reopens a finding).

---

## 8. Verification Rules

`scope_verify.py run` requires a clean, committed state. It runs each
validation command of the plan with a POSIX `sh -c` in its own process group
(a timeout stops the whole group), replacing `{junit}` with a fresh log path, and reads the JUnit XML that standard reporters write (pytest
`--junitxml`, `gotestsum --junitfile`, a Jest or Vitest JUnit reporter). A run fails on
a non-zero exit, a missing JUnit file, a failure or error in the XML, or a skip
without a reason. Each criterion's mapped tests must have run and passed,
except an accepted miss (U49): `scope_check.py accept-miss` records the
user's acceptance, the measured figure, and their words in `approvals.yaml`
(a renewed Gate 1 clears them), and its bar test, still mapped, runs as an
expected failure that must fail; the run records it as `missed, accepted`;
`command:<id>` maps a criterion to an exit-code-only command and is recorded as
such. Milestone runs require a criterion once every story listing it is
finished; `final` and `remediation` runs require all. Milestone runs also
skip commands marked `final_only` (the `criteria` they alone prove are due
only in the final run) and stop at the first failing command; final and
remediation runs run every command. A command may name a `group` (U56):
consecutive grouped commands form one block whose groups run at the same time
(each group in plan order), and the next command starts once every group has
finished; plans without groups run exactly as before. Each command keeps its
own logs, JUnit file, timeout and row, in plan order; at a milestone a failure
stops commands not yet started, while running ones finish. Coverage of new and
changed code is checked by a standard tool declared as a `check` command;
concurrent coverage runs write separate `COVERAGE_FILE`s that a later check
combines with `coverage combine`.

`scope_verify.py size` counts production code lines added since the epic
branch forked (comments, docstrings, and blank lines excluded, by pygments)
against the plan's cumulative estimate for finished stories. Growth above 1.5×
(D3) triggers an independent check; after an accepted implementation-growth
check, the 1.5× test applies to the growth since then. It also reports each
changed module's code lines against 350/450 and changes outside the planned
paths.

---

## 9. Simplicity and Size

`governance/simplicity-and-size.md` is the one governance file every worker
and reviewer receives. It states the over-engineering tendency it counters and
the rules: build the minimum that satisfies the criteria, validate only at
boundaries, handle only errors that can occur, no single-use abstractions,
reuse first, fewer concepts and lines. Story complexity is scored 0–10 with a
maximum of 7; a story-size guideline, not a limit, suggests about 200
production code lines at complexity 6–7 and 300 below (U42), and an
epic-size guideline about 2,500 for the whole epic, above which the planner
proposes a split (U43); modules target 350 code lines with a hard limit of
450. Above a limit the agent splits or records an exception that a reviewer
judges; the runner only reports.

---

## 10. Agents and Skills

Standalone agents (`architect`, `developer`, `product-owner`, and the
reverse-engineering roles) serve work outside the lifecycle commands; inside
them, the worker prompts in `workers/` apply.

- **project-documentation**: the documentation structure, templates (arc42 +
  C4 technical, Atlassian Blueprint product, epic templates), and the
  current-state rule.
- **project-tracking**: local YAML tracking by default; Jira adapters optional.

---

## 11. Documentation Structure

`docs/architecture/` holds the current state only: arc42 sections, specs,
schemas, and ADRs. Superseded content is replaced, not appended; nothing dated
or in-progress goes there. Epic working papers stay in the epic folder,
lasting decisions become ADRs (listed in `09-adr-summary.md`), product
decisions go to `docs/product/decisions.md`, lessons to
`docs/lessons-learned/`, and current behavior and contracts to the arc42
sections and `13-specs/`. The implementer applies this rule when it finalizes
an epic's docs, and the audit checks it.

System, backend, and frontend architecture each use the arc42 `01`–`13` tree
(`docs/architecture/`, `backend/`, `frontend/`); `13-specs/` is the canonical
home of machine-readable contracts.

---

## 12. Architectural Decisions

**12.1 One orchestrator, fresh workers.** The command is the only process that
talks to the user. Workers and reviewers run in fresh provider processes with
their own context, so the plan, not a conversation, carries the work.

**12.2 One implementer by default.** Current models sustain a whole epic.
Milestones, per-story commits, and the plan's logs make a long job resumable;
the orchestrator may split the work when size, context, integrations, or
uncertainty warrant it.

**12.3 Git is the record.** Per-story commits replace attribution machinery;
the Gate 1 record is a blob hash and a commit; the merge approval lives in the
merge commit's trailers.

**12.4 Cross-provider review with adjudication.** Different models catch
different defects; the user chooses which, and the metrics show which add
value. The author never has the final word on a finding against its own work:
the raiser verifies, and the adjudicator settles disputes.

**12.5 Runner-executed tests with standard reporters.** Scope parses JUnit XML
from standard tooling instead of maintaining its own result formats.

**12.6 Native contracts over prose.** Plans and docs use project-native
contract forms (OpenAPI, schemas, SQL) in `13-specs/`.

**12.7 Local files for documentation.** Docs are Markdown in `docs/`, versioned
with the code.

**12.8 CodeGraph is optional.** When the CLI is installed, `/epic_refine` and
`/implement` create a checkout's missing index once, the runner syncs it before
each job (`scope_launch.refresh_index`), and workers and reviewers query it
read-only. Codex reviewers use the CodeGraph MCP server, which Codex starts
outside its read-only sandbox, where the CLI cannot open the index; Claude jobs
keep the CLI, because safe mode loads no MCP server. A checkout without its own
index gets no CodeGraph instruction: CodeGraph would answer from a parent
folder's index, which describes other code (U40).

---

## 13. Guardrails Against Regrowth

Two earlier simplifications grew back. To keep this one small:

- **Complexity budget:** lifecycle Python ≤ 3,000 lines, modules ≤ 450 code
  lines, each lifecycle command prompt ≤ 150 lines, one policy file.
  `scripts/validate-pr-checks.sh` reports the totals on every PR.
- **Every new rule states the model weakness it assumes** and how to test
  whether it is still needed.
- **Incidents go to lessons-learned first.** Code is added only when a lesson
  recurs and no simpler fix exists.
- **Periodic ablation:** each quarter, or on a major model release, run one
  epic with a component removed.
