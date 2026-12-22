# ExecPlan: lean post-breakdown lifecycle

This is a living plan. Keep Progress, Decision log, and Surprises current. A
fresh session resumes by reading this file, `docs/scope-simplification-plan.md`
(revision 7, the source of truth), and `git log` (the `lean-lifecycle` branch
is merged into `main` and was deleted on 2026-09-24).

## Purpose

Deliver §6 Step 1 and Step 2 of the simplification plan as one release on
branch `lean-lifecycle`: the new `/epic_refine`, `/implement`, `/audit_epic`,
and `/wrap_epic`, their templates, governance, launcher, verification runner,
structural checker, and approval record; updated `/sync_product`, `/lesson`,
`/decision`, `/session-handoff`; the documentation rule; removal of the old
lifecycle and the web-epic tools; rewritten Scope docs. Out of scope: the pilot
(Step 3), Director (D16), any other project. Do not push or merge.

## Budgets (part of done)

| Budget | Limit | How measured |
|---|---|---|
| Lifecycle Python | ≤ 3,000 physical lines | `wc -l src_shared/scripts/*.py` |
| Module size | ≤ 450 code lines (target 350) | `scope_verify.py lines` (blank, comment, docstring lines excluded) |
| Command prompt | ≤ 150 lines each | `wc -l` of the four command files |
| Policy files | 1 | `src_shared/config/scope-policy.yaml` |

## Design

### Artifacts per epic (plan §4.2)

`details.md` (unchanged), `acceptance-criteria.md` (planner; Gate 1),
`approvals.yaml` (orchestrator via `scope_check.py approve` only), `plan.md`
(planner, then implementer), `review.md` (runner appends reviewer rounds;
authors edit only `disposition` lines), `verification.yaml` (runner only).
Machine-read parts of `acceptance-criteria.md` and `plan.md` live in fenced
blocks tagged `yaml scope`; everything else is prose.

### Scripts (`src_shared/scripts/`)

| Module | Responsibility |
|---|---|
| `scope_common.py` | Epic resolution, git helper, policy load, `yaml scope` block parsing |
| `scope_providers.py` | Provider CLIs (harvested flags), preflight, process run with timeout and tree kill, final-message extraction |
| `scope_launch.py` | Worker and reviewer jobs: prompt composition (governance appended), parallel reviewers, fallback, appending rounds to `review.md` |
| `scope_review.py` | Parse `review.md`; per-finding state; `status` for the orchestrator |
| `scope_verify.py` | Run declared commands on a clean commit, JUnit counts, criterion→test check, `verification.yaml`, size check, code-line counter |
| `scope_check.py` | Criteria format and approved hash, plan structure, Gate 2 summary, pinned merge with trailers, waiver |

### Provider invocation (harvested from `scope-worker.py`/`scope-reviewer.py`)

- Claude: `--print --safe-mode --strict-mcp-config --no-chrome
  --no-session-persistence --model --effort --permission-mode dontAsk`, tool
  lists per role; reviewers read-only (`Write,Edit,NotebookEdit,Task,Agent`
  disallowed; only read-only git and CodeGraph query commands allowed in Bash).
  Safe mode skips CLAUDE.md, so the prompt tells the worker to read it.
- Codex: `exec --ephemeral --ignore-user-config --cd --model -c
  model_reasoning_effort=… --sandbox read-only|workspace-write
  --output-last-message -`; implementers in a linked worktree also get
  `--add-dir <git common dir>` so they can commit, and `--add-dir` for the
  run-log directory.
- OpenCode (any `provider/model` the user chooses, U14): `run --pure --agent
  plan --model --variant --dir <root> <prompt>`, with a private data directory
  per run (U20). Antigravity was dropped with U14 (L34).

### Script interfaces (all print JSON; `--root` defaults to the current git top level)

```text
scope_launch.py work    --host claude|codex --role planner|implementer --epic E --task TEXT
scope_launch.py review  --host H --workflow refine|implement|audit
                        --mission full|verify|adjudicate|check|diagnose --epic E
                        [--finding ID] [--context TEXT] [--size] [--reviewers a,b] [--recheck]
scope_reviewers.py show [--epic E] [--preflight]
scope_reviewers.py set  --workflow refine|audit|both <changes> [--allow-max]
scope_reviewers.py epic --epic E --workflow refine|audit <changes> --requested TEXT [--allow-max]
                        changes: --add|--add-optional CLI MODEL EFFORT, --remove NAME,
                        --replace NAME CLI MODEL EFFORT, --adjudicator CLI MODEL EFFORT
scope_reviewers.py metrics --epic E --workflow refine|audit | --all
scope_review.py status  --epic E --workflow refine|audit
scope_review.py decide  --epic E --finding ID --outcome finding_upheld|rejection_upheld --note TEXT
scope_check.py  criteria|plan|gate2 --epic E
scope_check.py  approve --epic E --source TEXT
scope_check.py  merge   --epic E --commit SHA --approver NAME
scope_check.py  waive   --epic E --missing TEXT --approver NAME --reason TEXT
scope_check.py  accept-miss --epic E --criterion AC --measured TEXT --approver NAME --reason TEXT
scope_verify.py run     --epic E --milestone M
scope_verify.py size|covers --epic E
scope_verify.py lines   FILE...
```

Fixed commit labels: `refine(E): approve acceptance criteria (Gate 1)`,
`review(E): <workflow> round <n> <mission>`, `verify(E): <milestone>
verification record`, `audit(E): record audit waiver`, `merge(E): ...` with
trailers `Scope-Approved-Commit`, `Scope-Approved-By`, `Scope-Approved-On`.

### `review.md` rules

Reviewer selection, replacement, adjudication, and completeness as amended by
U14–U25 are summarized under "Configurable reviewers" below; the bullets here
keep the original wording where it still holds.

- Round header `## <workflow> <n> · <mission> · <timestamp>`, then
  `- commit: <sha>` (the reviewed commit; refinement rounds first commit the
  epic folder, audit rounds require a clean tree), reviewer lines
  `- reviewer <provider> · <model>/<effort> · <status> · <decision>`, and for
  size checks `- size: actual=<n> planned=<n> ratio=<r>`.
- Finding `### <R|A><round>.<provider>.<n> · <severity> · <category>` with
  `evidence`, `correction`, `closure`, `disposition` bullets; outcome lines
  `- <id> · <provider|user>: <outcome> — <text>`. A fallback reviewer's
  outcome is credited to the provider it replaced, with a `[fallback x]` note.
- Dispositions: `open`, `fixed`, `rejected`, `disproportionate` (minor-guard
  rejection), `duplicate of <id>`. Authors may raise minor severity to major.
- State per finding (raisers = the raising provider plus those of its
  duplicates): user `rejection_upheld` → closed. `product_decision` without a
  user decision, or `product_scope` → needs_user. `open` → needs_disposition;
  needs_diagnosis after two `still_open`; blocked when `still_open` follows a
  diagnosis. `fixed` → closed when every raiser's latest is `verified`;
  needs_verification when blocking/major, already in a pass, or a pass runs
  anyway; else closed unverified. `rejected`/`disproportionate` → closed on
  `rejection_upheld` or every raiser `rejection_accepted`; needs_adjudication
  when any raiser `maintained`; needs_rejection_check when blocking/major,
  security/data_integrity, `disproportionate`, already in a pass, or a pass
  runs anyway; else accepted quality tradeoff. The runner reopens a finding on
  `still_open`/`finding_upheld`. Adjudicator: first of standard + fallback that
  raised nothing; none → executable check or the user.
- A round succeeds when every reviewer completed, was replaced by a completed
  fallback, or (audit) was waived. Complete: two distinct providers completed
  the last successful full round or a full round on the same content. Fresh:
  nothing but evidence changed since the last successful full/verify/adjudicate
  round (refinement: within the epic folder, criteria and approvals allowed).
  Settled: complete, fresh, every finding closed. Duplicates add their raisers,
  severity, and category; failed verification rounds (not reviewer answers)
  count toward diagnosis; checks after a reopening only count.
- Waiver: one per missing standard provider, only with at least one completed
  independent review; never a pass.

### Verification rules

- Clean tree required; commands run with `sh -c`; `{junit}` is replaced by a
  log path. Missing/unreadable JUnit, failures, errors, non-zero exits, or a
  skip without a reason fail the run. A `type: test` command without `{junit}`
  records a gap.
- A criterion passes when every reference matches at least one test case
  (boundary-aware suffix match on normalized `classname.name`) and all matches
  passed; `command:<id>` references pass by exit code and are recorded as
  `passed_by_exit_code`. Milestone runs require a criterion once every story
  listing it is `done` (others `pending`); `final` and `remediation` require
  all. Milestone runs skip `final_only` commands (the `criteria` they alone
  prove, or that reference them as `command:<id>`, wait for the final run) and
  stop at the first failing command, recording the rest as not run; final and
  remediation runs run every command.
- Coverage of a later commit: the latest run is `final`/`remediation`,
  passed, and only `verification.yaml`/`review.md` under `docs/epics/`
  changed since its tested commit.
- Size: production code lines *added* (diff `-U0` added lines that are code
  per pygments; comments, docstrings, blank lines excluded) since the merge
  base with the main checkout's HEAD, against the sum of `estimate_loc` of
  `done` stories. Over when growth since the last accepted
  `implementation_growth` check exceeds 1.5 × planned growth since then (the
  whole epic when there was none). Changes outside production, test, and docs
  paths are reported as scope warnings.

### Lifecycle flow

- `/epic_refine` (main checkout): planner drafts criteria → `scope_check.py
  criteria` → Gate 1 → `approve` (commit + `approvals.yaml`) → planner writes
  `plan.md` → `scope_check.py plan` → full review (Claude + Codex, high) →
  resolve loop driven by `scope_review.py status` → commit plan.
- `/implement` (worktree `wip/<epic>`, branch `epic/<epic>`): one implementer
  job by default; it commits per story, runs `scope_verify.py size` after each
  story and `scope_verify.py run` at each milestone, stops with `needs_check`
  on size growth over threshold or a high-impact plan change; the orchestrator
  runs the independent check and restarts a fresh implementer; implementer
  finalizes docs and archives the epic folder; the orchestrator runs final
  verification, then executes `audit_epic.md`.
- `/audit_epic`: full audit (Claude + Codex; fallback Muse Spark), fix/verify/
  adjudicate loop, runner verification after remediation; incomplete audit
  never passes.
- `/wrap_epic`: `scope_check.py gate2` → Gate 2 on the exact SHA → `scope_check.py
  merge` (pinned, `--no-ff`, approval trailers) → worktree removed.

## Milestones

1. **M1 Design draft**: ExecPlan, templates, governance, worker/reviewer
   prompts, four command prompts, policy file. Codex read-only review #1.
2. **M2 Scripts and tests**: black-box workflow test with fake provider CLIs
   first, then the five modules, then unit tests (≥ 90% coverage).
3. **M3 Removal and updates**: delete the old lifecycle, web-epic tools,
   `/content_refine`, website-strategy skill; rewrite architect/product-owner/
   developer agents; update `/sync_product`, `/lesson`, `/decision`,
   `/session-handoff`, `/audit_decisions`, project-documentation skill;
   installers remove retired files; PR checks and CI updated with budget report.
4. **M4 Scope docs**: rewrite `README.md` and `docs/scope-architecture.md`
   (and Codex copies); delete superseded plans (D12).
5. **M5 Validation**: `git diff --check`, `scripts/validate-pr-checks.sh`,
   install smoke, dry run on a throwaway sample repo (user answers both gates),
   Codex review #2, final report.

## Progress

- [x] 2026-09-23 Read plan rev 7, repository rules, the old lifecycle.
- [x] 2026-09-23 Branch `lean-lifecycle` created from `cc99098`.
- [x] 2026-09-23 User decisions U1–U4 recorded (below).
- [x] 2026-09-23 Verified: Codex `workspace-write` + `--add-dir <git common dir>` can commit in a linked worktree.
- [x] 2026-09-23 M1 draft written; Codex review #1 (gpt-6-astra, high, read-only): 17 findings, all accepted and fixed (see below)
- [x] 2026-09-23 M1 committed (design draft after review #1)
- [x] 2026-09-23 M2: six modules (1,477 lines; largest 280 code lines) and 111 tests
  (black-box lifecycle with fake provider CLIs plus unit tests): 111 passed, 0
  failed, 0 errors, 0 skipped; 100% statement coverage of the new modules
  (subprocesses measured via `patch = subprocess`)
- [x] 2026-09-23 M3: 60 files deleted (old scripts, 10 policy/schema files, old
  workers, web-epic commands, `/content_refine`, website-strategy skill, old epic
  templates, folded governance, 20 old test modules); agents rewritten lean;
  `/sync_product`, `/lesson`, `/decision`, `/session-handoff`, `/audit_decisions`,
  the documentation skill, `details.md` template, Codex skill and README updated;
  installers (v2.0.0) remove retired files; PR checks rewritten (install smoke
  with retired files seeded, budgets, provider-flag contract, tests);
  `scripts/validate-pr-checks.sh` passes
- [x] 2026-09-23 M4: `README.md` and `docs/scope-architecture.md` rewritten (with
  the §6 regrowth guardrails), Codex copies synced, CONTRIBUTING updated,
  superseded plans deleted (D12); PR checks pass
- [x] 2026-09-23 M5 dry run (throwaway repo `texttools`, epic DRY-001 word count,
  host Claude, real Claude/Codex): Gate 1 approved by the user (4 criteria, 25
  LoC / 1 file); planner 318 s + 527 s + 241 s ($4.65); refine review: Claude
  approve, Codex 1 major (BOM handling vs AC-002), fixed and verified by Codex;
  implementer 502 s ($2.12), 2 story commits, M1/M2 runner records, docs and
  archive; final verification 6/6 tests, 4/4 criteria, lint/types/diff-cover
  passing; audit Claude (xhigh) and Codex (max) approve; Gate 2 approved by the
  user; merge `85b840c` of `b7ca5cb` with trailers, worktree removed. Size 21
  LoC vs 22 planned. Not exercised with real providers (covered by fake-provider
  tests): audit remediation, adjudication, fallback, size overrun, needs_check.
  Reviewer costs are not reported by the CLIs' text output.
- [x] 2026-09-23 Codex review #2 (gpt-6-astra, high, read-only, whole branch):
  13 findings; 12 accepted and fixed, F12 fixed in part (see below); 126 tests
  pass; PR gate passes
- [x] 2026-09-23 M5 final report delivered in the session. Final gate: `git diff
  --check` clean, 126 passed / 0 failed / 0 errors / 0 skipped, 100% statement
  coverage, install smoke passes, budgets: Python 1,529 lines, largest module
  288 code lines, prompts 139/119/110/99 lines, one policy file
- [x] 2026-09-24 Pilot SAG-113 (sagara) implemented, audited, and merged on
  sagara `main` (`6ee973ae`, approved commit `30210a91`); see Surprises
- [x] 2026-09-24 Pilot follow-ups (U12, U13) on branch `feat/pilot-followups`:
  items 1, 2, 3, 5, 7, 8 implemented with tests; merged local branches deleted
- [x] 2026-10-02 Configurable reviewers (U14–U25, L23–L36) on branch
  `feat/reviewer-selection`: `scope_reviewers.py`, `/scope_reviewers`
  (Codex `scope:reviewers`), per-epic requests, adjudicator, OpenCode
  isolation, metrics, Gate 2 reviewer lines; tests and docs updated
- [x] 2026-10-02 Codex models switched to `gpt-6.1-sol` (U26); not yet run
  with the real Codex CLI
- [x] 2026-10-02 Claude models switched to the `opus` alias (U27); not yet run
  with the real Claude CLI
- [x] 2026-10-02 Director cohabitation (U29, U30) on branch
  `feat/director-cohabitation`: open questions verified (V1–V10, below);
  design L38–L43 proposed; O4–O7 decided (U31), O8 decided (U32), O9 open
- [x] 2026-10-13 Lint and type checks (U33) on branch `chore/lint-type-gate`:
  ruff and mypy in Scope's own PR gate (four mypy errors fixed), and
  `scope_check.py plan` requires `lint` and `types` checks in every plan
- [x] 2026-10-16 Milestone criteria (U34) on branch
  `fix/criterion-due-when-all-stories-done`: a criterion is required at a
  milestone run only once every story listing it is done
- [x] 2026-10-16 Fewer implementer stops (U35) on branch
  `feat/fewer-implementer-stops`: final-only commands, fail-fast milestone
  runs, foreground test runs for Claude workers, size estimates and checks,
  base-branch merges before each implementer job, If-missed contingencies,
  repository paths in criteria
- [x] 2026-10-16 Parallel-friendly epics (U36) on the same branch:
  `/prd_breakdown` decouples epic boundaries when cheap and judges parallel
  tracks by what epics touch; `details.md` records Depends on, Can run
  alongside, and Touches; the planner proposes parallel-friendly splits
- [x] 2026-10-17 Current-model guidance (U37) on branch
  `feat/current-model-guidance`: Claude workers at `high`, targeted test runs
  within a story, the job's time limit as guidance, no "reasoning" requested
  from reviewers, lean project instructions in the README
- [x] 2026-10-28 Director cohabitation implemented (U29–U32, user: "implement
  Director cohabitation as planned") on `feat/director-cohabitation`, after
  merging `main` into it: L38 `DIRECTOR_BIN` disabled for every launched
  process, L39 `.director/` in the common exclude, L40 `/session-handoff`
  Step 0 and its exclude moved to `--git-common-dir`, L41 docs and the
  simplification plan's revision 8; O9 settled with the installed Director

## Configurable reviewers (U14–U25, implemented 2026-10-02)

Goal: the user chooses the reviewers (a user may have only Claude, only Codex,
or want extra OpenCode models), and learns from metrics which reviewers add
value. Decisions U14–U25; implementer decisions L23–L36 (L29–L32 confirmed by
the user's "implement").

**Today.** A reviewer is identified by its CLI (`claude`, `codex`,
`opencode`): policy keys, finding IDs (`R1.codex.2`), credit, and waivers use
that name, so two OpenCode models would collide. Completeness is hard-coded to
two providers; `standard_reviewers` and the Muse Spark fallback are fixed in the
installed policy, which a reinstall overwrites. There are two reviewer sets,
`refine` and `audit`; `/implement`'s checks use the audit set's models.
Durations are measured but not written to `review.md`.

**Configuration.** A reviewer is `{cli: claude|codex|opencode, model: <exact
string passed to the CLI>, effort: <exact string>}`, plus `optional: true`
when it is optional; every other reviewer is mandatory. Each workflow also has
one adjudicator, defined the same way (U25). The project's settings live in
`.scope/config.yaml` under `reviewers: {refine: [...], audit: [...]}` and
`adjudicator: {refine: {...}, audit: {...}}`, written only by
`/scope_reviewers` (Codex `scope:reviewers`); the installers already create
that file once and never overwrite it. Without it, the defaults in
`scope-policy.yaml` apply: today's Claude + Codex reviewers and no adjudicator
(L30), since Scope cannot assume credits for any model. Scope never guesses a
model: OpenCode models are given exactly as `opencode run --model` takes them
(`zai/glm-5.3`, `meta/muse-spark-1.3-contributor`).

**`/scope_reviewers`.** Shows the effective lists with a preflight status per
reviewer; sets them for both workflows by default, only `refine` when the user
says architecture, epic_refine, or refine, only `audit` for implementation,
qa, audit, or audit_epic. Saving preflights every reviewer and reports
unavailable ones. It requires an adjudicator per workflow and warns, without
blocking, when the adjudicator has the same model and effort as a reviewer
(it would judge findings its own model raised). `max` effort is accepted only when the user
asks for it explicitly. Installed as `.claude/commands/scope_reviewers.md` and
`plugins/scope/commands/reviewers.md` (one rename line per installer).

**Per-epic requests.** "add …", "replace … with …", or "remove …" in the
arguments of `/epic_refine` (refine), `/implement` or `/audit_epic` (audit)
apply to that epic's workflow only. The launcher records them in `review.md`
as a `## <workflow> reviewers · <timestamp>` entry with the user's words and
the resulting list; later rounds, status, and Gate 2 use the latest entry.
Added reviewers are mandatory. The project lists are not changed.

**Review rules.**
- Complete: every mandatory reviewer of the effective list completed the
  latest full content (replaces "two providers"). Mandatory reviewers are
  retried once and are never replaced without the user's words (U9, U10
  generalized); optional reviewers are not retried, and their failure does
  not block.
- Blocking and major findings from optional reviewers must be resolved like
  any other; their minor findings never block settlement, and the author may
  fix them (U24).
- A finding is resolved whoever raised it. A replaced or removed reviewer's
  open findings are verified by its replacement (credited as the fallback is
  today), or, after a removal, by another reviewer of the list (L27).
- Adjudication: always the workflow's adjudicator (U25, L29), recorded in
  the round as `· adjudicator`, so its queries are counted apart even when
  the same model also reviews. Product-scope disputes still go to the user.
  The Muse Spark fallback is removed.
- `/implement` checks and diagnoses: the first mandatory audit reviewer on a
  CLI other than the host, else the first mandatory audit reviewer (L24).
- Authors must mark cross-reviewer repeats as `duplicate of <id>` (planner and
  implementer prompts), so unique counts are trustworthy.

**OpenCode concurrency.** Parallel `opencode run` processes share one SQLite
database and fail with lock errors (opencode issues #47566, #21215, open for
1.18.x). Each OpenCode run gets a private temporary directory as
`XDG_DATA_HOME` and `XDG_STATE_HOME`, with `auth.json` copied in (mode 0700,
outside the repository), removed after the run. These runs do not appear in
`opencode stats`.

**Metrics.** Reviewer lines in `review.md` gain the duration
(`· 412s`; old lines still parse). `scope_reviewers.py metrics --epic E
--workflow refine|audit` prints, per reviewer: model/effort, runs, total time
(full, verify, adjudicate, diagnose, retries), `blocking`, `major`, `minor` as
`n (unique)`, fixed, and rejected (rejection accepted or upheld). Unique: no
other reviewer's finding is a duplicate of it or it of theirs. `--all` adds up
every archived epic. `/epic_refine` and `/audit_epic` (and so `/implement`)
end with the table, followed by the adjudicator: model/effort, the number of
times it was queried, and its time. Gate 2 lists the reviewers and the
adjudicator who ran and flags a single-reviewer audit.

**Proposals (implementer).**
- L23 (confirmed by U23): reviewer names (used in finding IDs) are derived
  from the model: last path segment, lowercase, `.` → `-` (`gpt-6-astra`,
  `glm-5-3`); finding IDs become `R1.glm-5-3.2` and the ID patterns accept
  digits and hyphens.
- L24: check and diagnosis selection as above.
- L25: `.scope/config.yaml` is the project's configuration, not a second Scope
  policy file; the one-policy-file budget is unchanged.
- L26: the request and metrics procedure is written once in the reviewers
  command file; the lifecycle commands reference it (`/epic_refine` is at
  145/150 lines and gets trimmed).
- L27: after a removal, a removed reviewer's open findings are verified by the
  first remaining reviewer that did not raise them.
- L28: a new module `scope_reviewers.py` (effective lists, `show`, `set`,
  per-epic requests, `metrics`) keeps `scope_launch.py` (327 code lines) under
  its target.
- L29: every adjudication goes to the adjudicator, also when a reviewer that
  did not raise the finding exists (one rule; the plan's "other provider
  re-examines" becomes "the adjudicator re-examines").
- L30: no default adjudicator. Without one, `/epic_refine` and `/audit_epic`
  stop at setup and ask the user to run `/scope_reviewers`; existing projects
  run it once.
- L31: a failed adjudicator is retried once; then the user decides
  (`scope_review.py decide`) or names a replacement for that epic.
- L32: diagnoses after two failed fixes stay with a reviewer (L24), not the
  adjudicator. Per-epic requests may also replace the adjudicator.
- L33: the project's reviewers live in their own file, `.scope/reviewers.yaml`,
  not in `.scope/config.yaml`: rewriting the user's commented config file with
  a YAML dump would destroy its comments. Neither installer touches it; the PR
  check seeds one and verifies a reinstall leaves it unchanged.
- L34: Antigravity (`agy`) support is removed: U14 limits reviewers to
  claude, codex, and opencode, so its command line became dead code.
- L35: `scope_launch.py preflight` is replaced by `scope_reviewers.py show
  --preflight`, which checks the configured reviewers and adjudicator; no
  prompt used the old subcommand.
- L36: the per-epic request procedure is written inline in `/epic_refine`,
  `/implement`, and `/audit_epic` (about six lines each) instead of a
  reference into the reviewers command, whose installed file name differs per
  host (revises L26). `/epic_refine` stays at 150 lines by rewrapping and by
  listing the Scope 1.x artifacts with globs. Metrics count runs including
  failed attempts (shown as `n (k failed)`); Gate 2 lists only reviewers that
  completed at least once.
- L37: `--remove` and `--replace` accept a reviewer's name, its exact model,
  or its CLI when exactly one reviewer uses that CLI, so "replace codex with
  …" works with model-derived names; an ambiguous CLI name is refused.

Resolved 2026-10-02: O1 → U23, O2 → U24, O3 → U25.

**Validation.** Unit and workflow tests with fake providers (two OpenCode
reviewers in parallel, a single reviewer, an optional failure, a per-epic
replacement, metrics with duplicates, a missing adjudicator, an adjudicator
duplicating a reviewer); `git diff --check`;
`./scripts/validate-pr-checks.sh` (budgets, install smoke with an existing
`.scope/config.yaml` preserved); mirrored docs.

## Director cohabitation (U29–U30; design proposed 2026-10-02)

Goal: Scope cohabits with Director (D16 as amended by U29) and stays fully
usable without it. Every change is a no-op or harmless without Director, and
the PR gate and CI keep passing on machines without it.

**Verified 2026-10-02.** Sources: Director at `c939958` (read-only), Codex
0.160.0 source (`rust-v0.160.0`), OpenCode 1.18.34 source (`v1.18.34`).
Runtime tests used a logging hook, Director's real shims in front of a fake
`director` binary, a throwaway `CODEX_HOME`, and `claude --settings`; no global
setting was changed. Evidence: `tmp_debug/director-hooks-test/`.

| # | Question | Answer | How |
|---|---|---|---|
| V1 | Do Scope's Codex processes get Director today? | No. Codex stores hook trust in `config.toml` (`hooks.state.<key>.trusted_hash`), and `--ignore-user-config` empties that layer: `hooks.json` hooks are found but silently skipped, even after the user trusted them. Plan §8 ("would receive the injection") is wrong for 0.160.0. `--dangerously-bypass-hook-trust` would run them; Scope does not pass it | Runtime: trusted hooks under plain `exec` called Director twice; under `exec --ignore-user-config`, zero calls and no warning; with the bypass flag they ran |
| V2 | Codex subagents | `spawn_agent` children fire `SubagentStart`/`SubagentStop`, not `SessionStart`/`Stop`, so Director does not inject into them; Pre/PostToolUse fire for them; they share the parent's configuration, trust, and environment. openai/codex#16226 is outdated | Source |
| V3 | Do hooks inherit the launcher's environment? | Yes. Codex passes its whole environment minus five auth variables (not filtered by `shell_environment_policy`) and runs hooks outside the sandbox; Claude Code passes its environment too | Runtime (marker variable); source |
| V4 | Does `DIRECTOR_BIN=<missing path>` disable Director? | Yes. Trusted Codex hooks ran, Director's shims exited 0, `director` was never called. Director's OpenCode plugin tries only `DIRECTOR_BIN` when it is set | Runtime (Codex); source (`director.js`) |
| V5 | OpenCode `run --pure` | Skips every external plugin of the main loader, including files in `~/.config/opencode/plugin/`. A second loader is not gated, but it only registers plugins of a newer shape, which `director.js` is not. A top-level `opencode run` has no `parentID`, so `director.js` would treat it as a top-level session | Source |
| V6 | Claude `--safe-mode` | Hooks do not load (zero calls from a logging hook passed with `--settings`); the global `CLAUDE.md` does not load either | Runtime; CLI reference |
| V7 | Native subagents of the orchestrating Claude session | No `SessionStart` (`SubagentStart` instead), so no injection. PostToolUse fires with the parent's `session_id` and `transcript_path` plus `agent_id`, and its `additionalContext` reaches the subagent only. Director treats these calls as the parent's: it heartbeats, and its opt-in handoff nudge (off by default, Claude Code only) can be delivered to a subagent and used up there (one marker per session). A Director issue; Scope's commands use no native subagents | Runtime; Director source |
| V8 | Global instruction files | Codex loads `$CODEX_HOME/AGENTS.md` under `--ignore-user-config` (no flag skips it); OpenCode loads `~/.claude/CLAUDE.md` even with `--pure` when `~/.config/opencode/AGENTS.md` is absent (`OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1` skips it); Claude safe mode loads neither. Not Director-related | Source; runtime for Claude |
| V9 | `.director/` | Director writes `<worktree>/.director/workstream-id` and `repo-key` on every SessionStart and PostToolUse in any git repository, adopted or not. Claude Code hooks follow the Bash tool's `cd`, so the orchestrator writes it in `wip/<epic>` as well. Director's design spec leaves commit or ignore to the repository owner | Director source; runtime (hook `cwd` after `cd`) |
| V10 | Exclude location | Git does not read `info/exclude` under a linked worktree's `--git-dir`; only `<--git-common-dir>/info/exclude` applies to every worktree. `/session-handoff` Step 1 uses `--git-dir`, so its exclude has no effect in `wip/<epic>` | Runtime (temporary repository) |

**Proposed design** (implementer proposals; confirmed only by the user's
decisions on O4–O9):

- L38 Director's context and writes reach only the orchestrating session.
  Every process Scope launches (planner, implementer, reviewers, adjudicator,
  checks, diagnoses) runs with `DIRECTOR_BIN` set to a path that cannot exist
  (`<os.devnull>/scope-disables-director`), in `scope_providers.run()`. One
  fixed rule, no configuration; the value is a module constant like the CLI
  flags. Claude (safe mode) and Codex (trust in `config.toml`) are exempt today
  only through CLI details that can change (V1, V6); this makes the rule
  explicit and covers OpenCode as well. One line plus a test.
- L39 Scope adds `.director/` to `<git common dir>/info/exclude`
  idempotently in `scope_common.repo_root()`, which every script command
  calls. Unconditional: an unused line without Director. Not a tracked
  `.gitignore` line (Scope edits no project file outside its artifacts, and
  `/session-handoff` already uses the exclude), and not a filter in Scope's
  checks alone: an implementer's `git add -A` would commit the epic's
  workstream id, and the merge into a main checkout holding its own untracked
  `.director/` would then fail.
- L40 `/session-handoff` gets a Step 0 (U30). The file is shared, so Claude
  and Codex stay mirrored; each host names its own Director command.
- L41 Docs: a short, optional "Running Scope with Director" section in
  `README.md` and the Codex copy (who sees Director, the exclude, where each
  fact lives); one paragraph in `docs/scope-architecture.md` §6 and the Codex
  copy; plan §8 and D16 updated in revision 8 (U29, U30, V1).
- L42 `/wrap_epic` stays as it is (Gate 2, the pinned merge, worktree
  removal, CodeGraph sync, the `/sync_product` recommendation); Director
  replaces none of it. Proposed: no Director line in it or in any lifecycle
  prompt, because Director's injected protocol already tells the orchestrating
  session to suggest `/director:complete` after a merge. Caveat, from Director's code (not run):
  the orchestrator starts in the main checkout and only heartbeats the
  `epic/<id>` workstream from `wip/<epic>`. That leaves a fleet row without a
  branch or directory, which never reads `gone`, so `/director:complete`'s
  sibling form stops and asks. This is a Director gap for sessions that move
  between worktrees; it is documented, not worked around.
- L43 One home per fact. The epic's scope and approvals live in
  `acceptance-criteria.md` and `approvals.yaml`. How the epic is built,
  including the user's rulings and limits that workers must respect, lives in
  `plan.md` (one line each). Rules for every agent in the project go in the
  project's `CLAUDE.md`/`AGENTS.md`: Claude workers are told to read it, and
  Codex loads it. Durable decisions go in ADRs. Orchestration-only state
  goes in Director's handoff when installed, else `session-handoff.md`: where
  the session stopped, what is paused, in-flight jobs, permissions such as
  pushing, and spend against caps. The handoff points to the files above
  instead of restating them. Scope never runs `director promote`; grooming
  stays with the user.

**Open questions for the user.**

- O4 Confirm L38: no Director context or writes in any Scope-launched process,
  one fixed rule.
- O5 Confirm L39 (the exclude, written by `repo_root()`), or choose another
  writer (installer, or a prompt step).
- O6 Fix `/session-handoff`'s exclude in worktrees (V10, one word,
  `--git-common-dir`) in this change?
- O7 Global instruction files (V8): leave as is, disable `~/.claude/CLAUDE.md`
  for OpenCode reviewers only, or something else? Isolating `CODEX_HOME` would
  need a copy of the Codex login and is not recommended.

Resolved 2026-10-02: O4–O7 → U31. Resolved 2026-10-03: O8 → U32. Resolved
2026-10-28: O9, with the installed Director (below).
- O8 Confirm L42 (no `/wrap_epic` line) and L43 (no `director promote` in
  Scope).
- O9 A run with a real Director needs a download (Go through Homebrew to build
  it, or a Director release binary): sandboxed run, real install, or none?

**O9, settled 2026-10-28** with Director v1.19.0, installed by the user (Claude
hooks only; no `~/.codex/hooks.json`), its hub isolated with `DIRECTOR_HUB` in
a scratch folder. Each case ran a one-word Claude Haiku job in a fresh git
repository (`tmp_debug/director-o9/o9.py`, output `o9.out`):

| Case | `.director/` written | Hub records added |
|---|---|---|
| A: Scope's launcher (`providers.command` and `run`: safe mode, `DIRECTOR_BIN` disabled) | no | 0 |
| B: plain `claude -p`, hooks on (control) | yes | 2 |
| C: no safe mode, `DIRECTOR_BIN` disabled (L38 alone) | no | 0 |
| D: safe mode alone, `DIRECTOR_BIN` unset (V6) | no | 0 |

Director's hook shims in v1.19.0 still exit 0 when `DIRECTOR_BIN` names a
missing program (V4). Codex was not run: Director's Codex hooks are not
installed here, and V1 still describes Codex 0.160.0.

## Decision log

| ID | Decision | Why |
|---|---|---|
| U1 | Rewrite `architect.md` and `product-owner.md` lean around `acceptance-criteria.md`/`plan.md` (user, 2026-09-23) | User choice; hostile cases limited per §5 |
| U2 | Audit reviewer effort unchanged: Codex `gpt-6-astra` max, Claude `claude-opus-5-5` xhigh (user) | Plan sets `high` only for refinement |
| U3 | Retire `/content_refine` and the website-strategy skill with D11 (user) | They only served the web-epic workflow |
| U4 | Keep CodeGraph use, drop `scope_codegraph.py` and its policy (user) | Value is in read-only queries; the 548-line manager is not core. Commands run one `codegraph sync` (or `init` when `.codegraph/` is missing and git-ignored) |
| U5 | Planner effort `xhigh` for Claude and Codex (user, after the dry run) | Planner jobs at max took 4–9 min for a 21-line epic |
| U6 | Planners may prototype in a temporary directory outside the repository (user) | The dry-run planner measured its design that way; the repository stays untouched |
| U7 | No detailed cost measurement in Scope; use `ccusage claude` and `ccusage codex` for testing and the pilot (user) | Reviewer CLIs do not report usage in the formats Scope reads |
| U8 | No `max` effort anywhere: implementers (Claude, Codex), the Codex audit reviewer, and the Codex developer agent lowered to `xhigh` (user, 2026-09-23; supersedes U2 for Codex) | User decision |
| U9 | In refinement and audit, a failed Claude or Codex review is retried once before the fallback (`standard_reviewer_retries: 1`); the fallback and `/implement` checks are not retried (user, 2026-09-24) | Claude and Codex are the reviewers that matter most |
| L17 | Reviewer output parsing is lenient about Markdown decoration and separators, strict about IDs and outcome words | A pilot verification that confirmed all findings was rejected because it wrote `verified.` instead of `verified —` (user report, 2026-09-24) |
| U10 | The fallback never replaces Claude or Codex automatically, in any mission; `--replace <provider> --approved-by` runs it in their place only with the user's explicit, recorded approval (user, 2026-09-24; amends D10 and supersedes L9) | A pilot showed OpenCode's automatic "verified" closing Claude's findings; the plan has the raiser verify |
| U11 | A round the user asks for always runs, even when settled: a new full round, or `verify --recheck [--finding]`, which re-sends closed findings to their raiser; the restate-your-outcomes follow-up is not added (user, 2026-09-24) | User authority over review rounds; lenient parsing and one retry already cover formatting slips |
| U12 | Pilot follow-ups (user, 2026-09-24): (1) plan.md logs one line per entry, command output and operational steps in working papers in the epic folder, plan length at Gate 2; (2) the planner records a baseline of the existing test, lint, and type commands before Gate 1, and pre-existing failures become one product question (fix in the epic, or leave out of validation with a reason); (3) `min_cli_versions` in the policy, checked by preflight (Claude Code ≥ 2.1.280); (5) optional `expected_paths` in plan.md; (7) stale `/prd_breakdown` lifecycle text fixed and the unused `orchestration` section dropped from `config_example.yaml` (supersedes L12 for `/prd_breakdown`); (8) `scope_check.py criteria` writes nothing | SAG-113: plan.md reached 2,148 lines; 76 unit failures already on main surfaced only at M1 and forced a Gate 1 renewal and an extra story; the dry run failed on Claude Code 2.1.278; config, requirements, and AGENTS.md changes showed as scope warnings |
| U13 | Not taken now (user, 2026-09-24): (6) the `scope_check.py report` command, deferred under the regrowth guardrail (code only when a lesson recurs); (9) Windows `sh` for the runner stays the limitation stated in F12/L16; (4) `verify --recheck` for SAG-113 dropped because the epic is merged; reinstalling Scope in sagara follows once this work is on `main` | User choice; the recommendations were given with the options |
| U14 | Reviewers are configured per workflow (`refine`, `audit`) as CLI (claude, codex, opencode), exact model string, and effort; every reviewer is mandatory unless listed as optional; one reviewer is allowed (user, 2026-10-02; Claude + Codex become the default only, superseding D2 as a fixed rule) | Users differ in subscriptions; extra reviewers show which models add value |
| U15 | Only `/scope_reviewers` (Codex `scope:reviewers`) changes the project's reviewers; a reinstall never overwrites them; it preflights each reviewer on saving and tells a single-reviewer user that they adjudicate (user, 2026-10-02) | User choice |
| U16 | Reviewer requests in `/epic_refine`, `/implement`, or `/audit_epic` arguments apply to that epic's workflow only, and added reviewers are mandatory (user, 2026-10-02) | A user adds a reviewer for an important reason |
| U17 | Blocking and major findings from optional reviewers must be resolved (user, 2026-10-02) | The goal is to learn who adds real value |
| U18 | A finding is resolved regardless of who raised it; a replaced reviewer's open findings are verified by its replacement (user, 2026-10-02) | User choice |
| U19 | With a single reviewer, the user adjudicates disputed rejections (user, 2026-10-02; superseded the same day by U25) | No uninvolved reviewer exists |
| U20 | Each OpenCode run gets a private data directory (user, 2026-10-02) | Concurrent runs on one SQLite database fail (opencode #47566, #21215) |
| U21 | Reviewer metrics at the end of `/epic_refine` and `/audit_epic`: model/effort, time, `blocking`/`major`/`minor` as `n (unique)`, fixed and rejected; across epics; Gate 2 lists the reviewers who ran; Scope's severity names (user, 2026-10-02) | Identify which reviewers add value |
| U22 | `max` effort only when the user asks for it explicitly (user, 2026-10-02; amends U8) | User choice |
| U23 | Reviewer names, used in finding IDs, are derived from the model string (user, 2026-10-02) | Exact, and gives per-model metrics with no extra input |
| U24 | An optional reviewer's minor findings never block settlement; the author may fix them (user, 2026-10-02) | Only blocking and major findings from optional reviewers must be resolved (U17) |
| U25 | Each workflow has one user-defined adjudicator (CLI, exact model, effort); no model is assumed (the Muse Spark fallback is removed); a warning, not a block, when it has the same model and effort as a reviewer; the metrics list the adjudicator and how often it was queried (user, 2026-10-02; supersedes U19 and D10) | Adjudication is important, and Scope cannot assume the user has credits for any model |
| U26 | Codex models: `gpt-6-astra` (planner, default reviewers) and `gpt-6-sol` (implementer, Codex developer agent) become `gpt-6.1-sol`, efforts unchanged (user, 2026-10-02) | User choice; GPT-6.1 Sol was released 2026-09-29 and supports `xhigh`; the local Codex CLI is 0.160.0, and no minimum CLI version for it is documented |
| U27 | Claude models use Claude Code aliases that follow the latest model of the family: `opus` for the planner, implementer, default reviewers, and developer agent (architect and product-owner already did); per-version reviewer comparison is not needed (user, 2026-10-02) | Always the latest Opus without editing Scope; Codex has no such alias, so `gpt-6.1-sol` stays pinned. A new Opus arrives with a Claude Code update, and `min_cli_versions` keeps an outdated CLI from resolving `opus` to an older model |
| U28 | The Claude implementer stays on `opus`; Sonnet 5.5 as implementer is not trialed for now (user, 2026-10-02) | Sonnet 5.5 leads Opus 5.5 on Terminal-Bench but trails on SWE-Bench Pro (81.3% vs 89.9%), the benchmark closest to the implementer's job; a later trial would compare audit findings, fix rounds, size, and `ccusage` tokens against SAG-113 |
| U29 | Scope cohabits with Director and keeps working for users who never install it: Director support is optional, and every change is a no-op or harmless without it. `/session-handoff` is not retired: with Director installed it sends the user to Director's handoff (Claude `/director:handoff`, Codex `$director-handoff`); without it, it writes today's handoff (user, 2026-10-02; amends D16) | Director is optional; Scope must stay complete on its own |
| U30 | `/session-handoff` counts Director as installed when `${DIRECTOR_HUB:-$HOME/.director}/projects` is a directory and the `director` binary exists (`command -v director`, or `<hooks dir>/../bin/director` with the hooks dir `${DIRECTOR_HOOKS_DIR:-$HOME/.claude/director/hooks}`, shared by Claude Code, Codex, OpenCode, and Copilot installs). It then tells the user to run Director's handoff and stops; it never invokes Director itself. No per-repository adoption check: Director adopted for another repository also sends the user to Director's handoff, an accepted limitation (user, 2026-10-02) | The hub survives `director uninstall`, so the folder alone could point at a missing command; a per-repository check would copy Director's repo-key derivation, which a fresh worktree has not persisted yet |
| U31 | Director cohabitation as recommended (user, 2026-10-02): O4, Director's context and writes reach only the orchestrating session, one fixed rule (L38); O5, `scope_common.repo_root()` writes `.director/` to the common-dir exclude (L39); O6, `/session-handoff`'s exclude moves to `--git-common-dir` in this change; O7, the global instruction files that Codex and OpenCode load stay as they are | The user's global rules are written for every agent; isolating Codex would need a copy of its login |
| U32 | O8 as recommended (user, 2026-10-03): `/wrap_epic` and the other lifecycle prompts get no Director line (L42; `/wrap_epic` itself is unchanged), and Scope never runs `director promote`: grooming Director's log stays with the user (L43) | Director's injected protocol already suggests `/director:complete` after a merge; matching log entries to ADRs is a judgment call, and only the orchestrating session writes to Director |
| L18 | Completeness is judged on the content of the latest full round (all full rounds on that content count); freshness still needs a successful round | A partly failed round no longer lists the provider that completed as missing |
| L1 | The implementer invokes the runner (`size` after each story, `run` at milestones); the orchestrator runs final verification | Only way to check per story inside one implementer job; numbers still come from the runner |
| L2 | `/implement` executes `audit_epic.md` in-session, as today | Keeps user stops at the two gates |
| L3 | Refinement commits (Gate 1, review rounds, final plan) land on the main checkout's current branch | Plan requires the Gate 1 commit; mirrors today's handoff commit |
| L4 | One shared policy file keyed by host provider; worker/reviewer "budget" profiles dropped | One-policy budget; profiles were extra configuration |
| L5 | Planner uses the old `design_handoff` models (effort later set to `xhigh`, U5), implementer the old `story` routing (also for audit fixes) | Nearest existing user routing; plan is silent |
| L6 | Any maintained rejection (any severity) goes to adjudication; findings reset to `open` by the runner after `still_open`/`finding_upheld` | One rule; lets the parser know an author must act again |
| L7 | After an accepted `implementation_growth` check, the 1.5× test applies to growth since that check (actual and planned increments) | Keeps D3 for all new work without re-triggering on already classified growth (review #1 F11) |
| L8 | Code lines counted with `pygments` tokens (comments and docstrings excluded); `pygments` added to requirements, `filelock`/`jsonschema` dropped | Multi-language, one small maintained dependency (already pulled in by pytest) |
| L9 | Any unavailable or invalid reviewer is replaced by the fallback; verification by an unavailable raising reviewer also falls back | Plan D10; no all-provider barrier |
| L10 | Antigravity's in-provider flash-model fallback is not carried over | Recovery machinery; Gemini is on-request only |
| L11 | `DIRECTOR_BIN` is not set by the runner yet (superseded by U31: L38 sets it for every launched process) | D16: Director is integrated only after this rebuild |
| L13 | `production-code-rules.md` and `test-strategy-guide.md` folded into `simplicity-and-size.md` and deleted; `developer-checklist.md` kept and rewritten | Plan §6 Step 1.2 ("fold or delete the rest"; the developer agent "and its checklist" reference the new file) |
| L14 | `/sync_product` also resolves archived epics under `docs/epics/_implemented/` | `/wrap_epic` recommends it after the merge, when the epic is already archived |
| L15 | Installer version 2.0.0 (both installers) | Breaking replacement of the lifecycle |
| L16 | Windows CI runs the platform-independent unit tests instead of the retired worker-recovery test | The fake-provider lifecycle tests use POSIX shell wrappers |
| L19 | The baseline lives in `acceptance-criteria.md` (section "Baseline"), not `plan.md`, and `scope_check.py` does not enforce it | The user must see it at Gate 1, before the plan exists; U12 item 2 is prompt and template only |
| L20 | `preflight` takes an optional `minimum`; the version is the first dotted number in `--version` output, compared numerically; an unreadable version counts as older; only Claude has a minimum | Only Claude has evidence of a minimum (the dry run); no speculative minimums for the other CLIs |
| L21 | The changed-criteria diff is a `difflib` unified diff of the approved blob against the current text (labels `approved`, `current`) | Without `hash-object -w` the current blob is not in the object store, so `git diff <blob> <blob>` cannot run |
| L22 | Working papers are suggested as `notes/<story>.md` in the epic folder; nothing enforces the name | A concrete example helps agents; the destination rule (§4.7) already allows it |
| L12 | Stale references to removed artifacts are fixed where they occur (`/audit_decisions`, `details.md` template, Codex docs); `/prd_breakdown` is left unchanged per plan | Removal consequence, not new design |
| U33 | Scope's PR gate runs ruff (scripts and tests) and mypy (scripts); `scope_check.py plan` refuses a plan whose validation lacks a `lint` or a `types` check, unless the plan lists the missing one in `unavailable_evidence` with a reason; the required ids are `required_checks` in the policy (user, 2026-10-12; numbered after U29–U32 on `feat/director-cohabitation`) | Scope's own code had no lint or type gate; the planner was told to declare lint and type checks, but nothing enforced it, and SAG-113 already used the ids `lint` and `types` |
| U34 | A milestone run requires a criterion only once every story listing it is `done`, no longer as soon as one of them is; `final` and `remediation` runs still require every criterion (user, 2026-10-16, who left the choice of fix to the implementer) | Planners list a criterion on every story that contributes to it, so the first finished story made the criterion due while its last tests were still to be written, and implementation stalled on "mapped tests missing" (seen in a Sagara epic; SAG-131's plan has 10 such criteria). Flagging this in `scope_check.py plan` instead was rejected: the plan does not record which story writes which test. Nothing is lost: a failing or erroring test still fails every run |
| U35 | Reduce implementer stops and test time (user, 2026-10-16, approving the analysis of SAG-122 to SAG-125): (1) a validation command may be `final_only: true` with the `criteria` only it proves; milestone runs skip it and those criteria (and any `command:<id>` reference to it) are due only in final and remediation runs; (2) milestone runs stop at the first failing command, recording the rest as not run, and the planner orders commands fastest first; (3) Claude workers run with `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`, `BASH_DEFAULT_TIMEOUT_MS` = the validation-command timeout, and `BASH_MAX_TIMEOUT_MS` = the job timeout, and the implementer runs the runner in the foreground; (4) `estimate_loc` counts added or changed lines, and a check covering both a size overrun and a plan change answers the size classification with plan concerns in the rationale; (5) `/implement` merges the base branch into the epic branch before each implementer job; (6) a criterion that depends on a measured result carries an **If missed** line approved at Gate 1, which the implementer applies; (7) the criteria file refers to documents by repository path, not relative links | Of 57 implementer jobs, 28 ended before `done`: owner decisions mid-implementation (about 9), size checks (5), criterion mapping (about 5, U34), environment blockers (6), late merges of `main` (5), and test runs started in the background that died with the `--print` session (4; a session waits at most 10 minutes for background work, the runs took 14 to 40). 33-71% of test runs failed and each retry reran every command; SAG-122's live commands added about 43 minutes per run. Verified 2026-10-16 with `claude --print --safe-mode`: the timeout variable applies, and the disable variable removes `run_in_background` (without it the model used it). Codex workers are not covered: not measured |
| U36 | When breaking a PRD into epics or splitting an epic that grew too large, the planner tries, at low to medium effort, to draw boundaries that let some epics be implemented in parallel: cut along modules, data ownership, or integrations; give shared groundwork to one small epic first or agree the contract up front; never add mocks or abstractions, or split value the user needs together, only for parallelism. Two epics are parallel tracks only when no dependency joins them and they share little of what they touch; each epic's `details.md` records Depends on, Can run alongside, and Touches (user, 2026-10-16: "not all of them, not at any cost, only when it makes sense") | Sagara's last four epics each shared 10 to 24 production or configuration files and 8 to 13 architecture docs with every other one, although none was a functional dependency of the next; `/prd_breakdown` judged parallel tracks by dependencies alone |
| U37 | From Anthropic's October 2026 guidance for the Claude 5 family (user, 2026-10-17): (1) the Claude planner and implementer run at `high` instead of `xhigh` (supersedes U5 and U8 for Claude workers; Codex workers and audit reviewers unchanged), an experiment measured on the next Sagara epic against SAG-122 to SAG-125 (busy time, implementer jobs, audit blocking and major findings per 1,000 lines) before it is kept; `high` rather than `medium` because Sagara has many edge cases; (2) within a story the implementer runs the tests the change affects and leaves the full suite to the runner, with long output in a file; (3) every worker assignment states the job's time limit as guidance only: never cut a story, a test, or an edge case short to fit; (4) the README advises project instruction files under about 200 lines; (5) the adjudication format asks for evidence, not reasoning | Anthropic: Opus 5.5 defaults to medium, use high when edge cases are likely, "reserve xhigh and max for work where you've measured a quality gain"; elapsed-time signals made Opus 5.5 finish sooner at comparable quality; asking for reasoning in the response can trigger refusals; "bloated CLAUDE.md files cause Claude to ignore your actual instructions". Not adopted: `--bare` (needs an API key; Scope uses the subscription), capping review rounds (conflicts with no finding accepted because a budget ran out), `/goal` continuation for workers |
| U38 | Safe-mode Claude workers read `CLAUDE.md` with every file it imports through an `@path` line, otherwise `AGENTS.md` (user, 2026-10-17, after the Sagara prompt audit) | Safe mode does not load `CLAUDE.md` or its imports, and Sagara's `CLAUDE.md` now imports `AGENTS.md` (`@AGENTS.md`) instead of asking the model to read it, which the audit found unreliable |
| U39 | `/overseer {name} [epics]` (Codex: `scope:overseer`) formalizes the program overseer (user, 2026-10-23: "implement the /overseer function"): `docs/oversight/<name>.md` is its state and handoff; at Gate 1, at plan (one comparison of plans refined in parallel) and before merge it fills `commands/overseer/drift-audit.md` and runs `scope_oversee.py audit`, which sends the same prompt to the project's audit reviewers, read-only and in parallel (`scope_launch.run_read_only`, shared with epic reviews); it verifies every major finding, writes checks under `docs/oversight/<name>/checks/`, and relays corrections in `docs/oversight/<name>/notes/<epic>.md`, which `/epic_refine`, `/implement` and `/wrap_epic` read through `commands/overseer/epic-session.md` (the drift rule; checks due at Gate 1, plan ready and audit settled). The overseer flags and the user decides; it never edits an epic's criteria, plan, review or approvals | Sagara ran three overseers by hand (the signal model program, Alpha backend and frontend); the signal model program's kept about 40 hand-made prompt, note and check files in `tmp_debug/overseer/`, and two independent audits per check were its rule. In the SAG-134 to SAG-136 Gate 1 check, Opus alone found 7 of the 29 kept items and Codex alone 8; a replay of those audits with Sonnet 5.5 missed 3 of Opus's 7 outright, including the issues behind two of the four owner decisions, so audits keep the project's audit reviewers (Opus and Codex by default) |
| U40 | CodeGraph hybrid (user, 2026-10-24: "implement the CodeGraph hybrid plan with the recommended answers to D1-D6"): (1) Codex reviewers, including overseer auditors, get the CodeGraph MCP server per run (`-c mcp_servers.codegraph.*` from `codegraph_mcp` in the policy; the shared daemon, `codegraph_explore` only) instead of `--add-dir .codegraph`; (2) Claude workers and reviewers and Codex workers keep the CLI, with its exact query syntax in the assignment; (3) a checkout without its own `.codegraph/`, or without the CLI, gets no CodeGraph instruction and no MCP server; (4) the runner syncs the job's index before each worker, review round and audit (`refresh_index`, failures ignored), and the commands keep only the one-time `codegraph init` (supersedes "one sync per command"); (5) Codex CLI 0.160.0 minimum | Measured on Sagara SAG-124 to SAG-139: Codex reviewers tried CodeGraph in 126 of 127 jobs, 224 queries, 0 answers ("unable to open database file"), plus 271 `--help` calls, 9.4% of their shell commands: CodeGraph opens its WAL database read-write, Codex's read-only sandbox forbids the `-wal`/`-shm` files, and `--add-dir` only applies to workspace-write. Codex starts MCP servers outside that sandbox: a read-only `codex exec` with the overrides got `codegraph_explore` answers (0.160.0, CodeGraph 1.6.2). Claude `--safe-mode` loads no MCP server even with `--mcp-config`, and dropping it cost about 12x on a first turn. Worktree indexes went unsynced for a whole `/implement` (median up to 36 unseen code commits at implementer start), and 7 SAG-135 jobs ran in a worktree without an index, which CodeGraph answers from the nearest parent's index. Evidence: `tmp_debug/codegraph-usage/` |
| U41 | A reviewer running in an epic worktree is told where the run logs are (user, 2026-10-26: "take the verification log-path finding next"): its assignment says Scope keeps every job's logs under the main checkout's `tmp_debug/scope-runs/` and that a `logs:` path in `verification.yaml` is relative to the main checkout; the recorded paths stay repository-relative, so no home directory is committed | Sagara's audits raised the same finding in 9 epics from SAG-113 to SAG-140 (10 Codex findings, 5 of them major, one more suggestion in each of SAG-114, SAG-131 and SAG-134): the `logs:` path "does not exist" in the worktree, because `run_dir` writes under the main checkout and `tmp_debug/` is git-ignored. All but one were rejected and the rejection accepted in a verify round, which each cost a reviewer run. The audit focus asks reviewers to reconcile the record with the raw logs it points to |
| U42 | A story-size guideline, not a limit, beside the complexity cap (user, 2026-10-28: "I would place it as a guideline more than a rule", then "implement this guideline in Scope now"): count production code only, without tests, docstrings, comments, prompts or configuration files; about 200 lines at complexity 6-7 and 300 below; a story above it is a hint to split along a natural seam, kept whole when splitting would cut one testable outcome in two. It applies to the planner's stories, not to an author's `details.md` story table, and `estimate_loc` and the size check are unchanged | Measured on 453 stories of 15 Sagara epics (SAG-113 to SAG-140), counting code lines as the size check does: actual size matched the plan's `estimate_loc` at the median (about 1.0 at complexity 3-5, 1.2 at 6); complexity 5-6 stories were built at a median 75-106 lines, 90th percentile 178-238. Planned above the guideline: 5 of 79 stories at complexity 6-7, 2 of 374 below; built above it: 13 of 74 and 3 of 364. Later fixes naming a story (5-9% per size band) did not rise with size. Evidence: `tmp_debug/story-size/` |
| U43 | An epic-size guideline, not a limit, beside the story-size guideline (user, 2026-11-10: "we can provide a soft limit on LoC per epic, or stories per epic", then "Implement 2,500"): about 2,500 production lines for the whole epic, counted as for stories; an estimate above it at Gate 1 is a hint to split the epic in two along a natural seam, preferring parts that touch different code, and the planner proposes the split as an open product question; kept whole when the parts could not ship separately. Lines, not a story count, because the count depends on how finely stories are cut | Sagara's Opus 5.5 planners proposed splits at about 2,200-2,500 production lines: SAG-133 (about 3,000, called high risk for one pass), SAG-148c (split into 2,350 + 1,010, now 2,600 + 1,660); SAG-147 (Gate 1 2,500, built 2,650) and SAG-152 (about 2,200) stayed whole. Median of SAG-113 to SAG-140: 22 stories, about 1,400 lines. Neither OpenAI nor Anthropic publishes a size figure; BMAD bounds an epic at roughly 20 sessions |
| U44 | Lint and type checks for every language an epic changes (user, 2026-11-25: "we need to update scope to include lint+ruff for frontend languages (typescript, react)", then "Add examples" and "scope should make sure the proper lint tools are installed"): the planner's validation rule names per-language examples (Python: `ruff check .`, `mypy`, `pytest --junitxml={junit}`; TypeScript and React: `eslint .`, `tsc --noEmit` or `tsc -b`, `vitest run --reporter=junit --outputFile={junit}`), preferring the project's own commands; at the baseline, a language the epic changes without a lint or type tool, or with the tool not installed, becomes a Gate 1 question (add the standard tool in the epic, or leave the check out with the user's reason), so `unavailable_evidence` for `lint` or `types` records the user's decision. No runner change: a declared command whose tool is missing already fails verification | Scope was already language-agnostic (required_checks lint and types, {junit} placeholder, Pygments lexers for .ts/.tsx/.jsx); sagara-web plans listed lint as unavailable because the repo had no linter until branch chore/lint-eslint (FRONTEND-ADR-021, ESLint 9 with typescript-eslint, react-hooks and jsx-a11y). Ruff is Python-only |
| U45 | Criteria-writing rules for the planner and product owner (user, 2026-12-02: "Pilot as planned", then "push to main"): `governance/criteria-writing.md`, 10 rules from the STE100 writing trial, appended by the launcher to every planner prompt and referenced by the product-owner agent; rule 10 keeps approved criteria in their words | The trial's candidate wording held 27/27 for Opus and Codex readers and the owner preferred it 4-1-1, but its rewrite drifted in meaning until a two-model fidelity check caught it, so the rules apply to new criteria only |
| U46 | Codex models: `gpt-6.1-sol` becomes `gpt-6.2-sol` everywhere (planner, implementer, default reviewers, Codex developer agent), efforts unchanged; the Codex minimum CLI version rises from 0.160.0 to 0.166.0 (user, 2026-12-02: "Replace gpt-6.1-sol with gpt-6.2-sol") | OpenAI documents Codex CLI 0.166.0 as the minimum for GPT-6.2 Sol; a one-line `codex exec` with gpt-6.2-sol answered on the local CLI 0.171.0 |
| U47 | A challenge step in `/epic_refine` (user, 2026-12-02: "Plan it", "the challenge needs to include over-engineering, overly complex design or criteria, can it be safely simplified and/or made smaller, gaps, etc", then "Skip to building"): the criteria template gains "Owner's goals"; before Gate 1 the refine reviewers run `review --mission challenge` (focus `commands/epic_refine/reviewer-challenge.md`: what breaks or is missing, what is over-built or could be smaller); the round is recorded in `review.md` with untracked points that a planner answers (revised, declined, user) and Gate 1 shows; the refine focus gains a fifth question on the Owner's goals, concrete failure scenarios, and over-building | Ad-hoc gpt-6.2-sol red teams found what Scope's refine reviews did not; on SAG-159a, after round 1 settled, one found 4 blocking and 6 major problems. The red teams carried the owner's goals and challenged the criteria, which the refine focus forbids. Plan: `docs/criteria-challenge-plan.md`; Step 0 (model vs prompt) skipped by the user |
| U48 | OpenCode 2 (user, 2026-12-04, reported from AUDIO-12: the `muse-spark-1.3` adjudicator failed preflight under OpenCode 2.4.3): with Scope's private data directory, `opencode models` and `opencode run` try to start their own background service on the port the user's running service holds and exit, which preflight reported as "does not list model"; 2.4.3 also rejects `run --pure`, `--variant` and `--dir`. Both calls now pass `--standalone` (a private server per run), the effort goes in the model as `provider/model#effort`, the working directory is the process's cwd, and `--pure` is dropped (no OpenCode plugins are configured, and `DIRECTOR_BIN` already keeps Director out). Policy: `min_cli_versions.opencode` 2.4.3, the version checked. Not run end to end: every configured OpenCode model is billed by API key, so the first real run is the AUDIO-12 adjudicator | `scope_providers.py`, `scope-policy.yaml`, architecture §OpenCode, `test_launch.py` |
| U49 | Accepted criterion misses reach Gate 2 (user, 2026-12-05: "Scope can't accept a missed criterion", then "build it"; SAG-159a O-18 had to map AC-029 and AC-047 to evidence tests, which showed them as passed): the runner failed every miss, even one an approved **If missed** line lets stand, because a failing bar test fails its command and an expected failure reads as skipped. `scope_check.py accept-miss --criterion --measured --approver --reason` records the user's acceptance in `approvals.yaml` (a renewed Gate 1 clears it); a criterion whose mapped bar test is skipped as a strict expected failure and has that record is `missed, accepted`, not a problem; a met bar turns the strict expected failure into a failure. Gate 2 lists each accepted miss with its figure and the user's words; audit reviewers check the figure, not the decision. `/implement` records the user's acceptance at `needs_user`, and a miss an approved If missed line lets stand before the final rerun | `scope_check.py`, `scope_verify.py`, `implement.md`, `implementer.md`, `wrap_epic.md`, `reviewer-audit.md`, architecture §4.4 and verification, `test_verify.py`, `test_check.py` |
| U50 | `/wrap_epic` ends with **Remaining post-epic tasks** (user, 2026-12-05: "at the end of wrap_epic command, we should list in a dedicated section the 'Remaining post-epic tasks' for the epic"): every step still needed after the merge, with who does it and where it is recorded, gathered from the archived plan (Dependencies, Progress log, Decision log, Surprises and discoveries), accepted misses, the audit's accepted tradeoffs and optional open minor findings, open owner questions, an unpushed base branch, and, with Director installed, the epic's open items; "None" when nothing remains | `wrap_epic.md` |
| U51 | Default Codex reviewers (refine high, audit xhigh): `gpt-6.2-sol` becomes `gpt-6.3-astra`; Codex workers and the Codex developer agent stay on `gpt-6.2-sol` (user, 2026-12-11: GPT-6.3 Astra gets about 3× the included usage of GPT-6.2 Astra on ChatGPT Pro; "Reviewers only"); Sagara's and sagara-web's `.scope/reviewers.yaml` moved the same way | Codex 0.177.1 lists `gpt-6.3-astra` with high and xhigh effort (models cache, 2026-12-11); no minimum CLI version documented, so none added |
| U55 | A red-team pass at the end of `/epic_refine` (user, 2026-12-11: "should we Add something similar at the end of epic_refine? If yes, I would use gpt-6.3-astra", "Plan it", then "Build it" with the plan's three recommendations): once the refine review settles, `review --workflow refine --mission redteam` runs the epic's red team once (skipped only when the user says so; `--context` carries the user's own concerns) with the adversarial brief `commands/epic_refine/reviewer-redteam.md`: settled decisions and existing findings are not reopened, each finding gives a failure scenario, file:line evidence and the smallest fix, and a `## Verdict` says whether the plan is safe to implement. Its findings are tracked and loop through the resolve step; the red team verifies its own fixes. The red team is a `red_team` entry beside the refine adjudicator (role `red_team`, name `red-team-<model>`), default `default_red_team` codex gpt-6.3-astra high, set with `scope_reviewers.py set|epic --red-team`; `status` reports `red_team_ran` and `settled` does not require it, so already-refined epics stay settled. To stay within the 150-line budget, `/epic_refine` no longer removes Scope 1.x artifacts; the README lists the files to remove by hand | After U47, manual post-plan red teams still found 15 to 18 new issues each on SAG-157f, 184a, 186 and 148h1 (184a: 3 blocking, 13 major). Plan: `docs/refine-red-team-plan.md`; `scope_launch.py`, `scope_review.py`, `scope_reviewers.py`, `scope_common.py`, `scope-policy.yaml`, `epic_refine.md`, `reviewer.md`, `reviewers.md`, architecture §4.1 and reviewers, READMEs |
| U56 | Opt-in parallel validation groups (Sagara SAG-190, 2026-12-15: a full `scope_verify.py run` took about 2h09m because every command ran in turn): a validation entry may carry `group: <name>`; consecutive grouped entries form one block whose groups run at the same time (`ThreadPoolExecutor`), each group's entries in plan order, and the next entry starts once every group has finished. Each entry keeps its own logs, JUnit file, per-command timeout and row in plan order; at a milestone a failure stops entries not yet started, while running ones finish; `final_only` is unchanged. `scope_check.py plan` refuses an empty or non-string group. Plans without groups run exactly as before | Sagara's unit suite (23 min), six suites on one database (72 min, which must stay serialized: they share its public schema) and a suite on another database (34 min) use different resources; three groups would take a run to about 75 minutes. Opt-in, so plans of epics in flight are untouched. Concurrent coverage runs need separate `COVERAGE_FILE`s and a `coverage combine` before the coverage check (template, planner, architecture §8) |
| U57 | Claude Opus 5.6 and Sonnet 5.6 (user, 2026-12-21: "opus 5.6 and sonnet 5.6 have been released. Update scope pinned versions"): `min_cli_versions.claude` 2.1.280 becomes 2.1.354, so preflight refuses a Claude Code whose `opus` and `sonnet` aliases still mean the 5.5 models. Scope names Claude models only by these aliases (U27) and always sets effort, so no model ID or effort changes | Claude Code changelog 2.1.354: "Added Claude Opus 5.6 (`claude-opus-5-6`), now the default Opus model on most plans and providers", same for Sonnet 5.6. Both models keep the five effort levels (Anthropic docs, What's new in Opus 5.6 / Sonnet 5.6); this machine had 2.1.346 |

## Codex review #1 (design) dispositions

All 17 findings were accepted; none rejected.

| # | Sev. | Finding | Fix |
|---|---|---|---|
| F1 | blocking | Milestone runs required criteria of later milestones | Milestone runs require criteria of `done` stories; final/remediation require all |
| F2 | major | No criteria-renewal path during implementation/audit/wrap | "Renewing Gate 1 on the branch" in `/implement`; `approve` works in the worktree |
| F3 | major | Audit remediation ignored implementer statuses | Audit dispatches statuses as `/implement` step 1 |
| F4 | major | Audit completeness not tied to a reviewed commit | Rounds record `commit`; `fresh` required for settled and Gate 2 |
| F5 | major | No transition after diagnosis | `blocked` state when `still_open` follows a diagnosis; prompts handle it |
| F6 | major | Duplicate semantics undefined | Raisers include duplicates; all raisers verify; adjudicator excludes all raisers |
| F7 | major | Minor-guard rejection could become a tradeoff | `disproportionate` disposition always checked and adjudicated |
| F8 | major | Exit-code-only criteria could never pass | `command:<id>` references, recorded as `passed_by_exit_code` |
| F9 | major | JUnit failures masked by exit code | Failures, errors, missing JUnit all fail the run |
| F10 | major | Net size hid rewritten code | Count added code lines |
| F11 | major | Re-baselining exempted new growth | Incremental 1.5× test since the last accepted check |
| F12 | major | Waiver left Gate 2 summary stale | Waiver in `review.md`, re-run Gate 2, findings still must close |
| F13 | major | Gate 1 pre-approval not tied to content | Removed; approval of the content as shown |
| F14 | minor | Implementer stopped for already-planned work | Stop only for departures from the reviewed plan; resume via `implement` rounds |
| F15 | minor | Severity edits contradicted ownership text | Ownership text allows raising minor to major |
| F16 | minor | Gate 2 lacked concepts comparison | Gate 2 prints the plan's Concepts section |
| F17 | minor | No git-diff scope warning | `test_paths`; changes outside planned paths reported |

Suggestions taken: script paths quoted in prompts; commands run with `sh -c`
(documented). Regrowth guardrails go into `docs/scope-architecture.md` (M4).

## Codex review #2 (branch) dispositions

| # | Sev. | Finding | Disposition |
|---|---|---|---|
| F1 | blocking | A failed round advanced freshness; completeness was historical | Fixed: only successful rounds count; completeness from the last successful full round and same-content reruns |
| F2 | major | Any waiver covered every missing review | Fixed: one waiver per missing provider, and at least one completed review |
| F3 | major | State and verifier selection used different histories | Fixed: both use outcomes since the last reopening |
| F4 | major | Duplicates dropped their own requirements | Fixed: duplicates add severity and category to the shared finding |
| F5 | minor | Minors rode along only with blocking/major passes | Fixed: any mandatory check triggers the pass |
| F6 | minor | Two reviewer answers in one round triggered diagnosis | Fixed: count failed rounds |
| F7 | major | `--providers` could break independence | Fixed: verifier must be a raiser or the fallback; adjudicator/checker uninvolved |
| F8 | major | Zero planned growth disabled the size trigger | Fixed: growth with no planned growth is over |
| F9 | major | JUnit ids with `/` did not match | Fixed: normalize both sides |
| F10 | major | Duplicate validation ids reused reports | Fixed: ids unique (plan check and runner); report path cleared before each run |
| F11 | major | Timeout killed only the shell | Fixed: commands run in their own process group via the launcher's process runner |
| F12 | major | `shell=True` means cmd.exe on Windows | Fixed in part: commands always run with `sh -c`. Rejected: adding a Windows CI run of the runner; Windows runner support is not in the plan and was not validated in Scope 1.x either (stated as a limitation) |
| F13 | minor | `/decision` boundary too broad | Fixed: only ADR folders and `decisions.md` |

## Surprises and discoveries

- Codex loads the user's global `AGENTS.md` even with `--ignore-user-config`
  (a test commit reply carried the user's "--Response #N" rule). Relevant for
  D16 later; no action now.
- Dry run: the machine's Claude CLI (2.1.278) could not run `claude-opus-5-5`
  (needs ≥ 2.1.280). Preflight passed (flags, auth) but the job failed in 2 s
  with the API message surfaced in the job JSON; the user updated the CLI.
  Preflight does not probe model support (no catalog command for Claude).
- `git check-ignore .codegraph` reports "not ignored" for a missing directory
  when the ignore pattern is `.codegraph/`; the prompts now use
  `git check-ignore -q .codegraph/`.
- Dry run bug: `scope_common.git()` stripped leading whitespace, so the first
  `git status --porcelain` line of a modified tracked file lost a character
  (`ocs/epics/...`), producing a false planner warning and skewing freshness
  and coverage checks. Fixed (`rstrip`) with a regression test; the fake
  provider tests had only untracked files.
- Dry run gap: a Codex read-only reviewer could not open the CodeGraph
  database. The old runner passed `--add-dir <index>` to Codex reviewers; that
  harvested detail had been dropped and is restored with a test.
- 2026-09-23 User review of the final report: merge approved; planner effort
  `xhigh` (U5); planner prototyping outside the repository allowed (U6);
  `ccusage` for cost measurement (U7); Claude Code ≥ 2.1.280 required.
- 2026-09-24 The handoff brief said SAG-113 was waiting for Gate 2. It had
  already been merged on sagara `main` (`6ee973ae`, 21:56 local, trailers
  pinning `30210a91`, approver Patrick), and `/sync_product` ran at 22:04
  (`f0934824`). The worktree is gone; the local branch `epic/SAG-113` remains.
  A `verify --recheck` no longer applies.
- 2026-09-24 SAG-113's plan.md (2,148 lines): Stories 511 (about 440 of them
  "Story notes" that pre-specify implementation steps), Decision log 403,
  Progress log 394, Approach 267, Validation 182. One story note told the
  implementer to record commands and diffs in the progress log, which is where
  the transcripts came from. U12 bounds the logs; story notes are not bounded.
- 2026-10-02 Codex workers and reviewers never received Director's injection:
  hook trust lives in `config.toml`, which `--ignore-user-config` skips (V1).
  Plan §8 assumed the opposite. The exemption is accidental, which is why L38
  sets `DIRECTOR_BIN` anyway.
- 2026-10-02 OpenCode reviewers load the user's global `~/.claude/CLAUDE.md`
  (V8), as Codex loads `~/.codex/AGENTS.md`; Claude workers in safe mode load
  neither. The user's global rules therefore reach some reviewers and not
  others (O7).
- 2026-10-02 `/session-handoff`'s local exclude has never worked in a linked
  worktree: it writes `info/exclude` under `--git-dir`, which git ignores
  there (V10, O6).
- 2026-10-02 Director writes `.director/` in every git repository where a
  hooked session runs, adopted or not (V9), so the exclude matters as soon as
  Director is installed anywhere on the machine.
