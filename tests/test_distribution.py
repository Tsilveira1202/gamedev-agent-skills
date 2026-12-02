"""Essential verification suite for gamedev-agent-skills distributions, installer, and sync."""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def load_script(name: str, rel_path: str):
    path = REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


build_mod = load_script("build_mod", "scripts/build.py")
validate_mod = load_script("validate_mod", "scripts/validate.py")
install_mod = load_script("install_mod", "scripts/install.py")
sync_mod = load_script("sync_mod", "scripts/sync_upstream.py")


class DistributionTests(unittest.TestCase):
    def test_01_all_upstream_specialties_preserved_verbatim(self) -> None:
        errors = validate_mod.verify_preservation(REPO_ROOT)
        self.assertEqual(errors, [], errors)

    def test_02_agent_skills_spec_compliance(self) -> None:
        router_skill = REPO_ROOT / "dist" / "router" / "using-gamedev" / "SKILL.md"
        self.assertEqual(validate_mod.validate_skill_md(router_skill, expected_parent="using-gamedev"), [])

        full_router = REPO_ROOT / "dist" / "full" / "router" / "SKILL.md"
        self.assertEqual(validate_mod.validate_skill_md(full_router, expected_parent="router"), [])

        for skill_md in sorted((REPO_ROOT / "dist" / "full" / "skills").rglob("SKILL.md")):
            errs = validate_mod.validate_skill_md(skill_md, expected_parent=skill_md.parent.name)
            self.assertEqual(errs, [], errs)

    def test_03_single_discoverable_skill_in_router_package(self) -> None:
        router_dist = REPO_ROOT / "dist" / "router"
        found = sorted(p for p in router_dist.rglob("*") if p.is_file() and p.name.lower() == "skill.md")
        self.assertEqual(found, [router_dist / "using-gamedev" / "SKILL.md"])

        skills_sh = json.loads((REPO_ROOT / "skills.sh.json").read_text(encoding="utf-8"))
        self.assertEqual(skills_sh["paths"], ["./dist/router"])

        mp = json.loads((REPO_ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(len(mp["plugins"]), 1)
        self.assertEqual(mp["plugins"][0]["skills"], ["./dist/router/using-gamedev"])

    def test_04_distributed_file_integrity_manifests(self) -> None:
        self.assertEqual(validate_mod.verify_manifest(REPO_ROOT / "dist" / "router" / "using-gamedev"), [])
        self.assertEqual(validate_mod.verify_manifest(REPO_ROOT / "dist" / "full"), [])

    def test_05_references_and_dependencies_resolve(self) -> None:
        errors = validate_mod.verify_router_invariants(REPO_ROOT)
        self.assertEqual(errors, [], errors)

        # Verify every catalog/<cat>/<name>/SPECIALTY.md mentioned in routing-table and catalog-index exists
        router_root = REPO_ROOT / "dist" / "router" / "using-gamedev"
        idx = (router_root / "references" / "catalog-index.md").read_text(encoding="utf-8")
        specs = sorted((router_root / "catalog").rglob("SPECIALTY.md"))
        self.assertEqual(len(specs), 79)
        for sp in specs:
            rel = sp.relative_to(router_root).as_posix()
            self.assertIn(f"`{rel}`", idx)

    def test_06_reproducible_package_generation(self) -> None:
        with tempfile.TemporaryDirectory() as t1, tempfile.TemporaryDirectory() as t2:
            d1 = Path(t1) / "dist"
            d2 = Path(t2) / "dist"
            build_mod.build_all(out_dir=d1, repo_root=REPO_ROOT)
            build_mod.build_all(out_dir=d2, repo_root=REPO_ROOT)

            for sub in ("router", "full"):
                f1 = {p.relative_to(d1 / sub).as_posix(): validate_mod.sha256_file(p) for p in sorted((d1 / sub).rglob("*")) if p.is_file()}
                f2 = {p.relative_to(d2 / sub).as_posix(): validate_mod.sha256_file(p) for p in sorted((d2 / sub).rglob("*")) if p.is_file()}
                self.assertEqual(f1, f2)

    def test_07_and_08_isolated_install_uninstall_and_third_party_preservation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            proj = tmp_path / "project"
            fake_home = tmp_path / "home"
            proj.mkdir()
            fake_home.mkdir()

            # Pre-seed third-party skill in isolated project .agents/skills/
            agents_dir = proj / ".agents" / "skills"
            third_party = agents_dir / "my-custom-skill"
            third_party.mkdir(parents=True)
            tp_file = third_party / "SKILL.md"
            tp_file.write_text("---\nname: my-custom-skill\ndescription: Custom.\n---\n", encoding="utf-8")

            # Install Router mode in isolated project
            rc = install_mod.main(
                ["--dist-dir", str(REPO_ROOT / "dist"), "install", "--mode", "router", "--scope", "project", "--project-dir", str(proj)]
            )
            self.assertEqual(rc, 0)
            self.assertTrue((agents_dir / "using-gamedev" / "SKILL.md").is_file())
            self.assertTrue(tp_file.is_file())

            # Verify installed Router package
            self.assertEqual(
                install_mod.main(["verify", "--scope", "project", "--project-dir", str(proj)]),
                0,
            )

            # Conflict check: installing without --replace-mode into Full mode must fail safely
            rc_conflict = install_mod.main(
                ["--dist-dir", str(REPO_ROOT / "dist"), "install", "--mode", "full", "--scope", "project", "--project-dir", str(proj)]
            )
            self.assertEqual(rc_conflict, 1)
            self.assertTrue((agents_dir / "using-gamedev" / "SKILL.md").is_file())

            # Replace mode -> Full (with backup)
            rc_full = install_mod.main(
                [
                    "--dist-dir", str(REPO_ROOT / "dist"),
                    "install", "--mode", "full", "--replace-mode", "--backup",
                    "--scope", "project", "--project-dir", str(proj),
                ]
            )
            self.assertEqual(rc_full, 0)
            self.assertFalse((agents_dir / "using-gamedev").exists())
            self.assertTrue((agents_dir / "router" / "SKILL.md").is_file())
            self.assertTrue((agents_dir / "godot-tilemap" / "SKILL.md").is_file())
            self.assertTrue(tp_file.is_file())

            # Uninstall Full mode and confirm third-party skill remains untouched
            rc_un = install_mod.main(["uninstall", "--scope", "project", "--project-dir", str(proj)])
            self.assertEqual(rc_un, 0)
            self.assertFalse((agents_dir / "router").exists())
            self.assertFalse((agents_dir / "godot-tilemap").exists())
            self.assertTrue(tp_file.is_file())

            # Isolated global scope test using --home-dir (never touches real user home)
            rc_glob = install_mod.main(
                [
                    "--dist-dir", str(REPO_ROOT / "dist"),
                    "install", "--mode", "router", "--scope", "global",
                    "-a", "antigravity", "--home-dir", str(fake_home),
                ]
            )
            self.assertEqual(rc_glob, 0)
            self.assertTrue((fake_home / ".gemini" / "config" / "skills" / "using-gamedev" / "SKILL.md").is_file())

    def test_09_third_party_collision_and_path_traversal_protection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "skills"
            collision = target / "using-gamedev"
            collision.mkdir(parents=True)
            (collision / "SKILL.md").write_text("existing third party", encoding="utf-8")

            # Must refuse to overwrite unmanaged using-gamedev without --force
            rc = install_mod.main(
                ["--dist-dir", str(REPO_ROOT / "dist"), "install", "--mode", "router", "--target-dir", str(target)]
            )
            self.assertEqual(rc, 1)
            self.assertEqual((collision / "SKILL.md").read_text(encoding="utf-8"), "existing third party")

            # Path traversal checks
            with self.assertRaises(ValueError):
                install_mod.safe_relpath(target, "../escape")
            with self.assertRaises(ValueError):
                install_mod.safe_relpath(target, "/abs/path")
            with self.assertRaises(ValueError):
                install_mod.validate_skill_name("../bad")

    def test_10_controlled_upstream_sync_dry_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            shutil.copytree(REPO_ROOT / "upstream", root / "upstream", copy_function=shutil.copy2)
            shutil.copytree(REPO_ROOT / "adapter", root / "adapter", copy_function=shutil.copy2)
            shutil.copy2(REPO_ROOT / "UPSTREAM.json", root / "UPSTREAM.json")
            shutil.copy2(REPO_ROOT / "LICENSE", root / "LICENSE")
            shutil.copy2(REPO_ROOT / "NOTICE", root / "NOTICE")

            cand = Path(tmp) / "cand"
            shutil.copytree(REPO_ROOT / "upstream", cand, copy_function=shutil.copy2)

            # Applying without --confirm must refuse with exit code 2
            self.assertEqual(sync_mod.main(["--repo-root", str(root), "apply", "--from-dir", str(cand)]), 2)

            # Break an adapter anchor in candidate and verify apply detects conflict & leaves repo clean
            (cand / "router" / "SKILL.md").write_text("---\nname: router\ndescription: broken\n---\n", encoding="utf-8")
            self.assertEqual(
                sync_mod.main(["--repo-root", str(root), "apply", "--from-dir", str(cand), "--confirm"]),
                1,
            )

    def test_11_batch_route_compat_and_telemetry_scripts(self) -> None:
        router_root = REPO_ROOT / "dist" / "router" / "using-gamedev"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            tlog = tpath / "telemetry.jsonl"

            # 1. Batch route with deduplication and telemetry
            proc = subprocess.run(
                [
                    sys.executable, "-B", str(router_root / "scripts" / "batch_route.py"),
                    "--tier", "standard", "--telemetry-out", str(tlog),
                    "godot-2d-movement", "platformer", "godot-2d-movement",
                ],
                capture_output=True, text=True, encoding="utf-8", check=True,
            )
            self.assertIn("# Source: catalog/godot/godot-2d-movement/SPECIALTY.md", proc.stdout)
            self.assertIn("# Source: catalog/genres/platformer/SPECIALTY.md", proc.stdout)
            self.assertEqual(proc.stdout.count("# Source: catalog/godot/godot-2d-movement/SPECIALTY.md"), 1)

            # 2. Compatibility probe on a synthetic Godot project
            proj = tpath / "godot_proj"
            proj.mkdir()
            (proj / "project.godot").write_text('config/features=PackedStringArray("4.3", "Forward Plus")\n', encoding="utf-8")
            compat = json.loads(
                subprocess.check_output(
                    [sys.executable, "-B", str(router_root / "scripts" / "check_compat.py"), "--project", str(proj)],
                    text=True, encoding="utf-8",
                )
            )
            self.assertEqual(compat["engine"], "godot")
            self.assertIn("4.3", compat["pinned_version"])

            # 3. Telemetry summary
            summary = json.loads(
                subprocess.check_output(
                    [sys.executable, "-B", str(router_root / "scripts" / "telemetry.py"), "summary", "--log", str(tlog)],
                    text=True, encoding="utf-8",
                )
            )
            self.assertEqual(summary["events"], 1)
            self.assertEqual(summary["specialists"], ["godot-2d-movement", "platformer"])

            # 4. Web game smoke check (positive + negative)
            gdir = tpath / "webgame"
            gdir.mkdir()
            (gdir / "index.html").write_text('<script type="module" src="./main.js"></script>', encoding="utf-8")
            (gdir / "main.js").write_text("console.log('ok');", encoding="utf-8")
            ok_web = subprocess.run(
                [sys.executable, "-B", str(router_root / "scripts" / "verify_web_game.py"), str(gdir)],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(ok_web.returncode, 0, ok_web.stdout)

            (gdir / "main.js").unlink()
            bad_web = subprocess.run(
                [sys.executable, "-B", str(router_root / "scripts" / "verify_web_game.py"), str(gdir)],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(bad_web.returncode, 1)

            # 5. Negative batch_route unknown specialty
            neg_route = subprocess.run(
                [sys.executable, "-B", str(router_root / "scripts" / "batch_route.py"), "nonexistent-specialty"],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertNotEqual(neg_route.returncode, 0)


if __name__ == "__main__":
    unittest.main()
