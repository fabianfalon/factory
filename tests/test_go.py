"""End-to-end tests of `factory go` with scripted agents (tests/fakes) and a fake gh. No tokens spent."""
from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
FACTORY = KIT / "bin" / "factory"
FAKES = KIT / "tests" / "fakes"


class GoBase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.project = self.tmp / "app"
        self.remote = self.tmp / "remote.git"
        self.gh_log = self.tmp / "gh.log"
        self.env = {
            **os.environ,
            "HOME": str(self.tmp / "home"),
            "PATH": f"{FAKES}:{os.environ['PATH']}",
            "FAKE_STATE": str(self.tmp / "fake-state"),
            "FAKE_GH_LOG": str(self.gh_log),
            "GIT_AUTHOR_NAME": "Dev", "GIT_AUTHOR_EMAIL": "dev@example.com",
            "GIT_COMMITTER_NAME": "Dev", "GIT_COMMITTER_EMAIL": "dev@example.com",
        }
        self.make_project()

    def run_cmd(self, *args: str, cwd: Path | None = None, **env: str) -> subprocess.CompletedProcess:
        return subprocess.run(args, cwd=cwd or self.project, capture_output=True, text=True, env={**self.env, **env})

    def git(self, *args: str, cwd: Path | None = None) -> str:
        return self.run_cmd("git", *args, cwd=cwd).stdout

    def factory(self, *args: str, **env: str) -> subprocess.CompletedProcess:
        return self.run_cmd(sys.executable, str(FACTORY), *args, **env)

    def make_project(self, with_setup: bool = True, **conf: str) -> None:
        subprocess.run(["git", "init", "-q", "--bare", str(self.remote)], check=True)
        self.project.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("remote", "add", "origin", str(self.remote))
        (self.project / "tests").mkdir()
        (self.project / "tests" / "__init__.py").write_text("")
        (self.project / "README.md").write_text("# app\n")
        if with_setup:
            self.factory("init", "--stacks", "python")
            settings = {
                "stacks": "",
                "check": "python3 -m unittest discover -s tests -t . -q",
                "test_files": "python3 -m unittest -q {files}",
                "runner_plan": "fake-plan",
                "runner_implement": "fake-implement",
                "runner_review": "fake-review",
                "runner_acceptance": "fake-accept",
                "runner_ticket": "fake-ticket",
                **conf,
            }
            text = (self.project / "factory.conf").read_text()
            for key, value in settings.items():
                lines = [l for l in text.splitlines() if not l.startswith(f"{key} =")]
                text = "\n".join(lines) + f"\n{key} = {value}\n"
            (self.project / "factory.conf").write_text(text)
            agent = f"{sys.executable} {FAKES / 'fake_agent.py'}"
            (self.project / ".factory" / "runners.conf").write_text(
                f"fake-plan = {agent} plan {{prompt_file}}\n"
                f"fake-implement = {agent} implement {{prompt_file}}\n"
                f"fake-review = {agent} review {{prompt_file}}\n"
                f"fake-accept = {agent} acceptance {{prompt_file}}\n"
                f"fake-ticket = {agent} ticket {{prompt_file}}\n"
            )
            self.factory("sync")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "chore: initial setup")
        self.git("push", "-q", "origin", "main")
        self.git("switch", "-q", "-c", "dev")
        self.git("push", "-q", "origin", "dev")

    def state(self, name: str) -> dict:
        return json.loads((self.project / ".factory/runs" / name / "state.json").read_text())


class Go(GoBase):

    def test_happy_path_opens_a_pr_into_dev_and_never_merges(self) -> None:
        result = self.factory("go", "calculator", "--prompt", "Add a calculator with add and multiply.")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        state = self.state("calculator")
        self.assertEqual(state["status"], "pr-open")
        self.assertEqual(state["pr_url"], "https://github.com/example/app/pull/7")
        self.assertIn("passed", state["checks"]["red"])
        self.assertEqual(state["review"]["verdict"], "PASS")
        self.assertEqual(state["board_notes"], ["calc.py holds the arithmetic helpers"] * 2)

        log = self.git("log", "--format=%s%n%b", "origin/feat/calculator")
        self.assertNotIn("delivery plan", log)  # the plan stays out of the repository by default
        self.assertNotIn("plan.md", self.git("ls-tree", "-r", "--name-only", "origin/feat/calculator"))
        self.assertIn("feat(calc): implement add", log)
        self.assertIn("feat(calc): implement multiply", log)
        self.assertNotRegex(log, "(?i)co-authored-by|generated with")

        gh = self.gh_log.read_text()
        self.assertIn("pr create --base dev --head feat/calculator", gh)
        # Two feat commits: the first one names the PR, not a cut-off copy of the task.
        self.assertIn("--title feat(calc): implement add --body-file", gh)
        self.assertIn("pr comment", gh)
        self.assertNotIn("merge", gh)
        body = (self.project / ".factory/runs/calculator/pr-body.md").read_text()
        self.assertIn("## How it was verified", body)
        self.assertIn("red", body)
        self.assertEqual(self.git("rev-parse", "origin/dev"), self.git("rev-parse", "dev"))

        events = (self.project / ".factory/runs/calculator/events.jsonl").read_text().splitlines()
        stages = [json.loads(e)["stage"] for e in events]
        for stage in ("plan", "gate", "red-check", "review-1"):
            self.assertIn(stage, stages)
        self.assertIn("calculator", self.factory("status").stdout)
        detail = self.factory("status", "calculator").stdout
        self.assertIn("calculator: ", detail)
        self.assertIn("run dir", detail)

    def test_high_risk_plan_waits_for_approval(self) -> None:
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.", FAKE_RISK="high")
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertEqual(self.state("calculator")["status"], "plan-review")
        self.assertFalse(self.gh_log.exists())
        approved = self.factory("approve", "calculator", "--run")
        self.assertEqual(approved.returncode, 0, approved.stdout)
        self.assertEqual(self.state("calculator")["status"], "pr-open")

    def test_vacuous_tests_go_back_to_the_implementer(self) -> None:
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.", FAKE_IMPL="vacuous")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("Red check failed", result.stdout + (self.project / ".factory/runs/calculator/events.jsonl").read_text()
                      + "".join(p.read_text() for p in (self.project / ".factory/runs/calculator").glob("*.prompt.md")))
        self.assertEqual(self.state("calculator")["status"], "pr-open")

    def test_failing_checks_become_feedback(self) -> None:
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.", FAKE_IMPL="broken")
        self.assertEqual(result.returncode, 0, result.stdout)
        prompts = sorted((self.project / ".factory/runs/calculator").glob("*implement*.prompt.md"))
        self.assertIn("failed. Fix the cause", prompts[1].read_text())
        self.assertIn("Phase 1: add again", prompts[1].read_text())
        self.assertEqual(self.state("calculator")["attempts"]["Phase 1: add"], 2)

    def test_uncommitted_work_is_sent_back(self) -> None:
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.", FAKE_IMPL="dirty")
        self.assertEqual(result.returncode, 0, result.stdout)
        prompts = sorted((self.project / ".factory/runs/calculator").glob("*implement*.prompt.md"))
        self.assertIn("uncommitted changes", prompts[1].read_text())

    def test_review_fail_then_pass(self) -> None:
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.", FAKE_VERDICTS="FAIL,PASS")
        self.assertEqual(result.returncode, 0, result.stdout)
        state = self.state("calculator")
        self.assertEqual(state["review_cycles"], 2)
        self.assertNotIn("needs_human", state)

    def test_review_never_passing_opens_the_pr_for_a_human(self) -> None:
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.", FAKE_VERDICTS="FAIL")
        self.assertEqual(result.returncode, 0, result.stdout)
        body = (self.project / ".factory/runs/calculator/pr-body.md").read_text()
        self.assertIn("Needs a human", body)

    def test_blocked_implementer_waits_for_a_human(self) -> None:
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.", FAKE_IMPL="blocked")
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertEqual(self.state("calculator")["status"], "needs-human")
        resumed = self.factory("go", "calculator")
        self.assertEqual(resumed.returncode, 0, resumed.stdout)
        self.assertEqual(self.state("calculator")["status"], "pr-open")

    def test_pr_off_leaves_the_branch_local(self) -> None:
        (self.project / "factory.conf").write_text((self.project / "factory.conf").read_text() + "\npr = off\n")
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.state("calculator")["status"], "done")
        self.assertFalse(self.gh_log.exists())
        self.assertEqual(self.git("ls-remote", "origin", "feat/calculator"), "")

    def test_clean_removes_the_worktree_and_keeps_the_branch(self) -> None:
        self.factory("go", "calculator", "--prompt", "Add a calculator.")
        self.factory("clean", "calculator")
        self.assertFalse((self.project / ".factory/worktrees/calculator").exists())
        self.assertIn("feat/calculator", self.git("branch", "--list", "feat/calculator"))


CRITERIA = "Add a calculator.\n\nAcceptance criteria:\n- add(2, 3) is 5\n- mul(0, 5) is 0\n"


class Confidence(GoBase):
    """Phase 4: budgets, sealed acceptance, regression, delivery records, trust and automerge."""

    def conf(self, **values: str) -> None:
        path = self.project / "factory.conf"
        text = path.read_text()
        for key, value in values.items():
            text = "\n".join(l for l in text.splitlines() if not l.startswith(f"{key} =")) + f"\n{key} = {value}\n"
        path.write_text(text)

    def prompts(self, name: str, kind: str = "implement") -> str:
        return "".join(p.read_text() for p in sorted((self.project / ".factory/runs" / name).glob(f"*{kind}*.prompt.md")))

    def earn_trust(self) -> None:
        old = self.project / ".factory/runs/old"
        old.mkdir(parents=True)
        (old / "record.json").write_text(json.dumps({"project": "app", "feature": "old", "status": "merged",
                                                     "first_pass": True, "finished": "2026-01-01T00:00:00"}))
        self.conf(automerge="dev", trust_min_deliveries="1")

    # ------------------------------------------------------------ sealed acceptance

    def test_sealed_acceptance_reports_symptoms_and_never_shows_the_tests(self) -> None:
        result = self.factory("go", "calculator", "--prompt", CRITERIA, FAKE_MUL_BUG="1")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        state = self.state("calculator")
        self.assertEqual(state["acceptance"]["status"], "sealed")
        self.assertIn("passed: sealed suite", state["checks"]["acceptance"])
        prompts = self.prompts("calculator")
        self.assertIn("# Interface contract", prompts)
        self.assertIn("calc.mul(a: int, b: int)", prompts)
        self.assertIn("SYMPTOM: mul(0, 5) should be 0", prompts)
        self.assertNotIn("test_mul_by_zero", prompts)
        self.assertNotIn("acceptance_calculator", self.git("ls-tree", "-r", "--name-only", "origin/feat/calculator"))
        store = self.tmp / "home/.factory/acceptance"
        self.assertTrue(list(store.rglob("test_acceptance.py")))
        record = json.loads((self.project / ".factory/runs/calculator/record.json").read_text())
        self.assertFalse(record["acceptance_first_try"])
        self.assertFalse(record["first_pass"])
        self.assertIn("test_mul_by_zero", self.factory("acceptance", "show", "calculator").stdout)

    def test_vacuous_acceptance_is_discarded(self) -> None:
        result = self.factory("go", "calculator", "--prompt", CRITERIA, FAKE_ACCEPT="vacuous")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("discarded", self.state("calculator")["checks"]["acceptance"])
        self.assertNotIn("Interface contract", self.prompts("calculator"))

    def test_a_task_without_criteria_skips_acceptance(self) -> None:
        self.factory("go", "calculator", "--prompt", "Add a calculator.")
        self.assertIn("no acceptance criteria", self.state("calculator")["checks"]["acceptance"])
        self.assertFalse((self.project / ".factory/runs/calculator/01-acceptance.prompt.md").exists())

    def test_a_high_risk_plan_gets_a_sealed_suite_without_criteria(self) -> None:
        self.factory("go", "calculator", "--prompt", "Add a calculator.", FAKE_RISK="high")
        self.assertEqual(self.state("calculator")["status"], "plan-review")
        result = self.factory("approve", "calculator", "--run")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.state("calculator")["acceptance"]["status"], "sealed")
        self.assertIn("passed: sealed suite", self.state("calculator")["checks"]["acceptance"])

    def test_merged_suites_guard_later_features(self) -> None:
        self.assertEqual(self.factory("go", "calculator", "--prompt", CRITERIA).returncode, 0)
        self.git("merge", "-q", "--no-edit", "origin/feat/calculator")
        self.git("push", "-q", "origin", "dev")
        result = self.factory("go", "subtract", "--prompt", "Add subtraction.", FAKE_FEATURE="sub")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("breaks the delivered behavior of `calculator`", self.prompts("subtract"))
        self.assertIn("SYMPTOM: mul(0, 5) should be 0", self.prompts("subtract"))
        self.assertIn("calculator", self.state("subtract")["checks"]["regression"])

    def test_dropping_a_sealed_suite(self) -> None:
        self.factory("go", "calculator", "--prompt", CRITERIA)
        self.factory("acceptance", "drop", "calculator")
        self.assertEqual(self.state("calculator")["acceptance"]["status"], "dropped")
        self.assertFalse(list((self.tmp / "home/.factory/acceptance").rglob("*.py")))

    # ------------------------------------------------------------ budgets

    def test_feature_budget_stops_before_calling_an_agent_and_resumes(self) -> None:
        self.conf(max_feature_minutes="0")
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.")
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertEqual(self.state("calculator")["status"], "over-budget")
        self.assertIn("max_feature_minutes", result.stdout)
        self.assertFalse(list((self.project / ".factory/runs/calculator").glob("*.prompt.md")))
        self.conf(max_feature_minutes="90")
        resumed = self.factory("go", "calculator")
        self.assertEqual(resumed.returncode, 0, resumed.stdout)
        self.assertEqual(self.state("calculator")["status"], "pr-open")

    def test_daily_budget_counts_every_project(self) -> None:
        telemetry = self.tmp / "home/.factory/telemetry/events.jsonl"
        telemetry.parent.mkdir(parents=True)
        today = __import__("time").strftime("%Y-%m-%dT10:00:00")
        telemetry.write_text(json.dumps({"ts": today, "project": "other", "cost_usd": 5.0}) + "\n")
        self.conf(daily_cost_usd="4")
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.")
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("daily_cost_usd", result.stdout)

    # ------------------------------------------------------------ trust and automerge

    def test_trust_is_earned_by_deliveries_then_automerge_into_dev(self) -> None:
        self.conf(automerge="dev", trust_min_deliveries="1")
        self.assertEqual(self.factory("trust").returncode, 1)
        first = self.factory("go", "calculator", "--prompt", "Add a calculator.")
        self.assertEqual(self.state("calculator")["status"], "pr-open")
        self.assertIn("trust not earned", first.stdout)
        self.assertNotIn("pr merge", self.gh_log.read_text())
        self.assertEqual(self.factory("trust").returncode, 0)

        second = self.factory("go", "calculator-two", "--prompt", "Add a calculator again.")
        self.assertEqual(second.returncode, 0, second.stdout)
        self.assertEqual(self.state("calculator-two")["status"], "merged")
        gh = self.gh_log.read_text()
        self.assertIn("pr checks", gh)
        self.assertIn("pr merge", gh)
        self.assertFalse((self.project / ".factory/worktrees/calculator-two").exists())
        stats = self.factory("stats").stdout
        self.assertIn("first-pass rate        100%", stats)
        self.assertIn("2 deliveries", stats)

    def test_no_automerge_without_ci_checks(self) -> None:
        self.earn_trust()
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.", FAKE_GH_CI="none")
        self.assertEqual(self.state("calculator")["status"], "pr-open")
        self.assertIn("no CI checks", result.stdout)
        self.assertNotIn("pr merge", self.gh_log.read_text())

    def test_failing_ci_goes_back_to_the_implementer(self) -> None:
        self.earn_trust()
        self.factory("go", "calculator", "--prompt", "Add a calculator.", FAKE_GH_CI="fail")
        self.assertIn("CI failed on the pull request", self.prompts("calculator"))
        self.assertNotIn("pr merge", self.gh_log.read_text())

    def test_risky_paths_and_high_risk_block_automerge(self) -> None:
        self.earn_trust()
        self.conf(risky_paths="calc.py")
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.")
        self.assertIn("risky_paths: calc.py", result.stdout)
        self.factory("approve", "--help")
        high = self.factory("go", "calc-high", "--prompt", "Add a calculator.", FAKE_RISK="high")
        self.assertEqual(high.returncode, 2)
        self.factory("approve", "calc-high", "--run")
        self.assertIn("high risk", self.state("calc-high")["automerge"])
        self.assertNotIn("pr merge", self.gh_log.read_text())

    def test_never_merges_into_main(self) -> None:
        self.earn_trust()
        self.conf(integration_branch="")
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.")
        self.assertIn("never into the main branch", result.stdout)
        self.assertNotIn("pr merge", self.gh_log.read_text())


class Automation(Confidence):
    """Tickets, deterministic risk, plans outside the repository, polish and human decisions."""

    def test_a_ticket_becomes_a_delivery_with_its_branch_and_commit_suffix(self) -> None:
        result = self.factory("go", "--ticket", "DEMO-1")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        state = self.state("demo-1")
        self.assertEqual(state["branch"], "feat/DEMO-1-calculator")
        self.assertEqual(state["status"], "pr-open")
        self.assertTrue(state["task"].startswith("DEMO-1: add a calculator"))
        log = self.git("log", "--format=%s", "origin/feat/DEMO-1-calculator")
        self.assertIn("feat(calc): implement add [DEMO-1]", log)
        self.assertIn("sealed", state["acceptance"]["status"])  # the ticket's criteria get sealed tests
        self.assertIn("--head feat/DEMO-1-calculator", self.gh_log.read_text())

    def test_a_github_issue_needs_no_agent_to_read_it(self) -> None:
        result = self.factory("go", "--issue", "42")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        state = self.state("issue-42")
        self.assertEqual(state["branch"], "fix/42-add-a-calculator")
        self.assertIn("feat(calc): implement add (#42)", self.git("log", "--format=%s", "origin/fix/42-add-a-calculator"))
        self.assertNotIn("ticket", [json.loads(l)["stage"] for l in
                                    (self.project / ".factory/runs/issue-42/events.jsonl").read_text().splitlines()])

    def test_an_unclear_ticket_stops_before_any_code(self) -> None:
        result = self.factory("go", "--ticket", "DEMO-2", FAKE_TICKET="unclear")
        self.assertEqual(result.returncode, 2, result.stdout)
        state = self.state("demo-2")
        self.assertEqual(state["status"], "needs-human")
        self.assertIn("negative numbers", state["reason"])
        self.assertFalse((self.project / ".factory/worktrees/demo-2").exists())
        resumed = self.factory("go", "demo-2")
        self.assertEqual(resumed.returncode, 0, resumed.stdout)
        self.assertEqual(self.state("demo-2")["status"], "pr-open")

    def test_a_bad_ticket_key_is_refused(self) -> None:
        self.assertIn("expected a key", self.factory("go", "--ticket", "not a key").stderr)

    def test_risk_words_in_the_task_raise_the_risk(self) -> None:
        result = self.factory("go", "calculator", "--prompt", "Fix a security issue: check permissions in calc.")
        self.assertEqual(result.returncode, 2, result.stdout)
        state = self.state("calculator")
        self.assertEqual(state["status"], "plan-review")
        self.assertIn("security", state["risk_reason"])

    def test_the_factory_checks_the_plan_without_another_agent_call(self) -> None:
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.", FAKE_IMPL="nocheck")
        self.assertEqual(result.returncode, 0, result.stdout)
        state = self.state("calculator")
        self.assertEqual(state["attempts"]["Phase 1: add"], 1)
        self.assertEqual(state.get("feedback_count", 0), 0)
        self.assertNotIn("- [ ]", (self.project / ".factory/runs/calculator/plan.md").read_text())

    def test_the_plan_can_live_in_the_repository(self) -> None:
        self.conf(plan_in_repo="on")
        self.factory("go", "calculator", "--prompt", "Add a calculator.", FAKE_IMPL="nocheck")
        log = self.git("log", "--format=%s", "origin/feat/calculator")
        self.assertIn("docs(calculator): add delivery plan", log)
        self.assertIn("docs(calculator): close phase 1 in the plan", log)

    def test_should_fix_remarks_get_one_polish_round(self) -> None:
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.", FAKE_SHOULD_FIX="1")
        self.assertEqual(result.returncode, 0, result.stdout)
        state = self.state("calculator")
        self.assertEqual(state["review_cycles"], 2)
        self.assertIn("should-fix remarks", self.prompts("calculator"))
        record = json.loads((self.project / ".factory/runs/calculator/record.json").read_text())
        self.assertTrue(record["first_pass"])  # polishing is not a correction

    def test_human_decisions_go_to_the_top_of_the_pr(self) -> None:
        self.factory("go", "calculator", "--prompt", "Add a calculator.", FAKE_HUMAN="Negative numbers now fail.")
        body = (self.project / ".factory/runs/calculator/pr-body.md").read_text()
        self.assertTrue(body.startswith("## Needs a human decision\n\nNegative numbers now fail."))
        self.assertIn("<summary>Delivery plan</summary>", body)

    def test_what_the_agent_could_not_run_reaches_the_pr(self) -> None:
        self.factory("go", "calculator", "--prompt", "Add a calculator.", FAKE_UNVERIFIED="the MySQL test suite")
        body = (self.project / ".factory/runs/calculator/pr-body.md").read_text()
        self.assertIn("**Not verified automatically**", body)
        self.assertIn("- the MySQL test suite", body)
        self.assertLess(body.index("**review**"), body.index("**Not verified automatically**"))

    def test_an_empty_not_verified_section_is_ignored(self) -> None:
        self.factory("go", "calculator", "--prompt", "Add a calculator.", FAKE_UNVERIFIED="Nothing was left unrun.")
        body = (self.project / ".factory/runs/calculator/pr-body.md").read_text()
        self.assertNotIn("Not verified automatically", body)

    def test_unattended_plans_end_with_a_commit_not_a_stop(self) -> None:
        self.factory("go", "calculator", "--prompt", "Add a calculator.")
        plan_prompt = next((self.project / ".factory/runs/calculator").glob("*plan.prompt.md")).read_text()
        self.assertNotIn("STOP.", plan_prompt)
        self.assertIn("Commit the phase (Conventional Commits).", plan_prompt)
        self.assertIn("never use Docker", self.prompts("calculator"))

    def settings_runner(self) -> Path:
        """A runner that records the --settings it gets, then behaves as the fake implementer."""
        record = self.tmp / "settings.json"
        runners = self.project / ".factory/runners.conf"
        runners.write_text(runners.read_text() +
            f"fake-implement = printf '%s' {{settings}} > {record} && {sys.executable} {FAKES / 'fake_agent.py'} implement {{prompt_file}}\n")
        return record

    def test_agents_get_the_sandbox_settings(self) -> None:
        record = self.settings_runner()
        self.conf(sandbox="on", sandbox_domains="pypi.org")
        tools = self.tmp / "tools"
        tools.mkdir()
        for tool in ("bwrap", "socat"):
            (tools / tool).write_text("#!/bin/sh\n")
            (tools / tool).chmod(0o755)
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.", PATH=f"{tools}:{self.env['PATH']}",
                              FACTORY_SYSROOT=str(self.tmp / "no-system"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        settings = json.loads(record.read_text())
        sandbox = settings["sandbox"]
        self.assertEqual(settings["language"], "English")
        self.assertTrue(sandbox["enabled"] and sandbox["failIfUnavailable"])
        self.assertFalse(sandbox["allowUnsandboxedCommands"])
        self.assertEqual(sandbox["network"]["allowedDomains"], ["pypi.org"])
        self.assertFalse(sandbox["network"]["allowAllUnixSockets"])
        writes = sandbox["filesystem"]["allowWrite"]
        self.assertTrue(any(w.endswith("worktrees/calculator") for w in writes), writes)
        self.assertFalse(any(w.endswith(("hooks", "config")) for w in writes), writes)
        self.assertIn("Read(**/.env)", settings["permissions"]["deny"])
        self.assertIn("Edit(.githooks/**)", settings["permissions"]["deny"])

    @unittest.skipUnless(sys.platform.startswith("linux"), "the sandbox tools are only needed on Linux")
    def test_a_missing_sandbox_tool_stops_before_any_agent_runs(self) -> None:
        self.settings_runner()
        self.conf(sandbox="on")
        empty = self.tmp / "no-tools"
        empty.mkdir()
        for tool in ("git", "python3", "sh"):
            os.symlink(shutil.which(tool), empty / tool)
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.", PATH=f"{FAKES}:{empty}")
        state = self.state("calculator")
        self.assertEqual(state["status"], "needs-human", result.stdout + result.stderr)
        self.assertIn("sandbox", state["reason"])
        self.assertIn("sandbox = off", state["reason"])

    @unittest.skipUnless(sys.platform.startswith("linux"), "AppArmor is Linux only")
    def test_apparmor_that_blocks_the_sandbox_stops_before_any_agent_runs(self) -> None:
        self.settings_runner()
        self.conf(sandbox="on")
        system = self.tmp / "system"
        (system / "proc/sys/kernel").mkdir(parents=True)
        (system / "proc/sys/kernel/apparmor_restrict_unprivileged_userns").write_text("1\n")
        (system / "etc/apparmor.d").mkdir(parents=True)
        (system / "etc/apparmor.d/bwrap-userns-restrict").write_text("")
        tools = self.tmp / "tools"
        tools.mkdir()
        for tool in ("bwrap", "socat"):
            (tools / tool).write_text("#!/bin/sh\n")
            (tools / tool).chmod(0o755)
        env = {"PATH": f"{tools}:{self.env['PATH']}", "FACTORY_SYSROOT": str(system)}
        self.assertIn("AppArmor", self.factory("check", **env).stdout)
        self.factory("go", "calculator", "--prompt", "Add a calculator.", **env)
        self.assertEqual(self.state("calculator")["status"], "needs-human")
        self.assertIn("AppArmor", self.state("calculator")["reason"])

    def test_sandbox_is_off_by_default(self) -> None:
        record = self.settings_runner()
        self.factory("go", "calculator", "--prompt", "Add a calculator.")
        self.assertEqual(json.loads(record.read_text()), {"language": "English"})

    def test_e2e_runs_once_in_verification_and_its_failure_goes_back(self) -> None:
        marker = self.tmp / "e2e-runs"
        self.conf(e2e=f"echo run >> {marker} && test $(wc -l < {marker}) -ge 2")
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(marker.read_text().count("run"), 2)  # failed once, passed after the feedback round
        self.assertIn("end-to-end check", self.prompts("calculator"))
        self.assertIn("passed", self.state("calculator")["checks"]["e2e"])

    def test_one_process_per_delivery(self) -> None:
        import fcntl
        run_dir = self.project / ".factory/runs/calculator"
        run_dir.mkdir(parents=True)
        with open(run_dir / ".lock", "a+") as held:
            fcntl.flock(held, fcntl.LOCK_EX)
            result = self.factory("go", "calculator", "--prompt", "Add a calculator.")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("already running", result.stdout + result.stderr)
        self.assertFalse((run_dir / "state.json").exists())

    def test_test_modules_placeholder(self) -> None:
        self.conf(test_files="python3 -m unittest -q {modules}")
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("passed", self.state("calculator")["checks"]["red"])
        log = (self.project / ".factory/runs/calculator/red-check.log").read_text()
        self.assertIn("tests.test_calc", log)
        self.assertNotIn("{modules}", log)
        self.assertRegex(log, r"FAILED|ERROR|failures=|errors=")

    def test_red_check_does_not_pass_when_the_runner_cannot_run(self) -> None:
        self.conf(test_files="python3 -c 'import sys; sys.exit(2)'")
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.")
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        state = self.state("calculator")
        self.assertEqual(state["status"], "failed")
        self.assertIn("could not run the tests", state.get("reason", ""))
        self.assertNotIn("passed", state.get("checks", {}).get("red", ""))

    def test_red_check_treats_a_collection_error_as_red(self) -> None:
        self.conf(test_files=(
            "python3 -c 'import sys; print(\"ERROR collecting tests/test_calc.py\"); "
            "print(\"ImportError: cannot import name add\"); sys.exit(2)'"
        ))
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.state("calculator")["status"], "pr-open")
        self.assertIn("passed", self.state("calculator")["checks"]["red"])

    def test_failed_delivery_resumes_on_the_same_branch(self) -> None:
        self.conf(test_files="python3 -c 'import sys; sys.exit(2)'")
        failed = self.factory("go", "calculator", "--prompt", "Add a calculator.")
        self.assertNotEqual(failed.returncode, 0, failed.stdout + failed.stderr)
        self.assertEqual(self.state("calculator")["status"], "failed")
        self.assertEqual(self.state("calculator")["resume"], "verifying")
        self.factory("clean", "calculator")
        self.assertFalse((self.project / ".factory/worktrees/calculator").exists())
        self.conf(test_files="python3 -m unittest -q {files}")
        resumed = self.factory("go", "calculator")
        self.assertEqual(resumed.returncode, 0, resumed.stdout + resumed.stderr)
        self.assertNotIn("already exists", resumed.stdout)
        self.assertNotIn("Nothing to do", resumed.stdout)
        self.assertEqual(self.state("calculator")["status"], "pr-open")
        self.assertIn("feat/calculator", self.git("branch", "--list", "feat/calculator"))
        self.assertIn("passed", self.state("calculator")["checks"]["red"])

    def use_untracked_interpreter(self) -> None:
        ignore = self.project / ".gitignore"
        ignore.write_text((ignore.read_text() if ignore.exists() else "") + "\n.toolchain/\n")
        self.git("add", ".gitignore")
        self.git("commit", "-q", "-m", "chore: ignore the test toolchain")
        self.git("push", "-q", "origin", "dev")
        python = shlex.quote(sys.executable)
        self.conf(
            setup=(
                "mkdir -p .toolchain && "
                f"printf '#!/bin/sh\\nexec {python} \"$@\"\\n' > .toolchain/python && "
                "chmod +x .toolchain/python"
            ),
            test_files=".toolchain/python -m unittest -q {files}",
            check=".toolchain/python -m unittest discover -s tests -t . -q",
        )

    def test_red_check_runs_setup_in_the_base_worktree(self) -> None:
        self.use_untracked_interpreter()
        result = self.factory("go", "calculator", "--prompt", "Add a calculator with add and multiply.")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.state("calculator")["status"], "pr-open")
        self.assertIn("passed", self.state("calculator")["checks"]["red"])

    def test_acceptance_runs_setup_in_the_author_worktree(self) -> None:
        self.use_untracked_interpreter()
        result = self.factory("go", "calculator", "--prompt", CRITERIA, FAKE_ACCEPT="vacuous")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("discarded", self.state("calculator")["checks"]["acceptance"])

    def test_demo_runs_the_whole_flow(self) -> None:
        demo = self.tmp / "demo"
        result = self.run_cmd(sys.executable, str(FACTORY), "demo", str(demo), cwd=self.tmp)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        state = json.loads((demo / "app/.factory/runs/demo-1/state.json").read_text())
        self.assertEqual(state["status"], "pr-open")
        self.assertIn("FAKE_IMPL=broken", result.stdout)

    # Confidence's scenarios already ran in their own class
    for _name in [n for n in vars(Confidence) if n.startswith("test_")]:
        locals()[_name] = None
    del _name


class GoPreconditions(GoBase):
    def setUp(self) -> None:  # a project without the factory setup committed
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.project, self.remote, self.gh_log = self.tmp / "app", self.tmp / "remote.git", self.tmp / "gh.log"
        self.env = {**os.environ, "HOME": str(self.tmp / "home"), "GIT_AUTHOR_NAME": "D", "GIT_AUTHOR_EMAIL": "d@e.com",
                    "GIT_COMMITTER_NAME": "D", "GIT_COMMITTER_EMAIL": "d@e.com"}
        self.make_project(with_setup=False)
        (self.project / "factory.conf").write_text("integration_branch = dev\ncheck = true\n")

    def test_refuses_a_base_without_the_factory_setup(self) -> None:
        result = self.factory("go", "calculator", "--prompt", "Add a calculator.")
        self.assertEqual(result.returncode, 1)
        self.assertIn("has no factory setup", result.stdout)
        self.assertEqual(self.git("branch", "--list", "feat/calculator"), "")

    def test_rejects_bad_names(self) -> None:
        self.assertIn("lowercase", self.factory("go", "Add Login", "--prompt", "x").stdout)



if __name__ == "__main__":
    unittest.main()
