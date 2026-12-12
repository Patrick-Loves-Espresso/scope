<p align="center">
  <img src="assets/scope-banner.png" alt="SCOPE Banner" />
</p>

# SCOPE

**Simple Claude/Codex Orchestrator for Product Engineering**

SCOPE makes Claude Code or OpenAI Codex work like a disciplined product team
that you direct rather than babysit: aligned with your intent, grounded in
durable documentation, and independently verified before anything is merged.

Claude: idea → /prd_create → /prd_refine → /prd_breakdown → /epic_refine → /implement → /wrap_epic

Codex: idea → scope:prd_create → scope:prd_refine → scope:prd_breakdown → scope:epic_refine → scope:implement → scope:wrap_epic

**Already have code but no docs?** Use `/re_documentation` to reverse engineer the product and architecture documentation from your existing codebase.

You stop the work twice per epic: once to approve the acceptance criteria,
once to approve the exact commit that is merged. In between, Scope asks only
for genuine product decisions.

**NOTE:** for Codex, replace "/" with "run scope:"

---

## What It Does

### Forward Engineering (PRD to Code)

- **`/prd_create`** — Interview the user to create a lightweight first-pass PRD before refinement
- **`/prd_refine`** — Interactively refine a product requirements document using a checklist-driven approach
- **`/prd_breakdown`** — Break the PRD into implementable epics with architecture and dependency analysis
- **`/epic_refine`** — Draft observable acceptance criteria with your goals, a size estimate and a "not building" list, have your reviewers challenge them (what breaks, what is over-built) before your approval, write a living plan, settle one review by your reviewers, then have a red team attack the settled plan once
- **`/implement`** — Build the plan in a git worktree with one implementer that commits per story, runner-executed tests, a size check after each story, finalized docs, and the independent audit
- **`/audit_epic`** — Your reviewers audit the branch independently, including docs against code; findings are fixed and verified, or rejected and adjudicated
- **`/wrap_epic`** — Show the exact commit for your approval and merge exactly that commit, with the approval recorded in the merge commit
- **`/sync_product`** — Update product documentation when implementation reveals scope changes
- **`/overseer`** / **`scope:overseer`** — Oversee a program of epics that separate sessions refine and implement in parallel: hold them to the program's decided items and interfaces, run two independent drift audits at Gate 1, at plan and before merge, verify every finding before relaying it, and prepare your decisions. Its state and handoff live in `docs/oversight/<name>.md`
- **`/scope_reviewers`** / **`scope:reviewers`** — Choose the reviewers (Claude, Codex, or OpenCode models; mandatory or optional) and the adjudicator for refinement and audit, with a preflight of each ([details](#choosing-reviewers))

### Reverse Engineering (Code to Docs)

- **`/re_documentation`** — Reverse engineer product and architecture documentation from an existing codebase. Two agents scan your code, interview you about decisions and rationale, then generate 24 documentation files (9 product + 15 architecture)

### Knowledge capture

- **`/decision`** — Record an architecture (ADR) or product (PDR) decision with its rationale
- **`/lesson`** — Capture a lesson learned with a detection rule
- **`/audit_decisions`** — Find undocumented decisions in the code

### Session Continuity

- **`/session-handoff`** / **`scope:session-handoff`** — Create an ephemeral `session-handoff.md` at the active worktree or project root when a long session has become inefficient. The file captures enough durable context for a fresh agent to assess the state and recommend the next course of action without treating unconfirmed next steps as instructions. The file is overwritten on each run and should not be tracked by git. With Director installed, it sends you to Director's handoff instead (Claude Code `/director:handoff`, Codex `$director-handoff`).

## How It Works

The command you run is the only process that talks to you. It orchestrates
fresh provider processes through Scope's launcher:

- a **planner** writes the acceptance criteria and the plan;
- an **implementer** writes the code, tests, and docs, and commits per story;
- **reviewers** (read-only; Claude and Codex by default, plus any OpenCode
  model you add) review the plan and audit the result, and an **adjudicator**
  you choose settles disputed rejections. `/scope_reviewers` sets them for the
  project; a lifecycle command can change them for one epic. Each review ends
  with metrics per reviewer: time, findings by severity (unique ones in
  parentheses), fixed and rejected.

Workers run on the provider that hosts the command. Scope appends the
simplicity-and-size rules to every worker and reviewer prompt: build the
minimum that satisfies the criteria, story complexity at most 7/10, stories of
about 200 production lines at complexity 6–7 and 300 below, epics of about
2,500 (guidelines), modules at most 450 code lines. Tests are executed by Scope's runner, never reported by a
model.

Each epic keeps six files: `details.md`, `acceptance-criteria.md`,
`approvals.yaml`, `plan.md`, `review.md`, and `verification.yaml`. Git records
everything else. Raw logs go to the git-ignored `tmp_debug/scope-runs/`.

CodeGraph is optional. When its CLI is installed, the lifecycle commands create
the index of each checkout once, the runner syncs it before each job, and
workers and reviewers query it read-only: Codex reviewers through the CodeGraph
MCP server the runner gives them (their sandbox cannot open the index), everyone
else through the CLI. Add `.codegraph/` to the target repository's `.gitignore`.

See [the architecture](docs/scope-architecture.md) for the full lifecycle.

## Installation

Clone Scope first:

```bash
git clone https://github.com/Patrick-Loves-Espresso/scope.git
cd scope
```

Install the Python dependencies with the interpreter Scope should use:

```bash
python3 -m pip install -r requirements.txt
```

On Windows:

```bat
py -3 -m pip install -r requirements.txt
```

### macOS and Linux

**Install to a project** (commands available only in that project):

```bash
./install.sh /path/to/your-project
```

**Install to user directory** (commands available in all projects):

```bash
./install.sh --user
```

**Install to current directory** (default):

```bash
./install.sh
```

### Windows

Run these commands from Command Prompt. In PowerShell, prefix the installer with `./` or `.\`.

**Install to a project** (commands available only in that project):

```bat
install.bat "C:\path\to\your-project"
```

**Install to user directory** (commands available in all projects):

```bat
install.bat --user
```

**Install to current directory** (default):

```bat
install.bat
```

Both installers copy the same commands, worker prompts, agents, skills,
governance, scripts, the policy file, and the Codex plugin assets, and remove
files retired by earlier Scope versions. Project installs also create
`.scope/config.yaml` when it does not already exist. The default configuration
uses local Markdown documentation in `./docs` and local YAML tracking in
`./tracking`; Jira and Confluence are not required.

**Upgrading from Scope 1.x.** Reinstall; the installers remove the old
lifecycle files. An epic in progress on the old version is re-planned: remove
its old-format artifacts (`design.md`, `delivery-manifest.yaml`,
`file-plan-story-*.yaml`, `refinement-*`, `implementation-*`,
`audit-findings.yaml`, `epic_audit.md`, `reviews/`) with a commit, then run
`/epic_refine` on it, which re-drafts the criteria for your approval and
writes a new plan. What happens to code
already produced under the old version is your decision.

**Upgrading to configurable reviewers.** Reviewers are no longer fixed to
Claude and Codex with a Muse Spark fallback. After reinstalling, run
`/scope_reviewers` once to choose an adjudicator; `/epic_refine` and
`/audit_epic` stop until one is set (see [Choosing Reviewers](#choosing-reviewers)).

## Quick Start

**Starting from an idea or a PRD:**

```
0. /scope_reviewers         → Once per project: check the reviewers and choose an adjudicator
1. /prd_create              → Create a first-pass PRD if you do not have one
2. /prd_refine              → Refine it interactively
3. /prd_breakdown           → Get epics with dependencies
4. /epic_refine EPIC-001    → Approve the acceptance criteria; Scope plans and reviews
5. /implement EPIC-001      → Build, verify, and audit it in a worktree
6. /wrap_epic EPIC-001      → Approve the exact commit and merge it
```

**Starting from existing code:**

```
1. /re_documentation        → Reverse engineer product + architecture docs
2. /prd_refine              → Refine/extend the PRD for new features
3. /prd_breakdown           → Break into epics
4. Continue as above
```

## Choosing Reviewers

`/scope_reviewers` (Codex: `scope:reviewers`) chooses who reviews your epics.
It is the only command that changes the project's reviewers; their settings
live in `.scope/reviewers.yaml`, which reinstalling Scope never touches.
Commit the file if everyone on the project should share it.

There are two sets: `refine`, used by `/epic_refine`, and `audit`, used by
`/audit_epic` and by the checks inside `/implement`. Each set has:

- **reviewers**: a CLI (`claude`, `codex`, or `opencode`), the exact model
  string that CLI takes, and an effort. Every reviewer is **mandatory** unless
  you mark it **optional**. A review counts only when every mandatory reviewer
  completed it, and a failed one is retried once. An optional reviewer is not
  retried and never blocks; its blocking and major findings must still be
  resolved, its minor ones never block.
- **one adjudicator**, which settles every rejected finding that its reviewer
  maintains. Scope assumes no model for it: until you choose one,
  `/epic_refine` and `/audit_epic` stop and ask you to.
- **one red team**, `refine` only. Once the review settles, `/epic_refine` runs
  it once to attack the plan: settled decisions stay settled, and each finding
  gives a concrete failure scenario and the smallest fix, ending with a verdict
  on whether the plan is safe to implement. Its findings are fixed or rejected
  like any other, and it verifies the fixes. The default is Codex
  `gpt-6.3-astra` at `high`; change it with `--red-team`. It runs unless you
  tell `/epic_refine` to skip it.

Without your own choice, the defaults are Claude (`opus`) and Codex
(`gpt-6.3-astra`), at `high` effort for refinement and `xhigh` for the audit.
Claude's `opus` and `sonnet` are aliases that follow the latest model of the
family; Codex models are pinned. OpenCode models are written as
`provider/model`, exactly as OpenCode takes them. Scope never guesses a model
name: if yours is not exact, the command asks.

```
/scope_reviewers                                          → show reviewers, adjudicator, preflight
/scope_reviewers set the adjudicator to claude sonnet xhigh
/scope_reviewers add opencode zai/glm-5.3 high as an optional reviewer
/scope_reviewers for the audit, replace codex with opencode moonshot/kimi-v3 xhigh
```

Without a qualifier a change applies to both sets; "architecture" or
"refine" means only `refine`, and "implementation", "qa", or "audit" means
only `audit`. Saving preflights every reviewer and warns about an unavailable
CLI or model, a single reviewer (no second opinion), or an adjudicator with
the same model and effort as a reviewer (it would judge findings its own model
raised). `max` effort is used only when you ask for it.

**For one epic only**, add the request to a lifecycle command; it is recorded
with your words in the epic's `review.md`, and added reviewers are mandatory:

```
/epic_refine EPIC-002 add opencode zai/glm-5.3 high as a reviewer
/implement EPIC-002 and replace codex with opencode moonshot/kimi-v3 xhigh
```

A replaced reviewer's open findings are verified by its replacement.

**Metrics.** `/epic_refine` and `/audit_epic` end with a table per reviewer:
model and effort, runs (failed ones noted), time, findings by severity as
`total (unique)`, where unique means no other reviewer raised it, and how many
were fixed or rejected; then the adjudicator's runs and the findings it
judged. To add up every epic, run
`python3 .claude/scripts/scope_reviewers.py metrics --all`
(Codex: `plugins/scope/scripts/`).

```
| Reviewer      | Model/effort        | Runs | Time    | Blocking | Major | Minor | Fixed | Rejected |
| opus          | opus/xhigh          | 3    | 21m 40s | 0 (0)    | 4 (2) | 3 (3) | 6     | 1        |
| gpt-6-3-astra | gpt-6.3-astra/xhigh | 3    | 18m 05s | 1 (1)    | 3 (1) | 1 (1) | 4     | 1        |
```

## Running Scope with Director

Director, a session-state tool, is optional: Scope works the same without it.
When it is installed:

- Only the session you talk to sees Director. Scope's runner starts every
  planner, implementer, reviewer, adjudicator, and overseer auditor with
  Director's hooks switched off (`DIRECTOR_BIN` set to a missing path), so no
  reviewer is anchored by the builder's log.
- Scope adds `.director/` to the repository's shared git exclude, so Director's
  per-checkout folder is never committed, from the main checkout or an epic
  worktree.
- `/session-handoff` (Codex: `scope:session-handoff`) sends you to Director's
  handoff instead of writing `session-handoff.md`.
- Each fact keeps one home: scope and approvals in `acceptance-criteria.md` and
  `approvals.yaml`; how the epic is built, your rulings included, in `plan.md`;
  durable decisions in ADRs; where a session stopped, paused work, and
  permissions in Director's handoff. Scope never runs `director promote`.

## Project Structure (Target Project)

```
your-project/
├── .claude/                # Claude installation
│   ├── commands/           # Slash commands
│   ├── workers/            # Planner, implementer, reviewer prompts
│   ├── agents/             # Standalone roles
│   ├── skills/             # Documentation templates and tracking
│   ├── governance/         # Simplicity and size rules, developer checklist
│   ├── config/             # scope-policy.yaml (the only policy file)
│   └── scripts/            # Launcher, verification runner, checker
├── plugins/
│   └── scope/              # Codex plugin with the same layout plus docs/ and .codex-plugin/
├── .scope/
│   ├── config.yaml         # Project configuration
│   └── reviewers.yaml      # Reviewers and adjudicator (/scope_reviewers; never overwritten)
├── docs/
│   ├── product/            # Product docs (strategy, definition, decisions)
│   ├── architecture/       # Current-state technical docs (Arc42 01-13, ADRs, specs)
│   ├── epics/{epic}/       # details, acceptance criteria, approvals, plan, review, verification
│   ├── epics/_implemented/ # Epic folders after implementation
│   └── lessons-learned/
├── wip/
│   └── {epic-id}/          # Git worktree per epic (branch epic/{epic-id})
└── tmp_debug/scope-runs/   # Git-ignored logs of workers, reviewers, and test runs
```

## Key Concepts

**Two gates.** Gate 1: you approve the acceptance criteria, their size
estimate, what is deliberately not built, and what to do about tests that
already fail (the planner runs them first); the approval is recorded by the
content's git hash and commit, and any later change comes back to you as a
diff with its size delta. Gate 2: you approve the exact branch commit, after
seeing the diffstat against the estimate, the audit verdict, the verification
summary, the doc changes, and the plan's decision log.

**Proportionality.** Reviewers flag speculative generality and scope beyond
the criteria. After each story the runner compares production code lines with
the plan's estimate; growth beyond 1.5× is classified by an independent check,
and only scope growth comes to you.

**Independent review with adjudication.** Findings are fixed or rejected with a
reason. The reviewer who raised a finding verifies the fix; a rejected finding
goes back to that reviewer and, if maintained, to the adjudicator, which
examines it from scratch. A finding that survives two fixes gets an
independent diagnosis. No finding is accepted because a budget ran out, and an
audit missing a mandatory reviewer never passes.

**Runner verification.** The plan declares its validation commands; Scope runs
them on a committed state, reads standard JUnit XML (pytest `--junitxml`,
gotestsum, a Jest or Vitest reporter), checks that the tests mapped to each
criterion ran and passed, and records the result in `verification.yaml`.
Every plan also declares a `lint` and a `types` check with the project's own
commands, for example `ruff check .` and `mypy` for Python, or `eslint .` and
`tsc --noEmit` for TypeScript and React. When a language the epic changes has
no such tool, or it is not installed, the planner asks at Gate 1 whether to
add the standard one in the epic or leave the check out with a reason.

**Lean project instructions.** Every worker reads the project's `CLAUDE.md`
or `AGENTS.md` at the start of every job. Keep it under about 200 lines:
commands an agent cannot guess, project gotchas, and pointers to the docs.
Anthropic's guidance is that bloated instruction files make Claude ignore the
instructions that matter.

**Durable documentation.** Each epic declares its doc obligations. Before the
audit, the implementer finalizes ADRs, arc42 sections, and specs, and archives
the epic folder on the branch, so the audit checks the docs against the code
and the merge adds nothing unreviewed. `docs/architecture/` holds the current
state only.

## Requirements

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code) and/or the
  [Codex](https://developers.openai.com/codex) CLI, authenticated; Scope uses
  the reviewers you choose with `/scope_reviewers` (Claude and Codex by
  default). Claude Code must be 2.1.280 or newer (preflight checks it)
- [OpenCode](https://opencode.ai) for reviewers or an adjudicator on other
  models (optional; each run gets a private data directory, so parallel runs
  do not collide)
- Python 3 with the packages in `requirements.txt`
- Git

## Repository validation

Install `requirements-dev.txt`, activate the hooks once with
`./scripts/setup-git-hooks.sh`, and run `./scripts/validate-pr-checks.sh`
before committing. The gate checks whitespace, mirrored Claude/Codex files,
the install smoke test (including removal of retired files), the complexity
budgets (lifecycle Python ≤ 3,000 lines, modules ≤ 450 code lines, command
prompts ≤ 150 lines, one policy file), lints the scripts and tests with ruff,
type-checks the scripts with mypy, and runs the test suite with
subprocess-aware coverage (minimum 90%).

## License

MIT
