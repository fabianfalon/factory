"""Red/green proof of every kit rule (architecture tests, ruff config, pre-push).

Needs an interpreter with pytest and ruff:  FACTORY_TEST_PYTHON=/path/to/python python3 -m unittest discover -s tests
Without it these tests are skipped.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
PY = os.environ.get("FACTORY_TEST_PYTHON", "")


def has(module: str) -> bool:
    return bool(PY) and subprocess.run([PY, "-c", f"import {module}"], capture_output=True).returncode == 0


def write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text))


@unittest.skipUnless(has("pytest"), "set FACTORY_TEST_PYTHON to a python with pytest")
class ArchitectureRules(unittest.TestCase):
    def project(self, stacks: str, files: dict[str, str]) -> subprocess.CompletedProcess:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        (tmp / "factory.conf").write_text(f"stacks = {stacks}\n")
        dest = tmp / "tests/architecture/test_factory_rules.py"
        dest.parent.mkdir(parents=True)
        shutil.copy(KIT / "template/tests/architecture/test_factory_rules.py", dest)
        for rel, text in files.items():
            write(tmp, rel, text)
        return subprocess.run(
            [PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/architecture"],
            cwd=tmp, capture_output=True, text=True,
        )

    CASES = {
        # rule id: (stack, violating files, clean files)
        "django-models-data-only": ("django",
            {"apps/a/models.py": "class A:\n    def save(self) -> None: ...\n"},
            {"apps/a/models.py": "class A:\n    def soft_delete(self) -> None: ...\n"}),
        "django-views-without-orm": ("django",
            {"apps/a/views.py": "def v(r):\n    return A.objects.all()\n"},
            {"apps/a/views.py": "def v(r):\n    return services.list_a()\n"}),
        "django-services-without-http": ("django",
            {"apps/a/services.py": "from rest_framework.response import Response\n"},
            {"apps/a/services.py": "from apps.common.exceptions import NotFoundError\n"}),
        "django-serializers-explicit-fields": ("django",
            {"apps/a/serializers.py": "class S:\n    class Meta:\n        fields = '__all__'\n"},
            {"apps/a/serializers.py": "class S:\n    class Meta:\n        fields = ['id']\n"}),
        "django-user-model-indirection": ("django",
            {"apps/orders/services.py": "from apps.users.models import User\n"},
            {"apps/users/managers.py": "from apps.users.models import User\n",
             "apps/orders/services.py": "from django.contrib.auth import get_user_model\n"}),
        "django-migrations-named": ("django",
            {"apps/a/migrations/0002_auto_20240301_1200.py": ""},
            {"apps/a/migrations/0002_add_a_name.py": ""}),
        "django-migrations-reversible": ("django",
            {"apps/a/migrations/0002_fill.py": "ops = [migrations.RunPython(forwards)]\n"},
            {"apps/a/migrations/0002_fill.py": "ops = [migrations.RunPython(forwards, backwards)]\n",
             "apps/a/migrations/0003_drop.py": "# Irreversible: data deleted per GDPR request\nops = [migrations.RunSQL('x')]\n"}),
        "fastapi-domain-pure": ("fastapi",
            {"src/domain/user.py": "from pydantic import BaseModel\n"},
            {"src/domain/user.py": "from dataclasses import dataclass\n"}),
        "fastapi-application-framework-free": ("fastapi",
            {"src/application/create_user.py": "from fastapi import HTTPException\n"},
            {"src/application/create_user.py": "from src.domain.ports import UserRepository\n"}),
        "fastapi-wiring-in-dependencies": ("fastapi",
            {"src/api/v1/endpoints/users.py": "from src.infrastructure.repositories import UserRepository\n"},
            {"src/api/v1/dependencies.py": "from src.infrastructure.repositories import UserRepository\n"}),
    }

    def test_each_rule_goes_red_then_green(self) -> None:
        for rule_id, (stack, bad, good) in self.CASES.items():
            with self.subTest(rule_id):
                red = self.project(stack, bad)
                self.assertNotEqual(red.returncode, 0, red.stdout)
                self.assertIn(rule_id, red.stdout)
                green = self.project(stack, good)
                self.assertEqual(green.returncode, 0, green.stdout)

    def test_baseline_only_shrinks(self) -> None:
        bad = {"apps/a/views.py": "def v(r):\n    return A.objects.all()\n"}
        baseline = '[baseline]\n"django-views-without-orm" = ["apps/a/views.py::line 2"]\n'
        ok = self.project("django", {**bad, "tests/architecture/factory_baseline.toml": baseline})
        self.assertEqual(ok.returncode, 0, ok.stdout)
        stale = self.project("django", {"tests/architecture/factory_baseline.toml": baseline})
        self.assertNotEqual(stale.returncode, 0)
        self.assertIn("now remove from factory_baseline.toml", stale.stdout)

    def test_rules_of_other_stacks_do_not_run(self) -> None:
        result = self.project("fastapi", {"apps/a/views.py": "def v(r):\n    return A.objects.all()\n"})
        self.assertEqual(result.returncode, 0, result.stdout)


@unittest.skipUnless(has("ruff"), "set FACTORY_TEST_PYTHON to a python with ruff")
class RuffConfig(unittest.TestCase):
    def ruff(self, files: dict[str, str]) -> subprocess.CompletedProcess:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        shutil.copytree(KIT / "template/.factory", tmp / ".factory")
        shutil.copy(KIT / "template/ruff.factory.toml", tmp / "ruff.factory.toml")
        write(tmp, "ruff.toml", 'extend = "ruff.factory.toml"\n')
        for rel, text in files.items():
            write(tmp, rel, text)
        return subprocess.run([PY, "-m", "ruff", "check", "--no-cache", "."], cwd=tmp, capture_output=True, text=True)

    def test_convention_docs_are_left_out_of_format_check(self) -> None:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        shutil.copy(KIT / "template/ruff.factory.toml", tmp / "ruff.factory.toml")
        write(tmp, "ruff.toml", 'extend = "ruff.factory.toml"\nline-length = 100\n')
        write(tmp, "docs/conventions/example.md", "```python\nimport os\ndef f():\n    return os.name\n```\n")
        write(tmp, "app.py", "value = 1\n")
        result = subprocess.run([PY, "-m", "ruff", "format", "--check", "--no-cache", "."], cwd=tmp, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_managed_rules_file_ignores_the_project_ruff_config(self) -> None:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        shutil.copy(KIT / "template/tests/architecture/test_factory_rules.py", tmp / "test_factory_rules.py")
        write(tmp, "ruff.toml", 'line-length = 60\n[lint]\nselect = ["E", "F", "I", "UP", "B", "SIM", "RUF", "COM", "Q", "N"]\n')
        for args in (["check"], ["format", "--check"]):
            result = subprocess.run([PY, "-m", "ruff", *args, "--no-cache", "."], cwd=tmp, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_banned_apis_and_print(self) -> None:
        for code, expected in [
            ("from unittest import mock\n", "TID251"),
            ("from unittest.mock import patch\n", "TID251"),
            ("from django.contrib.auth.models import User\n", "TID251"),
            ("def f() -> None:\n    print(1)\n", "T201"),
            ("def f(x):\n    return x\n", "ANN"),
        ]:
            with self.subTest(code):
                result = self.ruff({"app/mod.py": code})
                self.assertIn(expected, result.stdout)

    def test_path_patterns_work_from_a_nested_python_root(self) -> None:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        shutil.copy(KIT / "template/ruff.factory.toml", tmp / "ruff.factory.toml")
        write(tmp, "backend/ruff.toml", 'extend = "../ruff.factory.toml"\nline-length = 60\n')
        write(tmp, "backend/apps/a/tests/test_login.py", 'def test_login(client: object) -> None:\n    client.login(password="secret-value")\n')
        shutil.copytree(KIT / "template/tests", tmp / "backend/tests")
        for args in (["check"], ["format", "--check"]):
            result = subprocess.run([PY, "-m", "ruff", *args, "--no-cache", "."], cwd=tmp / "backend", capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout)

    def test_clean_code_passes(self) -> None:
        result = self.ruff({"app/mod.py": "import logging\n\nlogger = logging.getLogger(__name__)\n\n\ndef f(x: int) -> int:\n    return x\n"})
        self.assertEqual(result.returncode, 0, result.stdout)


class PrePushMigrations(unittest.TestCase):
    def test_refuses_changes_to_migrations_already_on_the_integration_branch(self) -> None:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        remote, work = tmp / "remote.git", tmp / "work"
        env = {**os.environ, "GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@e.com",
               "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@e.com"}

        def git(*args: str, cwd: Path = work) -> subprocess.CompletedProcess:
            return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=env)

        subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
        work.mkdir()
        git("init", "-q", "-b", "dev")
        git("remote", "add", "origin", str(remote))
        write(work, "factory.conf", "integration_branch = dev\nprotected_branches = main\n")
        write(work, "apps/a/migrations/0001_initial.py", "ops = []\n")
        git("add", "-A")
        git("commit", "-q", "-m", "chore: init")
        git("push", "-q", "origin", "dev")
        shutil.copytree(KIT / "template/.githooks", work / ".githooks")
        git("config", "core.hooksPath", ".githooks")

        git("switch", "-q", "-c", "feat/new")
        write(work, "apps/a/migrations/0002_add_a_name.py", "ops = []\n")
        git("add", "-A")
        git("commit", "-q", "-m", "feat: add name")
        self.assertEqual(git("push", "-q", "origin", "feat/new").returncode, 0)

        write(work, "apps/a/migrations/0001_initial.py", "ops = ['changed']\n")
        git("add", "-A")
        git("commit", "-q", "-m", "fix: edit initial")
        refused = git("push", "-q", "origin", "feat/new")
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("apps/a/migrations/0001_initial.py", refused.stderr)

        self.assertNotEqual(git("push", "-q", "origin", "HEAD:main").returncode, 0)


if __name__ == "__main__":
    unittest.main()
