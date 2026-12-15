"""The verification runner: JUnit counts, criterion checks, evidence coverage, and size."""

from __future__ import annotations

from pathlib import Path

import psutil
import yaml

from conftest import EPIC, EPIC_DIR, git, scope
import scope_verify

TEST = "from greet import greet\n\n\ndef test_greets_by_name():\n    assert greet('Ada') == 'Hello, Ada!'\n"
SOURCE = 'def greet(name):\n    if not name:\n        raise ValueError("empty")\n    return f"Hello, {name}!"\n'


def build(root: Path, test: str = TEST, source: str = SOURCE, commit: bool = True) -> None:
    (root / "src").mkdir(exist_ok=True)
    (root / "tests").mkdir(exist_ok=True)
    (root / "src" / "greet.py").write_text(source)
    (root / "tests" / "test_greet.py").write_text(test)
    if commit:
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "feat: greet")


def set_plan(root: Path, old: str, new: str) -> None:
    plan = root / EPIC_DIR / "plan.md"
    plan.write_text(plan.read_text().replace(old, new))


def run(root: Path, milestone: str = "final", expect: int = 0) -> dict:
    return scope("scope_verify.py", "run", "--epic", EPIC, "--milestone", milestone, cwd=root, expect=expect)


def test_code_lines_exclude_comments_docstrings_and_blank_lines(tmp_path):
    python = '"""Module doc."""\n\n# comment\nimport os  # trailing\n\n\ndef f():\n    """Doc."""\n    return os.sep\n'
    assert scope_verify.code_line_numbers(python, "m.py") == {4, 7, 9}
    assert scope_verify.code_line_numbers("// c\nconst a = 1;\n/* b\n c */\n", "m.js") == {2}
    assert scope_verify.code_line_numbers("one\n\ntwo\n", "notes.unknownext") == {1, 3}
    (tmp_path / "m.py").write_text(python)
    assert scope("scope_verify.py", "lines", str(tmp_path / "m.py"), cwd=tmp_path) == {str(tmp_path / "m.py"): 3}


def test_junit_cases_and_criterion_matching(tmp_path):
    xml = tmp_path / "r.xml"
    xml.write_text(
        "<testsuites><testsuite>"
        '<testcase classname="tests.test_a" name="test_ok"/>'
        '<testcase classname="tests.test_a" name="test_ok_more"><failure/></testcase>'
        '<testcase classname="tests.test_a" name="test_param[x]"/><testcase classname="tests.test_a" name="test_param[y]">'
        '<skipped message="needs db"/></testcase>'
        '<testcase classname="tests.test_a.TestK" name="test_m"><error/></testcase>'
        '<testcase classname="t" name="test_skip"><skipped/></testcase>'
        "</testsuite></testsuites>"
    )
    cases = scope_verify.junit_cases(xml)
    assert [case["status"] for case in cases] == ["passed", "failed", "passed", "skipped", "error", "skipped"]
    status = lambda refs, codes=None: scope_verify.criterion_status(refs, cases, codes or {})  # noqa: E731
    assert status(["tests/test_a.py::test_ok"]) == "passed"
    assert status(["tests/test_a.py::test_param"]) == "skipped"
    assert status(["tests/test_a.py::TestK::test_m"]) == "failed"
    assert status(["tests/test_a.py::test_absent"]) == "missing"
    assert status([]) == "missing"
    assert status(["command:lint"], {"lint": 0}) == "passed_by_exit_code"
    assert status(["command:lint"], {"lint": 2}) == "failed"
    assert status(["command:other"], {"lint": 0}) == "missing"
    go = tmp_path / "go.xml"
    go.write_text('<testsuite><testcase classname="example.com/p" name="TestGreet"/></testsuite>')
    assert scope_verify.criterion_status(["example.com/p.TestGreet"], scope_verify.junit_cases(go), {}) == "passed"


def test_final_run_records_counts_and_commits_the_record(planned, fake):
    build(
        planned,
        TEST + "\n\ndef test_rejects_empty_name():\n    import pytest\n\n    with pytest.raises(ValueError):"
        "\n        greet('')\n",
    )
    record = run(planned)
    assert record["outcome"] == "passed" and record["commands"][0]["counts"]["passed"] == 2
    assert git(planned, "log", "-1", "--format=%s") == f"verify({EPIC}): final verification record"
    assert scope("scope_verify.py", "covers", "--epic", EPIC, cwd=planned)["covered"]
    (planned / EPIC_DIR / "review.md").write_text("# review\n")
    git(planned, "add", "-A")
    git(planned, "commit", "-q", "-m", "review: evidence only")
    assert scope("scope_verify.py", "covers", "--epic", EPIC, cwd=planned)["covered"]
    (planned / "src" / "other.py").write_text("x = 1\n")
    git(planned, "add", "-A")
    git(planned, "commit", "-q", "-m", "feat: unreviewed change")
    uncovered = scope("scope_verify.py", "covers", "--epic", EPIC, cwd=planned, expect=1)
    assert "src/other.py" in uncovered["reason"]


def test_failures_missing_tests_and_unexplained_skips_fail_the_run(planned, fake):
    build(
        planned,
        TEST + "\n\ndef test_bad():\n    assert False\n\n\nimport pytest\n\n\n"
        "@pytest.mark.skip\ndef test_skipped():\n    pass\n",
    )
    record = run(planned, expect=1)
    problems = " | ".join(record["problems"])
    assert "1 failed" in problems and "AC-002: mapped tests missing" in problems
    assert record["acceptance"]["AC-001"] == "passed"
    assert yaml.safe_load((planned / EPIC_DIR / "verification.yaml").read_text())["runs"][-1]["outcome"] == "failed"
    assert "latest run failed" in scope("scope_verify.py", "covers", "--epic", EPIC, cwd=planned, expect=1)["reason"]


def accept_miss(root: Path, criterion: str = "AC-002", expect: int = 0) -> dict:
    return scope("scope_check.py", "accept-miss", "--epic", EPIC, "--criterion", criterion, "--measured",
                 "empty names raise ValueError", "--approver", "Test user", "--reason", "Accept the miss",
                 cwd=root, expect=expect)


def test_an_accepted_miss_passes_only_as_an_expected_failure_and_a_renewed_gate_1_clears_it(planned, fake):
    bar = "\n\nimport pytest\n\n\n@pytest.mark.xfail(strict=True, reason='O-1')\ndef test_rejects_empty_name():\n"
    build(planned, TEST + bar + "    assert greet('') == ''\n")
    assert "AC-002: mapped tests skipped" in run(planned, expect=1)["problems"]
    assert accept_miss(planned)["accepted_miss"]["reason"] == "Accept the miss"
    assert git(planned, "log", "-1", "--format=%s") == f"implement({EPIC}): the user accepts the AC-002 miss"
    record = run(planned)
    assert record["outcome"] == "passed" and record["acceptance"]["AC-002"] == "missed, accepted"
    build(planned, TEST + bar + "    assert True\n")  # the bar is met: strict xfail fails, so the record must go
    assert "1 failed" in " | ".join(run(planned, expect=1)["problems"])
    build(planned, TEST + bar + "    assert greet('') == ''\n")
    renewed = scope("scope_check.py", "approve", "--epic", EPIC, "--source", "Test user", cwd=planned)
    assert renewed["cleared_accepted_misses"] == ["AC-002"]
    assert "AC-002: mapped tests skipped" in run(planned, expect=1)["problems"]


def test_a_miss_is_accepted_only_for_a_known_criterion_under_the_current_approval(planned, fake):
    assert "AC-009 is not a criterion" in accept_miss(planned, "AC-009", expect=1)["error"]
    criteria = planned / EPIC_DIR / "acceptance-criteria.md"
    criteria.write_text(criteria.read_text() + "\n")
    assert "renew Gate 1 approval first" in accept_miss(planned, expect=1)["error"]


def test_milestone_runs_require_only_done_criteria(planned, fake):
    build(planned)
    set_plan(planned, "criteria: [AC-001], status: todo", "criteria: [AC-001], status: done")
    git(planned, "add", "-A")
    git(planned, "commit", "-q", "-m", "plan: S1 done")
    record = run(planned, milestone="M1")
    assert record["acceptance"] == {"AC-001": "passed", "AC-002": "pending (missing)"}
    assert (
        "not final or remediation"
        in scope("scope_verify.py", "covers", "--epic", EPIC, cwd=planned, expect=1)["reason"]
    )


def test_a_criterion_is_due_only_once_every_story_listing_it_is_done(planned, fake):
    build(planned)
    set_plan(planned, "criteria: [AC-001], status: todo", "criteria: [AC-001, AC-002], status: done")
    git(planned, "add", "-A")
    git(planned, "commit", "-q", "-m", "plan: S1 done, S2 still open")
    record = run(planned, milestone="M1")
    assert record["acceptance"] == {"AC-001": "passed", "AC-002": "pending (missing)"}
    set_plan(planned, "criteria: [AC-002], status: todo", "criteria: [AC-002], status: done")
    git(planned, "add", "-A")
    git(planned, "commit", "-q", "-m", "plan: S2 done")
    record = run(planned, milestone="M2", expect=1)
    assert "AC-002: mapped tests missing" in " | ".join(record["problems"])


def all_stories_done(root: Path) -> None:
    set_plan(root, "status: todo", "status: done")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "plan: all stories done")


def test_final_only_commands_and_their_criteria_wait_for_the_final_run(planned, fake):
    build(planned, TEST + "\n\ndef test_rejects_empty_name():\n    import pytest\n\n    with pytest.raises(ValueError):\n        greet(\"\")\n")
    set_plan(planned, "  - id: lint\n    type: check\n", "  - id: lint\n    type: check\n    final_only: true\n")
    all_stories_done(planned)
    record = run(planned, milestone="M2")
    assert record["commands"][1] == {"id": "lint", "command": record["commands"][1]["command"], "not_run": "final only"}
    assert record["acceptance"] == {"AC-001": "passed", "AC-002": "pending (missing)"}
    final = run(planned)
    assert final["acceptance"] == {"AC-001": "passed", "AC-002": "passed_by_exit_code"}
    assert "not_run" not in final["commands"][1]


def test_a_milestone_run_stops_at_the_first_failing_command(planned, fake):
    build(planned, TEST + "\n\ndef test_bad():\n    assert False\n")
    all_stories_done(planned)
    record = run(planned, milestone="M2", expect=1)
    assert record["commands"][1]["not_run"] == "an earlier command failed"
    assert record["acceptance"]["AC-002"] == "not run"
    assert not any(problem.startswith("AC-") for problem in record["problems"])
    final = run(planned, expect=1)
    assert "not_run" not in final["commands"][1] and "AC-002: mapped tests missing" in final["problems"]


def test_consecutive_grouped_entries_form_one_block_and_others_run_alone():
    entries = [{"id": "u"}, {"id": "a1", "group": "a"}, {"id": "b1", "group": "b"}, {"id": "a2", "group": "a"},
               {"id": "l"}, {"id": "c1", "group": "c"}]
    assert [[entry["id"] for entry in block] for block in scope_verify._blocks(entries)] == [
        ["u"], ["a1", "b1", "a2"], ["l"], ["c1"]]
    assert scope_verify._blocks([{"id": "u"}, {"id": "l"}]) == [[{"id": "u"}], [{"id": "l"}]]


def marker_command(marks: Path, name: str, *, waits_for: tuple[str, ...] = (), exit_code: int = 0) -> str:
    """Touch `<name>.started`, wait up to 10 s for each named marker, touch `<name>.done`, exit."""
    waits = "".join(f"i=0; until [ -f {marks}/{other} ]; do i=$((i+1)); [ $i -gt 100 ] && exit 9; sleep 0.1; done; "
                    for other in waits_for)
    return f"touch {marks}/{name}.started; {waits}touch {marks}/{name}.done; exit {exit_code}"


def grouped_plan(planned: Path, entries: str) -> None:
    """Insert grouped check commands between the sample's `unit` and `lint` commands and commit."""
    set_plan(planned, "  - id: lint\n    type: check\n", entries + "  - id: lint\n    type: check\n")
    git(planned, "add", "-A")
    git(planned, "commit", "-q", "-m", "plan: grouped validation")


def entry(name: str, group: str, command: str) -> str:
    return f"  - id: {name}\n    type: check\n    group: {group}\n    command: \"{command}\"\n"


def test_groups_run_concurrently_in_order_and_keep_one_record_each_in_plan_order(planned, fake, tmp_path):
    build(planned, TEST + "\n\ndef test_rejects_empty_name():\n    import pytest\n\n    with pytest.raises(ValueError):\n        greet(\"\")\n")
    marks = tmp_path / "marks"
    marks.mkdir()
    # a1 and b1 each wait for the other to start: both pass only when the groups run at the same time.
    # a2 runs after a1 in its group; lint, after the block, starts only once every group finished.
    set_plan(planned, "py_compile src/greet.py",
             f"py_compile src/greet.py && test -f {marks}/a2.done && test -f {marks}/b1.done")
    grouped_plan(planned, entry("a1", "a", marker_command(marks, "a1", waits_for=("b1.started",)))
                 + entry("b1", "b", marker_command(marks, "b1", waits_for=("a1.started",)))
                 + entry("a2", "a", marker_command(marks, "a2", waits_for=("a1.done",))))
    record = run(planned)
    assert record["outcome"] == "passed", record["problems"]
    assert [row["id"] for row in record["commands"]] == ["unit", "a1", "b1", "a2", "lint"]
    assert all(row["exit_code"] == 0 for row in record["commands"])
    logs = planned / record["logs"]
    assert all((logs / f"{name}.log").is_file() and (logs / f"{name}.err.log").is_file()
               for name in ("unit", "a1", "b1", "a2", "lint"))
    assert (logs / "unit.xml").is_file()
    saved = yaml.safe_load((planned / EPIC_DIR / "verification.yaml").read_text())["runs"][-1]
    assert [row["id"] for row in saved["commands"]] == ["unit", "a1", "b1", "a2", "lint"]


def test_a_failure_in_one_group_stops_entries_not_yet_started_at_a_milestone(planned, fake, tmp_path):
    build(planned, TEST + "\n\ndef test_rejects_empty_name():\n    import pytest\n\n    with pytest.raises(ValueError):\n        greet(\"\")\n")
    marks = tmp_path / "marks"
    marks.mkdir()
    # a1 fails once b1 is running; b1, already running, finishes; a2 and lint have not started and stop.
    grouped_plan(planned, entry("a1", "a", marker_command(marks, "a1", waits_for=("b1.started",), exit_code=3))
                 + entry("b1", "b", marker_command(marks, "b1", waits_for=("a1.done",)))
                 + entry("a2", "a", marker_command(marks, "a2")))
    all_stories_done(planned)
    record = run(planned, milestone="M2", expect=1)
    rows = {row["id"]: row for row in record["commands"]}
    assert [row["id"] for row in record["commands"]] == ["unit", "a1", "b1", "a2", "lint"]
    assert rows["a1"]["exit_code"] == 3 and rows["b1"]["exit_code"] == 0
    assert rows["a2"]["not_run"] == rows["lint"]["not_run"] == "an earlier command failed"
    assert not (marks / "a2.started").exists()
    assert record["problems"] == ["a1: exit code 3"] and record["acceptance"]["AC-002"] == "not run"
    for name in ("a1", "b1"):
        (marks / f"{name}.started").unlink()
        (marks / f"{name}.done").unlink()
    final = run(planned, expect=1)  # final runs run every command
    assert all("not_run" not in row for row in final["commands"]) and (marks / "a2.done").is_file()


def test_missing_junit_gaps_and_dirty_trees(planned, fake):
    build(planned)
    set_plan(planned, "--junitxml={junit}", "--junitxml={junit}; rm -f {junit}")
    git(planned, "add", "-A")
    git(planned, "commit", "-q", "-m", "plan: broken reporter")
    assert any("JUnit output missing" in p for p in run(planned, expect=1)["problems"])
    set_plan(planned, " --junitxml={junit}; rm -f {junit}", "")
    assert "commit every change" in run(planned, expect=1)["error"]
    git(planned, "add", "-A")
    git(planned, "commit", "-q", "-m", "plan: no reporter")
    assert run(planned, expect=1)["commands"][0]["gap"] == "no JUnit output; exit code only"


def test_run_needs_validation_commands(planned, fake):
    set_plan(planned, "validation:", "no_validation:")
    git(planned, "add", "-A")
    git(planned, "commit", "-q", "-m", "plan: none")
    assert "declares no validation" in run(planned, expect=1)["error"]


def test_commands_time_out_and_their_children_are_stopped(tmp_path):
    command = f"sleep 30 & echo $! > {tmp_path}/child.pid; wait"
    row, _, problems = scope_verify._run_command(tmp_path, {"id": "slow", "command": command}, tmp_path, timeout=0.5)
    assert row["exit_code"] is None and problems == ["slow: timed out after 0.5s"]
    assert (
        not psutil.pid_exists(int((tmp_path / "child.pid").read_text()))
        or psutil.Process(int((tmp_path / "child.pid").read_text())).status() == psutil.STATUS_ZOMBIE
    )


def test_a_stale_report_is_never_reused(tmp_path):
    writer = {
        "id": "unit",
        "command": 'printf \'<testsuite><testcase classname="t" name="ok"/></testsuite>\' > {junit}',
    }
    assert scope_verify._run_command(tmp_path, writer, tmp_path, timeout=10)[2] == []
    silent = {"id": "unit", "command": "true # {junit}"}
    assert "JUnit output missing" in scope_verify._run_command(tmp_path, silent, tmp_path, timeout=10)[2][0]


def test_duplicate_validation_ids_are_refused_by_the_runner(planned, fake):
    set_plan(planned, "  - id: lint\n", "  - id: unit\n")
    git(planned, "add", "-A")
    git(planned, "commit", "-q", "-m", "plan: duplicate ids")
    assert "validation ids must be unique" in run(planned, expect=1)["error"]


def worktree_with_code(planned: Path, source: str) -> Path:
    git(planned, "add", "-A")
    git(planned, "commit", "-q", "-m", "plan")
    worktree = planned / "wip" / EPIC
    git(planned, "worktree", "add", "-q", "-b", f"epic/{EPIC}", str(worktree))
    build(worktree, source=source)
    return worktree


def test_size_counts_added_code_lines_against_done_stories(planned, fake):
    source = "".join(f"def f{i}(value):\n    return value + {i}\n\n\n" for i in range(10))
    worktree = worktree_with_code(planned, source)
    set_plan(worktree, "criteria: [AC-001], status: todo", "criteria: [AC-001], status: done")
    (worktree / "README.md").write_text("outside the planned paths\n")
    git(worktree, "add", "-A")
    git(worktree, "commit", "-q", "-m", "S1 done")
    size = scope("scope_verify.py", "size", "--epic", EPIC, cwd=worktree)
    assert (size["actual_loc"], size["planned_loc"], size["over"]) == (20, 6, True)
    assert size["new_modules"] == 1 and size["scope_warnings"] == ["README.md"]
    set_plan(worktree, "test_paths: [tests/]", "test_paths: [tests/]\nexpected_paths: [README.md]")
    git(worktree, "commit", "-q", "-am", "README.md is an expected change")
    size = scope("scope_verify.py", "size", "--epic", EPIC, cwd=worktree)
    assert size["scope_warnings"] == [] and size["actual_loc"] == 20


def test_accepted_growth_rebaselines_the_size_check(planned, fake):
    worktree = worktree_with_code(planned, "".join(f"def f{i}():\n    return {i}\n\n\n" for i in range(10)))
    set_plan(worktree, "criteria: [AC-001], status: todo", "criteria: [AC-001], status: done")
    git(worktree, "add", "-A")
    git(worktree, "commit", "-q", "-m", "S1 done")
    scope(
        "scope_launch.py",
        "review",
        "--host",
        "claude",
        "--workflow",
        "implement",
        "--mission",
        "check",
        "--epic",
        EPIC,
        "--context",
        "S1 grew",
        "--size",
        cwd=worktree,
    )
    assert scope("scope_verify.py", "size", "--epic", EPIC, cwd=worktree)["accepted_baseline"] == [20, 6]
    greet = worktree / "src" / "greet.py"
    greet.write_text(greet.read_text() + "\n\ndef g():\n    return 1\n")
    git(worktree, "commit", "-q", "-am", "code without a finished story")
    assert scope("scope_verify.py", "size", "--epic", EPIC, cwd=worktree)["over"]
    set_plan(worktree, "criteria: [AC-002], status: todo", "criteria: [AC-002], status: done")
    greet.write_text(greet.read_text() + "\n\ndef h():\n    return 2\n")
    git(worktree, "add", "-A")
    git(worktree, "commit", "-q", "-m", "S2 done")
    size = scope("scope_verify.py", "size", "--epic", EPIC, cwd=worktree)
    assert (size["actual_loc"], size["planned_loc"], size["over"]) == (24, 12, False)


def test_module_limits_are_reported(planned, fake, monkeypatch):
    big = "".join(f"value_{i} = {i}\n" for i in range(460))
    worktree = worktree_with_code(planned, big)
    module = scope("scope_verify.py", "size", "--epic", EPIC, cwd=worktree)["modules"][0]
    assert module["over_limit"] and module["over_target"] and not module["grew_over_limit"]
    git(worktree, "commit", "-q", "--allow-empty", "-m", "noop")
    git(planned, "merge", "-q", "--ff-only", f"epic/{EPIC}")
    (worktree / "src" / "greet.py").write_text(big + "extra = 1\n")
    git(worktree, "add", "-A")
    git(worktree, "commit", "-q", "-m", "grow")
    grown = scope("scope_verify.py", "size", "--epic", EPIC, cwd=worktree)["modules"][0]
    assert grown["grew_over_limit"] and not grown["over_limit"]


def test_coverage_without_runs(planned):
    assert scope_verify.coverage(planned, planned / EPIC_DIR)["reason"] == "no verification run recorded"


def test_a_missing_shell_is_a_problem(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    row, _, problems = scope_verify._run_command(tmp_path, {"id": "x", "command": "true"}, tmp_path, timeout=5)
    assert row["exit_code"] is None and problems[0].startswith("x: could not start sh")
