"""Isolated tests for universal automatic global installation across detected agents."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("install_mod", REPO_ROOT / "scripts" / "install.py")
assert SPEC is not None and SPEC.loader is not None
install_mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(install_mod)


class AutoGlobalInstallTests(unittest.TestCase):
    def _run(self, argv: list[str]) -> tuple[int, str]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            rc = install_mod.main(["--dist-dir", str(REPO_ROOT / "dist"), *argv])
        return rc, buf.getvalue()

    def test_single_command_auto_detects_deduplicates_links_and_reports(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            home = root / "home"
            proj = root / "project"
            home.mkdir()
            proj.mkdir()

            # Simulate heterogeneous agents in isolated fake home + project:
            # - Shared canonical readers: codex, warp, zed (all map to ~/.agents/skills)
            # - Distinct global dirs: antigravity, claude-code, cursor, kiro-cli, cline, windsurf
            # - Gemini CLI NOT installed (only Antigravity's ~/.gemini/antigravity exists)
            # - Project-only incompatible agent: replit (.replit in proj)
            (home / ".codex").mkdir()
            (home / ".warp").mkdir()
            (home / ".config" / "zed").mkdir(parents=True)
            (home / ".gemini" / "antigravity").mkdir(parents=True)
            (home / ".claude").mkdir()
            (home / ".cursor").mkdir()
            (home / ".kiro").mkdir()
            (home / ".cline").mkdir()
            (home / ".codeium" / "windsurf").mkdir(parents=True)
            (proj / ".replit").write_text("", encoding="utf-8")

            # Third-party skills that must be preserved untouched
            tp_canon = home / ".agents" / "skills" / "third-party-shared" / "SKILL.md"
            tp_canon.parent.mkdir(parents=True)
            tp_canon.write_text("---\nname: third-party-shared\ndescription: Keep.\n---\n", encoding="utf-8")

            tp_claude = home / ".claude" / "skills" / "third-party-claude" / "SKILL.md"
            tp_claude.parent.mkdir(parents=True)
            tp_claude.write_text("---\nname: third-party-claude\ndescription: Keep.\n---\n", encoding="utf-8")

            # Single command with NO -a, NO --scope, NO --target-dir
            rc, out = self._run(["install", "--home-dir", str(home), "--project-dir", str(proj)])
            self.assertEqual(rc, 0, out)

            # Shared canonical copy exists once with all 79 specialties
            canon_skill = home / ".agents" / "skills" / "using-gamedev"
            self.assertTrue((canon_skill / "SKILL.md").is_file())
            self.assertEqual(len(list((canon_skill / "catalog").rglob("SPECIALTY.md"))), 79)

            # Distinct agent discovery locations receive linked (or verified) access
            distinct_dirs = [
                home / ".gemini" / "config" / "skills" / "using-gamedev",
                home / ".claude" / "skills" / "using-gamedev",
                home / ".cursor" / "skills" / "using-gamedev",
                home / ".kiro" / "skills" / "using-gamedev",
                home / ".cline" / "skills" / "using-gamedev",
                home / ".codeium" / "windsurf" / "skills" / "using-gamedev",
            ]
            for d in distinct_dirs:
                self.assertTrue((d / "SKILL.md").is_file(), f"Missing SKILL.md in {d}")
                self.assertTrue(install_mod.is_link_or_junction(d), f"Expected shared link/junction at {d}")

            # Antigravity alone must NOT falsely trigger gemini-cli (~/.gemini/skills)
            self.assertFalse((home / ".gemini" / "skills").exists())

            # Report includes detected, served, deduplicated shared-canonical, and incompatible replit
            self.assertIn("INCOMPATIBLE replit", out)
            self.assertIn("codex, warp, zed, shared-canonical", out)

            # Registry records deduplicated destinations (1 canonical + 6 distinct = 7)
            reg = json.loads((home / ".agents" / "skills" / install_mod.REGISTRY_FILE).read_text(encoding="utf-8"))
            self.assertEqual(len(reg["destinations"]), 7)

            # Verify passes across all 7 destinations
            rc_v, out_v = self._run(["verify", "--home-dir", str(home), "--project-dir", str(proj)])
            self.assertEqual(rc_v, 0, out_v)
            self.assertIn("PASS", out_v)

            # Newly added compatible agent (e.g. Roo Code) is automatically picked up by update
            (home / ".roo").mkdir()
            rc_u, out_u = self._run(["update", "--home-dir", str(home), "--project-dir", str(proj)])
            self.assertEqual(rc_u, 0, out_u)
            self.assertTrue((home / ".roo" / "skills" / "using-gamedev" / "SKILL.md").is_file())

            # Automatic uninstall cleans all managed destinations & links without touching third-party skills
            rc_un, out_un = self._run(["uninstall", "--home-dir", str(home), "--project-dir", str(proj)])
            self.assertEqual(rc_un, 0, out_un)
            self.assertFalse(canon_skill.exists())
            for d in [*distinct_dirs, home / ".roo" / "skills" / "using-gamedev"]:
                self.assertFalse(d.exists(), f"Should have been removed: {d}")
            self.assertTrue(tp_canon.is_file())
            self.assertTrue(tp_claude.is_file())

    def test_third_party_collision_in_one_agent_is_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            home = root / "home"
            proj = root / "project"
            home.mkdir()
            proj.mkdir()

            (home / ".claude").mkdir()
            (home / ".cursor").mkdir()
            # Pre-existing unmanaged using-gamedev in Claude only
            tp = home / ".claude" / "skills" / "using-gamedev" / "SKILL.md"
            tp.parent.mkdir(parents=True)
            tp.write_text("third-party custom router", encoding="utf-8")

            rc, out = self._run(["install", "--home-dir", str(home), "--project-dir", str(proj)])
            self.assertEqual(rc, 0, out)
            self.assertIn("SKIPPED_CONFLICT", out)
            self.assertEqual(tp.read_text(encoding="utf-8"), "third-party custom router")
            self.assertTrue((home / ".cursor" / "skills" / "using-gamedev" / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
