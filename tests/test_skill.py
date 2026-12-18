"""Offline checks using a disposable copy of the folding stand example."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "team.py"


class StandTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="project-architecture-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "stand"
        self.team = self.root / "项目架构" / "team.json"
        self.team.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / "examples" / "stand" / "项目架构" / "team.json", self.team)
        self.baseline = ROOT / "examples" / "stand" / "baseline.json"

    def run_cli(self, command, *args, exit_code=0):
        result = subprocess.run(
            [sys.executable, "-B", SCRIPT, command, self.team, *args],
            capture_output=True, encoding="utf-8", check=False,
        )
        self.assertEqual(result.returncode, exit_code, result.stderr or result.stdout)
        return json.loads(result.stdout)

    def test_assistant_vs_owner(self):
        result = self.run_cli("route", "查一下转轴的图纸版次")
        self.assertEqual((result["entry"], result["owner"]), ("01.01", "01"))
        self.assertFalse(result["needs_review"])
        self.assertFalse(result["sent"])

    def test_multiple_roles_and_unknown_task(self):
        self.assertTrue(self.run_cli("route", "核对间隙和开合力")["needs_review"])
        self.assertEqual(self.run_cli("route", "核对包装颜色")["entry"], "00")

    def test_role_transfer(self):
        change = self.run_cli("compare", "--baseline", self.baseline)
        self.assertEqual(change["review"], ["role:records"])
        self.assertTrue(change["version_advanced"])
        self.assertTrue(self.run_cli("route", "原始记录", "--baseline", self.baseline)["needs_review"])

    def test_safe_apply(self):
        plan = self.run_cli("plan")
        self.assertEqual(set(plan["files"].values()), {"missing"})
        self.assertFalse((self.root / ".codex").exists())
        self.assertEqual(set(self.run_cli("apply")["files"].values()), {"created"})
        self.assertEqual(set(self.run_cli("apply")["files"].values()), {"ok"})
        self.assertTrue(self.run_cli("verify")["verified"])
        card = self.root / ".codex" / "agents" / "design.toml"
        card.write_bytes(b"# hand edit\n")
        self.run_cli("apply", exit_code=2)
        self.assertEqual(card.read_bytes(), b"# hand edit\n")
        self.assertFalse(self.run_cli("verify", exit_code=1)["verified"])

    def test_missing_evidence(self):
        team = json.loads(self.team.read_text(encoding="utf-8"))
        team["nodes"][1]["refs"] = ["missing.md"]
        self.team.write_text(json.dumps(team), encoding="utf-8")
        self.assertTrue(self.run_cli("route", "间隙")["needs_review"])
        self.assertEqual(self.run_cli("apply")["unavailable_refs"], ["missing.md"])
        self.run_cli("verify", exit_code=1)

    def test_layout_does_not_modify_a_conversation(self):
        live = self.root / "threads.json"
        inventory = {"project_id": "folding-stand-demo", "threads": []}
        live.write_text(json.dumps(inventory), encoding="utf-8")
        view = self.run_cli("layout", "--live", live)
        self.assertFalse(view["executed"])
        self.assertTrue(all(item["action"] == "unbound" for item in view["plan"]))
        inventory["project_id"] = "different-project"
        live.write_text(json.dumps(inventory), encoding="utf-8")
        self.run_cli("layout", "--live", live, exit_code=2)

    def test_preview_preserves_titles_and_blocks_partial_reordering(self):
        demo = ROOT / "examples" / "stand" / "preview.py"
        for extra in (False, True):
            with self.subTest(extra=extra):
                result = subprocess.run(
                    [sys.executable, "-B", demo] + (["--extra"] if extra else []),
                    capture_output=True, encoding="utf-8", check=True,
                )
                preview = json.loads(result.stdout)
                self.assertFalse(preview["executed"])
                self.assertEqual(preview["plan"][0]["action"], "preserve")
                self.assertEqual(len(preview["plan"]), 5)
                expected = ["demo-stand-extra"] if extra else []
                self.assertEqual(preview["unassigned"], expected)
                self.assertEqual(len(preview["adjacent_moves"]), 0 if extra else 4)


if __name__ == "__main__":
    unittest.main()
