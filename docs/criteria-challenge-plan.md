# Plan: a challenge step in /epic_refine (draft, 2026-12-02)

Status: implemented as U47 (2026-12-02). The owner chose "Skip to building": Step 0 was not run. Decisions taken as
recommended: D1 both A and B, D3 untracked points, D4 compress `/epic_refine`, D5 Owner's goals section.

## Why

The owner has been running ad-hoc red teams (Codex in a Claude session) around `/epic_refine`. Those red teams find
problems that Scope's refine reviewers did not. The Sagara logs show three causes:

1. **A newer model.** Every red team ran `codex exec -m gpt-6.2-sol` (the three SAG-149 runs used gpt-6.2-astra). Scope's
   refine reviewers ran gpt-6.1-sol. Scope main now defaults to gpt-6.2-sol (U46), but Sagara's and sagara-web's
   `.scope/reviewers.yaml` still name gpt-6.1-sol.
2. **A different question.** A red team challenges the approach against the owner's stated goals, asks targeted
   questions, and wants concrete failure scenarios. Scope's refine focus says "Do not review the criteria's product
   choices". The reviewer standards also exclude hypothetical risks and anything the implementer can decide.
3. **Earlier text, in most cases.** The red teams for SAG-149, the console epics (SAG-174) and SAG-148e ran on draft
   criteria before Scope's review, so Scope never saw the same text.

The clean comparison is **SAG-159a**:
- Scope's refine round 1 (Opus and gpt-6.1-sol, 2026-12-01 02:02Z) found 5 unique gpt-6.1-sol findings, all closed by
  02:12Z.
- At 02:34Z a gpt-6.2-sol red team reviewed the same settled plan and found 4 blocking, 6 major and 1 minor problems.
- Its brief listed the owner's five standing requirements (idempotent, scalable, no bottlenecks, provider routing,
  evidence over merges) and six adversarial questions.
- Refine rounds 4 and 6 followed.

The red teams also looked the other way: SAG-148e asked "anything over-built for the goal?" and its report proposed
two simpler rules; SAG-159's asked what the plan "builds that it should not". The owner wants that direction to be part
of the challenge.

## Goal and success criteria

The goal is to make the red team a Scope step, so that the owner no longer has to run one by hand.

Success, measured on the next two epics refined with this step:
- A manual red team after the refine review settles, at the same model and effort, finds no blocking finding that
  the challenge and the refine review missed.
- It finds at most one major finding that they missed.
- The challenge's findings include at least one safe simplification or size cut per epic, or it says plainly that
  there is none.

## Step 0: separate the model from the prompt (recommended before building)

This step costs four Codex runs and an hour, all on the subscription. They run read-only on SAG-159a at commit
`02:12Z` (the settled round 1 plan).

| Run | Prompt | Model |
|---|---|---|
| a | Scope's round 1 refine prompt, saved in `tmp_debug/scope-runs/SAG-159a/…-refine-full/` | gpt-6.2-sol |
| b | The red-team brief (`tmp_debug/sag159-redteam/prompt.md`) | gpt-6.1-sol |
| c, d | Repeat a and b once, to see run-to-run spread | the same |

Reading the result:
- If run a finds most of the red team's blocking findings, the model was the main cause. The fix is then the model
  upgrade plus a lighter challenge.
- If run b still finds them, the brief was the main cause. Then the challenge step below is the fix.

## Design

### 1. The owner's goals are written down once

The acceptance-criteria template gains a short section, **Owner's goals**. It holds the owner's standing requirements
for this epic, in the owner's words, and is approved at Gate 1. The orchestrator fills it from the conversation and
`details.md`.

Every red-team brief had such a list, and today nothing in Scope's review prompts carries it.

### 2. A new review mission: `challenge`

The mission runs in the refine workflow, on the epic's own refine reviewers (all of them, in parallel). It is
read-only and has a fixed focus file, `commands/epic_refine/reviewer-challenge.md`. The focus asks both ways, against
the owner's goals and the code:

**What breaks or is missing**
- Wrong outcomes: concrete failure scenarios with real inputs, names and pages.
- State and cost: where a crash, retry, race or growth breaks a criterion that touches data, money, external calls or
  shared capacity. Give numbers from the repository, not adjectives.
- Measures: a gate or measure that cannot be proven, can be gamed, or is over-fitted.
- False assumptions about the existing code, checked against it.
- Gaps: something the owner's goals need that the criteria miss, and criteria that contradict each other.

**What is over-built**
- Over-engineering: mechanisms, states, settings, or levels of history or audit that the goals do not need.
- Overly complex criteria or design: rules with many branches where one simpler rule would do as well.
- Can it be made smaller safely? Criteria, stories or measurements to cut or defer, and the lines that would save. Say
  what each cut would risk.

**Output.** Each point gives:
- the direction, either "breaks" or "simplify";
- severity;
- the criterion it concerns;
- the evidence;
- for "breaks", a concrete scenario;
- the smallest fix, or the cut.

The report ends with what is sound and what could not be checked.

The challenge overrides two reviewer standards: a concrete scenario counts as evidence even when it has not happened,
and the challenge may question the criteria's choices. The other standards still apply: evidence, one point per root
cause, and nothing beyond the owner's goals except points labelled "optional".

### 3. Where it runs

- **A. Criteria challenge, before Gate 1 (the core).** After step 1 drafts the criteria, run
  `review --workflow refine --mission challenge`. A fresh planner job answers each point: it either revises the draft,
  or declines with a one-line reason. Points only the owner can settle become open product questions. Gate 1 then shows
  the criteria together with the challenge points and the planner's answers.
- **B. Plan challenge, after the plan (from the SAG-159a evidence).** Add the same "breaks" and "simplify" questions to
  the refine-full focus, with the Owner's goals section as the yardstick. Then the post-plan review does the red team's
  job. B needs no new step, only a sharper refine focus.

Recommendation: do both. Decide B's form after Step 0, because if the model explains most of SAG-159a, B shrinks to
one added question.

### 4. How challenge points are recorded

A challenge round is appended to `review.md` as its own round, with a **Challenge** section, like the Suggestions or
Diagnosis section of other missions. Its points are not tracked findings: no verification and no adjudication. That is
because criteria are the owner's choice, and the owner settles them at Gate 1.

The planner's answers go under each point in `review.md` (disposition-style lines). Gate 1 shows them.

### 5. Models

The challenge uses the epic's refine reviewers. Before the pilot, Sagara and sagara-web need:
- their `.scope/reviewers.yaml` moved from gpt-6.1-sol to gpt-6.2-sol (with `/scope_reviewers`);
- a reinstall of Scope main.

## Changes (estimate about 120 production lines plus prompts)

| File | Change |
|---|---|
| `src_shared/commands/epic_refine.md` | Step 1b (challenge, planner answers) and a Gate 1 line, about 8 lines. The file is at 149 of its 150-line budget, so compress the older-version cleanup paragraph or raise the budget (decision D4) |
| `src_shared/commands/epic_refine/reviewer-challenge.md` | New focus file, the questions above, about 40 lines |
| `src_shared/commands/epic_refine/reviewer-refinement.md` | Option B: the breaks and simplify questions and Owner's goals, about 8 lines |
| `src_shared/workers/reviewer.md` | `Mission: challenge` with its output format, about 15 lines |
| `src_shared/scripts/scope_launch.py` | A `challenge` mission in the refine workflow; its focus file; decision `done`; the Challenge section in the round. Check that `scope_review.py status` and `missing_reviews` ignore challenge rounds |
| `src_shared/skills/project-documentation/templates-technical-arc42-c4/epic/acceptance-criteria.md` | An "Owner's goals" section |
| `src_shared/workers/planner.md` | Answering challenge points; filling Owner's goals |
| `tests/unit/test_launch.py`, `tests/workflow/` | The challenge mission, its round, and status that ignores it |
| Docs | `src_codex/docs/scope-architecture.md`, `SCOPE-README.md`, execplan decision row |

Cost per epic: one more parallel reviewer round before Gate 1 (Opus and Codex, about 5 to 10 minutes) and one planner
job.

## Decisions for the owner

- **D1 Placement:** A only, or A and B (recommended: both, with B's form set by Step 0).
- **D2 Step 0 first:** recommended yes.
- **D3 Recording:** challenge points untracked, with planner answers shown at Gate 1 (recommended). The alternative,
  tracked findings with verify and adjudication, is heavier, and settles product choices without the owner.
- **D4 Line budget for `/epic_refine`:** compress the older-version cleanup text (recommended) or raise the budget to
  160.
- **D5 Owner's goals section in the criteria template:** recommended yes.
