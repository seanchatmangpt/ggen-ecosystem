#!/usr/bin/env python3
"""Contracts for the pure lock helpers in scripts/crown-submodules.py."""

from __future__ import annotations

import importlib.util
import pathlib
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "crown-submodules.py"


def load_script():
    spec = importlib.util.spec_from_file_location("crown_submodules", SCRIPT)
    if spec is None or spec.loader is None:
        raise AssertionError(f"cannot load {SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


crown = load_script()

OLD_A = "a" * 40
NEW_A = "b" * 40
OLD_B = "c" * 40
NEW_B = "d" * 40
BASE = "e" * 40
OLD_BASE = "1" * 40

LOCK_TEXT = (
    f'base_main_sha = "{OLD_BASE}"\n'
    'updated_at = "2026-01-01T00:00:00Z"\n'
    "[submodules]\n"
    f'one_commit = "{OLD_A}"\n'
    f'two_commit = "{OLD_B}"\n'
)


def row(path: str, current: str, latest: str, changed: bool = True) -> dict:
    return {"path": path, "current": current, "latest": latest, "changed": changed}


class ApplyLockPins(unittest.TestCase):
    def test_missing_pin_raises_before_mutation(self) -> None:
        rows = [row("vendor/one", OLD_A, NEW_A), row("vendor/missing", "f" * 40, NEW_B)]
        with self.assertRaises(SystemExit) as ctx:
            crown.apply_lock_pins(LOCK_TEXT, rows)
        self.assertIn("CROWN_BLOCKED[LOCK_PIN_NOT_FOUND]", str(ctx.exception))

    def test_unchanged_rows_leave_text_byte_identical(self) -> None:
        rows = [row("vendor/one", OLD_A, OLD_A, changed=False)]
        self.assertEqual(crown.apply_lock_pins(LOCK_TEXT, rows), LOCK_TEXT)

    def test_changed_row_replaced(self) -> None:
        out = crown.apply_lock_pins(LOCK_TEXT, [row("vendor/one", OLD_A, NEW_A)])
        self.assertIn(f'one_commit = "{NEW_A}"', out)
        self.assertNotIn(OLD_A, out)
        self.assertIn(f'two_commit = "{OLD_B}"', out)

    def test_real_autofde_pin_replaced(self) -> None:
        real = (ROOT / "ecosystem.lock.toml").read_text()
        pin = tomllib.loads(real)["submodules"]["autofde_lab_commit"]
        out = crown.apply_lock_pins(real, [row("vendor/autofde-lab", pin, NEW_A)])
        self.assertEqual(tomllib.loads(out)["submodules"]["autofde_lab_commit"], NEW_A)
        self.assertNotIn(pin, out)


class StampLockMetadata(unittest.TestCase):
    def test_metadata_missing_blocks(self) -> None:
        for text in (
            'updated_at = "2026-01-01T00:00:00Z"\n',
            f'base_main_sha = "{OLD_BASE}"\n',
            "[submodules]\n",
        ):
            with self.assertRaises(SystemExit) as ctx:
                crown.stamp_lock_metadata(text, BASE, "2026-11-26T00:00:00Z")
            self.assertIn("CROWN_BLOCKED[LOCK_METADATA_NOT_FOUND]", str(ctx.exception))

    def test_metadata_stamped(self) -> None:
        now = "2026-11-26T12:00:00Z"
        out = crown.stamp_lock_metadata(LOCK_TEXT, BASE, now)
        parsed = tomllib.loads(out)
        self.assertEqual(parsed["base_main_sha"], BASE)
        self.assertEqual(parsed["updated_at"], now)
        self.assertEqual(parsed["submodules"]["one_commit"], OLD_A)

    def test_stamp_metadata_against_real_lock(self) -> None:
        real = (ROOT / "ecosystem.lock.toml").read_text()
        now = "2026-11-26T12:00:00Z"
        parsed = tomllib.loads(crown.stamp_lock_metadata(real, BASE, now))
        self.assertEqual(parsed["base_main_sha"], BASE)
        self.assertEqual(parsed["updated_at"], now)


def sanitized_env(home: str) -> dict[str, str]:
    """Ambient env minus every GIT_* key, with global/system git config disabled."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["HOME"] = home
    env["GIT_CONFIG_GLOBAL"] = "/dev/null"
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    return env


def _git(repo: pathlib.Path, env: dict[str, str], *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
         "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
        cwd=repo, env=env, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )


class ApplyOrder(unittest.TestCase):
    """Real apply() against a temporary git repo (ROOT/LOCK repointed on the module)."""

    def setUp(self) -> None:
        if shutil.which("git") is None:
            self.skipTest("SKIP: git executable not found; apply() order cannot be exercised")
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.repo = pathlib.Path(self._tmp.name)
        # Install a sanitized env into os.environ so crown.run() (inherits os.environ)
        # can never reach the real repo via GIT_DIR/GIT_INDEX_FILE/GIT_WORK_TREE.
        env = sanitized_env(self._tmp.name)
        saved_env = dict(os.environ)

        def restore_env() -> None:
            os.environ.clear()
            os.environ.update(saved_env)

        self.addCleanup(restore_env)
        os.environ.clear()
        os.environ.update(env)
        shutil.copy(ROOT / "ecosystem.lock.toml", self.repo / "ecosystem.lock.toml")
        shutil.copy(ROOT / ".gitmodules", self.repo / ".gitmodules")
        _git(self.repo, env, "init", "-q")
        _git(self.repo, env, "add", "ecosystem.lock.toml", ".gitmodules")
        _git(self.repo, env, "commit", "-q", "-m", "fixture")
        self.lock_path = self.repo / "ecosystem.lock.toml"
        self.lock_bytes = self.lock_path.read_bytes()
        saved = (crown.ROOT, crown.LOCK)
        crown.ROOT, crown.LOCK = self.repo, self.lock_path
        self.addCleanup(lambda: setattr(crown, "ROOT", saved[0]))
        self.addCleanup(lambda: setattr(crown, "LOCK", saved[1]))

    def _doc(self, rows: list[dict]) -> dict:
        return {
            "base_sha": BASE,
            "submodules": rows,
            "changed_count": sum(1 for r in rows if r["changed"]),
        }

    def _assert_untouched(self) -> None:
        self.assertEqual(self.lock_path.read_bytes(), self.lock_bytes)
        self.assertFalse((self.repo / ".git" / "modules").exists(), "a submodule command ran")

    def test_bogus_pin_blocks_before_any_write(self) -> None:
        rows = [
            row("vendor/ghost", "f" * 40, NEW_A),
            row("vendor/other", OLD_A, OLD_A, changed=False),
        ]
        with self.assertRaises(SystemExit) as ctx:
            crown.apply(self._doc(rows))
        self.assertIn("CROWN_BLOCKED[LOCK_PIN_NOT_FOUND]", str(ctx.exception))
        self._assert_untouched()

    def test_dirty_workflow_blocks_before_any_write(self) -> None:
        wf = self.repo / ".github" / "workflows"
        wf.mkdir(parents=True)
        (wf / "x.yml").write_text("name: x\n")
        pin = tomllib.loads(self.lock_bytes.decode())["submodules"]["autofde_lab_commit"]
        rows = [row("vendor/autofde-lab", pin, NEW_A)]
        with self.assertRaises(SystemExit) as ctx:
            crown.apply(self._doc(rows))
        self.assertIn("CROWN_BLOCKED[WORKFLOW_MUTATION_OUTSIDE_AUTHORITY]", str(ctx.exception))
        self._assert_untouched()

    def test_no_git_vars_in_environment(self) -> None:
        self.assertEqual([k for k in os.environ if k.startswith("GIT_") and k not in (
            "GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM")], [])
        self.assertEqual(os.environ["HOME"], self._tmp.name)


class AmbientGitIsolation(unittest.TestCase):
    def test_apply_order_passes_under_hostile_git_env(self) -> None:
        if shutil.which("git") is None:
            self.skipTest("SKIP: git executable not found; isolation cannot be exercised")
        with tempfile.TemporaryDirectory() as hostile:
            env = {**os.environ, "GIT_DIR": "/nonexistent/git-dir",
                   "GIT_WORK_TREE": "/nonexistent/work-tree",
                   "GIT_INDEX_FILE": str(pathlib.Path(hostile) / "no-index")}
            cp = subprocess.run(
                [sys.executable, str(pathlib.Path(__file__).resolve()),
                 "ApplyOrder.test_bogus_pin_blocks_before_any_write",
                 "ApplyOrder.test_dirty_workflow_blocks_before_any_write"],
                env=env, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            )
        self.assertEqual(cp.returncode, 0, cp.stdout)
        self.assertIn("Ran 2 tests", cp.stdout)


if __name__ == "__main__":
    unittest.main()
