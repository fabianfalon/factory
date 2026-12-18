#!/usr/bin/env python3
"""A scripted agent for the factory go tests. Usage: fake_agent.py plan|implement|review PROMPT_FILE

Behavior from environment variables:
  FAKE_RISK      low | medium | high           (planner)
  FAKE_IMPL      good | vacuous | broken | blocked | dirty   (implementer, first call only; then good)
  FAKE_VERDICTS  comma list consumed per review call, e.g. FAIL,PASS
  FAKE_ACCEPT    good | vacuous | none          (acceptance author)
  FAKE_MUL_BUG   1: the implementer gets mul(0, x) wrong until a SYMPTOM tells it
  FAKE_STATE     a folder to keep call counters
"""
import os
import re
import subprocess
import sys
from pathlib import Path

mode, prompt_file = sys.argv[1], Path(sys.argv[2])
prompt = prompt_file.read_text()
state = Path(os.environ["FAKE_STATE"])
state.mkdir(parents=True, exist_ok=True)


def count(key: str) -> int:
    path = state / f"{key}-{Path.cwd().name}"  # per worktree: several deliveries share the state folder
    n = int(path.read_text()) + 1 if path.exists() else 1
    path.write_text(str(n))
    return n


def commit(message: str) -> None:
    suffix = re.search(r"End every commit subject with ` ([^`]+)`", prompt)
    if suffix:
        message = f"{message} {suffix.group(1)}"
    subprocess.run(["git", "add", "-A"], check=True)
    result = subprocess.run(["git", "commit", "-q", "-m", message], capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stderr)


if mode == "ticket":
    key = re.search(r"Read ticket `([^`]+)`", prompt).group(1)
    task_file = Path(re.search(r"Write the task to `([^`]+)`", prompt).group(1))
    if os.environ.get("FAKE_TICKET") == "unclear":
        print("The ticket has no acceptance criteria.\n\n- What should mul return for negative numbers?\n\n"
              "TICKET_READY: NO\nTICKET_TYPE: feat\nTICKET_SLUG: calculator")
        sys.exit(0)
    task_file.write_text(
        f"{key}: add a calculator\n\n## Why\n\nUsers need to add and multiply.\n\n## What to do\n\n"
        "Add `calc.add` and `calc.mul`.\n\n## Acceptance criteria\n\n1. add(2, 3) is 5\n2. mul(0, 5) is 0\n\n"
        "## Notes\n\nNone.\n"
    )
    print("Task written.\n\nTICKET_READY: YES\nTICKET_TYPE: feat\nTICKET_SLUG: calculator")

elif mode == "plan":
    plan = Path(re.search(r"Write the plan to `([^`]+)`", prompt).group(1))
    plan.parent.mkdir(parents=True, exist_ok=True)
    plan.write_text(
        "# Plan: calculator\n\n## Goal\n\nAdd and multiply.\n\n## Phases\n\n"
        "### Phase 1: add\n\n- [ ] add `add()` with tests\n- [ ] run checks and commit\n\n"
        "### Phase 2: multiply\n\n- [ ] add `mul()` with tests\n- [ ] run checks and commit\n"
    )
    print(f"Plan written.\n\nPLAN_SIZE: small\nPLAN_RISK: {os.environ.get('FAKE_RISK', 'low')}")

elif mode == "implement":
    n = count("implement")
    behavior = os.environ.get("FAKE_IMPL", "good") if n == 1 else "good"
    if os.environ.get("FAKE_IMPL") == "vacuous" and "Implement **only Phase" in prompt:
        behavior = "vacuous"  # every phase writes tests that prove nothing, until the fixes
    plan = Path(re.search(r"The plan is `([^`]+)`", prompt).group(1))
    target = re.search(r"Implement \*\*only (.+?)\*\* now", prompt).group(1).replace(" again (its to-dos may be checked already, but the factory checks failed)", "")
    if behavior == "blocked":
        print("I need production credentials.\n\nRESULT: BLOCKED needs credentials")
        sys.exit(0)
    if os.environ.get("FAKE_FEATURE") == "sub":  # a second feature on top of a delivered calculator
        calc, test = Path("calc.py"), Path("tests/test_sub.py")
        funcs = calc.read_text()
        tests = test.read_text() if test.exists() else "import unittest\n\nimport calc\n\n\nclass TestSub(unittest.TestCase):\n"
        if target.startswith("Phase 1"):
            funcs += "\n\ndef sub(a: int, b: int) -> int:\n    return a - b\n"
            tests += "    def test_sub(self) -> None:\n        self.assertEqual(calc.sub(5, 3), 2)\n"
        elif target.startswith("Phase 2"):  # a careless refactor that breaks mul(0, x)
            funcs += "\n\ndef mul(a: int, b: int) -> int:\n    return a * b if a else b\n"
            tests += "\n    def test_sub_zero(self) -> None:\n        self.assertEqual(calc.sub(0, 0), 0)\n"
        elif "breaks the delivered behavior" in prompt:
            funcs = funcs.replace("a * b if a else b", "a * b")
        calc.write_text(funcs)
        test.write_text(tests)
        text = plan.read_text()
        if target.startswith("Phase"):
            head = text.index(f"### {target}")
            nxt = text.find("### Phase", head + 5)
            nxt = len(text) if nxt == -1 else nxt
            plan.write_text(text[:head] + text[head:nxt].replace("- [ ]", "- [x]") + text[nxt:])
        commit(f"feat(calc): {target.split(':')[-1].strip().lower()[:40] or 'fix'}")
        print("Done.\n\nRESULT: DONE")
        sys.exit(0)
    calc, test = Path("calc.py"), Path("tests/test_calc.py")
    funcs = calc.read_text() if calc.exists() else ""
    tests = test.read_text() if test.exists() else "import unittest\n\nimport calc\n\n\nclass TestCalc(unittest.TestCase):\n"
    if target.startswith("Phase 1"):
        result = "a - b" if behavior == "broken" else "a + b"
        funcs = f"def add(a: int, b: int) -> int:\n    return {result}\n"
        if behavior == "vacuous":
            tests = "import unittest\n\n\nclass TestCalc(unittest.TestCase):\n    def test_truth(self) -> None:\n        self.assertTrue(True)\n"
        else:
            tests += "    def test_add(self) -> None:\n        self.assertEqual(calc.add(2, 3), 5)\n"
    elif target.startswith("Phase 2"):
        body = "a * b if a else b" if os.environ.get("FAKE_MUL_BUG") else "a * b"
        funcs += f"\n\ndef mul(a: int, b: int) -> int:\n    return {body}\n"
        if behavior != "vacuous":
            tests += "\n    def test_mul(self) -> None:\n        self.assertEqual(calc.mul(2, 3), 6)\n"
    else:  # fixes after feedback
        if "SYMPTOM: mul" in prompt or "breaks the delivered behavior" in prompt:
            funcs = funcs.replace("a * b if a else b", "a * b")
            if "def mul" not in funcs:
                funcs += "\n\ndef mul(a: int, b: int) -> int:\n    return a * b\n"
        if "import calc" not in tests:
            tests = "import unittest\n\nimport calc\n\n\nclass TestCalc(unittest.TestCase):\n"
            tests += "    def test_add(self) -> None:\n        self.assertEqual(calc.add(2, 3), 5)\n"
        tests += f"\n    def test_fix_{n}(self) -> None:\n        self.assertEqual(calc.add(1, 1), 2)\n"
    calc.write_text(funcs)
    test.write_text(tests)
    text = plan.read_text()
    if target.startswith("Phase"):
        head = text.index(f"### {target}")
        nxt = text.find("### Phase", head + 5)
        nxt = len(text) if nxt == -1 else nxt
        text = text[:head] + text[head:nxt].replace("- [ ]", "- [x]") + text[nxt:]
        plan.write_text(text)
    if behavior == "dirty":
        print("Done but forgot to commit.\n\nRESULT: DONE")
        sys.exit(0)
    if behavior == "nocheck":  # leaves the plan to-dos unchecked: the factory closes the phase itself
        plan.write_text(plan.read_text().replace("- [x]", "- [ ]"))
    commit(f"feat(calc): implement {target.split(':')[-1].strip().lower()[:40]}")
    unverified = f"\n## Not verified\n- {os.environ['FAKE_UNVERIFIED']}\n" if os.environ.get("FAKE_UNVERIFIED") else ""
    print(f"Implemented.\n\n## Board notes\n- calc.py holds the arithmetic helpers\n{unverified}\nRESULT: DONE tests pass")

elif mode == "acceptance":
    behavior = os.environ.get("FAKE_ACCEPT", "good")
    folder = Path(re.search(r"in the folder `([^`]+)`", prompt).group(1))
    if behavior != "none":
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "__init__.py").write_text("")
        if behavior == "vacuous":
            body = "    def test_truth(self) -> None:\n        self.assertTrue(True, 'SYMPTOM: nothing')\n"
            header = "import unittest\n\n\nclass TestAcceptance(unittest.TestCase):\n"
        else:
            header = "import unittest\n\nimport calc\n\n\nclass TestAcceptance(unittest.TestCase):\n"
            body = (
                "    def test_add(self) -> None:\n"
                "        self.assertEqual(calc.add(2, 3), 5, 'SYMPTOM: add(2, 3) should be 5')\n\n"
                "    def test_mul_by_zero(self) -> None:\n"
                "        self.assertEqual(calc.mul(0, 5), 0, 'SYMPTOM: mul(0, 5) should be 0')\n"
            )
        (folder / "test_acceptance.py").write_text(header + body)
        (folder / "FACTORY_CONTRACT.md").write_text("- `calc.add(a: int, b: int) -> int`\n- `calc.mul(a: int, b: int) -> int`\n")
    print("Done.\n\nACCEPTANCE: " + ("NONE" if behavior == "none" else "WRITTEN"))

elif mode == "review":
    n = count("review")
    verdicts = os.environ.get("FAKE_VERDICTS", "PASS").split(",")
    verdict = verdicts[min(n, len(verdicts)) - 1]
    should = "- [WARNING] add a docstring to calc.py" if os.environ.get("FAKE_SHOULD_FIX") else "None"
    human = os.environ.get("FAKE_HUMAN", "None")
    print(f"Reviewed the diff.\n\n### Must fix\nNone\n\n### Should fix\n{should}\n\n### Human decisions\n{human}\n\n"
          f"VERDICT: {verdict}")
