"""Criteria and plan structure, the Gate 1 record, Gate 2, the pinned merge, and the waiver."""

from __future__ import annotations

from pathlib import Path
import subprocess

import pytest

from conftest import CRITERIA, EPIC, EPIC_DIR, PLAN, git, scope
from test_lifecycle import audit, implement, refine


def check(root: Path, command: str, *extra: str, expect: int = 0) -> dict:
    return scope("scope_check.py", command, "--epic", EPIC, *extra, cwd=root, expect=expect)


def write(root: Path, name: str, text: str) -> None:
    (root / EPIC_DIR / name).write_text(text)


@pytest.mark.parametrize(
    ("text", "error"),
    [
        (CRITERIA.replace('  rationale: "One small greeting function"\n', ""), "size_estimate needs"),
        (CRITERIA.replace("### AC-001", "### Greets").replace("### AC-002", "### Rejects"), "no criteria"),
        (CRITERIA.replace("AC-002", "AC-001"), "duplicate criterion AC-001"),
        (CRITERIA.replace("- Localized greetings\n", ""), "'Not building' section"),
    ],
)
def test_criteria_format_errors(project, text, error):
    write(project, "acceptance-criteria.md", text)
    assert any(error in item for item in check(project, "criteria", expect=1)["errors"])


def test_open_questions_block_approval_and_a_missing_file_is_an_error(project):
    assert "does not exist" in check(project, "criteria", expect=1)["error"]
    write(
        project,
        "acceptance-criteria.md",
        CRITERIA.replace(
            "## Open product questions\n\nNone", "## Open product questions\n\n- Should names be trimmed?"
        ),
    )
    assert check(project, "criteria")["open_questions"]
    assert "open product questions remain" in check(project, "approve", "--source", "x", expect=1)["error"]


def test_changed_criteria_need_renewed_approval_with_diff_and_delta(project):
    write(project, "acceptance-criteria.md", CRITERIA)
    record = check(project, "approve", "--source", "Test user in chat")["acceptance_criteria"]
    assert record["commit"] == git(project, "rev-parse", "HEAD~1")
    assert check(project, "criteria")["approval"]["status"] == "approved"
    write(
        project,
        "acceptance-criteria.md",
        CRITERIA.replace("production_loc: 12", "production_loc: 40")
        + "\n### AC-003: Greets in capitals\n\nShouting.\n",
    )
    changed = check(project, "criteria", expect=3)["approval"]
    assert changed["status"] == "changed" and changed["delta"] == "2 → 3 criteria, estimate 12 → 40 LoC"
    assert "+### AC-003" in changed["diff"] and "-  production_loc: 12" in changed["diff"]
    current = git(project, "hash-object", f"{EPIC_DIR}/acceptance-criteria.md")
    written = subprocess.run(["git", "cat-file", "-e", current], cwd=project, capture_output=True)
    assert written.returncode != 0, "the criteria check must not write the current blob to the object store"


@pytest.mark.parametrize(
    ("old", "new", "error"),
    [
        ("## Dependencies", "## Deps", "missing section '## Dependencies'"),
        ("production_loc: 12\n  files: 1", "production_loc: -1\n  files: 1", "estimate needs"),
        ("production_paths: [src/]", "production_paths: []", "production_paths must list"),
        ("{id: S2, title: Reject empty names", "{id: S1, title: Reject empty names", "duplicate story S1"),
        ("milestone: M2, ", "", "S2: needs title, milestone"),
        (
            "complexity: 1, estimate_loc: 6, criteria: [AC-002]",
            "complexity: 9, estimate_loc: 6, criteria: [AC-002]",
            "complexity 9 is above 7",
        ),
        (
            "complexity: 1, estimate_loc: 6, criteria: [AC-002]",
            "complexity: 11, estimate_loc: 6, criteria: [AC-002]",
            "complexity 0-10",
        ),
        ("criteria: [AC-002], status: todo", "criteria: [AC-002], status: started", "status must be todo or done"),
        ("criteria: [AC-002]", "criteria: [AC-009]", "AC-002 is delivered by no story"),
        ("criteria: [AC-002]", "criteria: [AC-002, AC-009]", "unknown criterion AC-009"),
        ("  - id: lint\n    type: check", "  - id: lint\n    type: vibe", "validation lint: needs id"),
        ("validation:", "checks:", "validation: no commands declared"),
        ("  - id: lint\n", "  - id: unit\n", "duplicate validation id unit"),
        ('  AC-002: ["tests/test_greet.py::test_rejects_empty_name", "command:lint"]\n', "", "AC-002: no tests mapped"),
        ('"command:lint"', '"command:typo"', "unknown validation command"),
        ("  - id: lint\n    type: check", "  - id: style\n    type: check", "declare a `lint` check"),
        ("unavailable_evidence: [{id: types", "unavailable_evidence: [{id: typing", "declare a `types` check"),
        (', reason: "the sample has no type checker"}', "}", "declare a `types` check"),
        ("  - id: lint\n    type: check\n", "  - id: lint\n    type: check\n    criteria: [AC-009]\n",
         "validation lint: unknown criterion AC-009"),
        ("  - id: lint\n    type: check\n", "  - id: lint\n    type: check\n    group: \"\"\n",
         "validation lint: group must be a non-empty name"),
        ("  - id: lint\n    type: check\n", "  - id: lint\n    type: check\n    group: [py]\n",
         "validation lint: group must be a non-empty name"),
        ("docs:\n  - {target", "documents:\n  - {target", "docs: declare"),
        ("story: S1, change", "story: S7, change", "needs a target and an owner story"),
    ],
)
def test_plan_structure_errors(project, old, new, error):
    write(project, "acceptance-criteria.md", CRITERIA)
    assert old in PLAN
    write(project, "plan.md", PLAN.replace(old, new))
    assert any(error in item for item in check(project, "plan", expect=1)["errors"])


def test_plan_accepts_named_validation_groups(project):
    write(project, "acceptance-criteria.md", CRITERIA)
    write(project, "plan.md", PLAN.replace("    type: test\n", "    type: test\n    group: py\n")
          .replace("    type: check\n", "    type: check\n    group: lint\n"))
    assert check(project, "plan")["errors"] == []


def test_plan_complexity_exception_and_estimate_warning(project):
    write(project, "acceptance-criteria.md", CRITERIA)
    write(
        project,
        "plan.md",
        PLAN.replace(
            "complexity: 1, estimate_loc: 6, criteria: [AC-002]",
            "complexity: 8, complexity_exception: one migration, estimate_loc: 9, criteria: [AC-002]",
        ),
    )
    result = check(project, "plan")
    assert result["errors"] == [] and result["warnings"] == ["story estimates sum to 15, plan estimate is 12"]
    (project / EPIC_DIR / "plan.md").unlink()
    assert "does not exist" in check(project, "plan", expect=1)["error"]


@pytest.fixture
def audited(project: Path, fake: Path) -> Path:
    refine(project)
    worktree = implement(project)
    audit(worktree)
    return worktree


def test_gate2_blocks_on_changed_criteria_stale_review_and_uncovered_head(audited):
    assert check(audited, "gate2")["ready"]
    criteria = audited / "docs/epics/_implemented/DEMO-001-greeting/acceptance-criteria.md"
    criteria.write_text(criteria.read_text() + "\n")
    git(audited, "commit", "-q", "-am", "criteria edit")
    problems = " | ".join(check(audited, "gate2", expect=1)["problems"])
    assert "acceptance criteria are changed" in problems and "changed after the last audit review" in problems
    assert "verification does not cover" in problems


def test_gate2_lists_each_accepted_miss_and_a_late_one_needs_new_verification(audited):
    assert "missed and accepted" not in check(audited, "gate2")["summary"]
    check(audited, "accept-miss", "--criterion", "AC-002", "--measured", "3.8 in 100 against at most 3",
          "--approver", "Test user", "--reason", "Accept the miss")
    result = check(audited, "gate2", expect=1)
    assert ("### Criteria missed and accepted\n\n- AC-002: 3.8 in 100 against at most 3 (accepted by Test user on "
            in result["summary"]) and '"Accept the miss")' in result["summary"]
    assert "verification does not cover" in " | ".join(result["problems"])


def test_merge_refuses_moved_branch_dirty_main_and_the_main_checkout(audited, project):
    head = git(audited, "rev-parse", "HEAD")
    assert "not the approved" in check(audited, "merge", "--commit", "0" * 40, "--approver", "u", expect=1)["error"]
    assert "from the epic worktree" in check(project, "merge", "--commit", head, "--approver", "u", expect=1)["error"]
    (project / "pytest.ini").write_text("[pytest]\n")
    assert "uncommitted changes" in check(audited, "merge", "--commit", head, "--approver", "u", expect=1)["error"]
    git(project, "checkout", "-q", "pytest.ini")


def test_merge_conflict_is_aborted(audited, project):
    (project / "src").mkdir()
    (project / "src" / "greet.py").write_text("conflicting = True\n")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "main moved")
    head = git(audited, "rev-parse", "HEAD")
    assert (
        "merge failed and was aborted"
        in check(audited, "merge", "--commit", head, "--approver", "u", expect=1)["error"]
    )
    assert git(project, "status", "--porcelain") == ""


def test_merge_refuses_when_gate2_fails(audited):
    (audited / "src" / "extra.py").write_text("x = 1\n")
    git(audited, "add", "-A")
    git(audited, "commit", "-q", "-m", "unreviewed")
    head = git(audited, "rev-parse", "HEAD")
    assert "Gate 2 checks fail" in check(audited, "merge", "--commit", head, "--approver", "u", expect=1)["error"]


def audit_review(worktree: Path, *extra: str) -> dict:
    return scope(
        "scope_launch.py",
        "review",
        "--host",
        "claude",
        "--workflow",
        "audit",
        "--mission",
        "full",
        "--epic",
        EPIC,
        *extra,
        cwd=worktree,
    )


def test_waiver_names_each_missing_review_and_is_never_a_pass(project, fake, monkeypatch):
    refine(project)
    worktree = implement(project)
    monkeypatch.setenv("FAKE_UNAVAILABLE", "claude,codex")
    monkeypatch.setenv("FAKE_AUDIT_FINDER", "nobody")
    audit_review(worktree)
    assert "audit incomplete" in " ".join(check(worktree, "gate2", expect=1)["problems"])
    scope("scope_reviewers.py", "epic", "--epic", EPIC, "--workflow", "audit", "--replace", "claude", "opencode",
          "moonshot/kimi-v3", "xhigh", "--requested", "Test user: replace claude with kimi", cwd=worktree)
    audit_review(worktree, "--reviewers", "kimi-v3")
    wrong = check(worktree, "waive", "--missing", "gemini", "--approver", "u", "--reason", "r", expect=1)
    assert "not a missing review" in wrong["error"]
    check(worktree, "waive", "--missing", "codex", "--approver", "Test user", "--reason", "providers down")
    gate = check(worktree, "gate2")
    assert gate["ready"] and "Verdict: INCOMPLETE (waiver: missing: codex" in gate["summary"]
    assert "- Reviewers who ran: kimi-v3 (moonshot/kimi-v3/xhigh)" in gate["summary"]
    assert "- Single reviewer: only one reviewer audited this epic" in gate["summary"]
    monkeypatch.setenv("FAKE_UNAVAILABLE", "")
    audit_review(worktree, "--reviewers", "codex")
    assert (
        "nothing to waive"
        in check(worktree, "waive", "--missing", "codex", "--approver", "u", "--reason", "r", expect=1)["error"]
    )


def test_one_waiver_does_not_cover_an_audit_with_no_completed_review(project, fake, monkeypatch):
    refine(project)
    worktree = implement(project)
    monkeypatch.setenv("FAKE_UNAVAILABLE", "claude,codex,opencode")
    audit_review(worktree)
    check(worktree, "waive", "--missing", "codex", "--approver", "u", "--reason", "r")
    problems = " ".join(check(worktree, "gate2", expect=1)["problems"])
    assert "audit incomplete: completed [], missing ['claude']" in problems


def test_a_failed_review_of_new_code_does_not_make_the_audit_fresh(audited, fake, monkeypatch):
    (audited / "src" / "extra.py").write_text("x = 1\n")
    git(audited, "add", "-A")
    git(audited, "commit", "-q", "-m", "unreviewed")
    scope("scope_verify.py", "run", "--epic", EPIC, "--milestone", "remediation", cwd=audited)
    monkeypatch.setenv("FAKE_FAIL", "claude,codex,opencode")
    audit_review(audited)
    status = scope("scope_review.py", "status", "--epic", EPIC, "--workflow", "audit", cwd=audited)
    assert not status["complete"] and not status["fresh"] and not status["settled"]
    assert status["missing_reviews"] == ["claude", "codex"]
    assert "changed after the last audit review" in " ".join(check(audited, "gate2", expect=1)["problems"])


def test_a_partial_rerun_on_new_code_is_not_complete(audited, fake):
    (audited / "src" / "extra.py").write_text("x = 1\n")
    git(audited, "add", "-A")
    git(audited, "commit", "-q", "-m", "unreviewed")
    status = audit_review(audited, "--reviewers", "claude")["summary"]
    assert status["reviewers_completed"] == ["claude"] and status["missing_reviews"] == ["codex"]
    assert not status["complete"]


def test_gate2_blocks_while_audit_findings_are_open(project, fake):
    refine(project)
    worktree = implement(project)
    scope(
        "scope_launch.py",
        "review",
        "--host",
        "claude",
        "--workflow",
        "audit",
        "--mission",
        "full",
        "--epic",
        EPIC,
        cwd=worktree,
    )
    assert "audit findings still open" in " ".join(check(worktree, "gate2", expect=1)["problems"])
