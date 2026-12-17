"""Tests for skills/agent-memory-audit/scripts/scan_memory.py."""
import ast
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCANNER = ROOT / "skills" / "agent-memory-audit" / "scripts" / "scan_memory.py"
SECRET = "sk-test-DO-NOT-PRINT-1234567890abcdef"

spec = importlib.util.spec_from_file_location("scan_memory", SCANNER)
scan_memory = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scan_memory)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class ScannerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "repo"
        write(self.root / "app" / "memory.py", (
            "import redis\n"
            "from mem0 import Memory\n"
            f"API_KEY = '{SECRET}'  # history.append(x)\n"
            "history.append(msg)\n"
            "hits = store.similarity_search(q, k=4)\n"
            "db.execute('DELETE FROM memories WHERE user_id = ?', (u,))\n"
            "system_prompt = f'Notes: {memories}'\n"
        ))
        write(self.root / ".env", f"OPENAI_API_KEY={SECRET}\nhistory.append(x)\n")
        write(self.root / ".git" / "config", "history.append(x)\n")
        write(self.root / "node_modules" / "lib" / "index.js", "history.push(x); redis.get(k)\n")
        write(self.root / "AGENTS.md", "Agent instructions\n")
        (self.root / "blob.py").write_bytes(b"history.append(x)\0\0binary")

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, path):
        out = subprocess.run([sys.executable, str(SCANNER), str(path)], capture_output=True, text=True, check=True)
        return out.stdout, json.loads(out.stdout)

    def test_finds_each_category(self):
        _, result = self.run_cli(self.root)
        found = {(m["file"], m["category"], m["pattern"]) for m in result["matches"]}
        for expected in [
            ("app/memory.py", "store_client", "redis"),
            ("app/memory.py", "memory_library", "mem0"),
            ("app/memory.py", "history", "history_append"),
            ("app/memory.py", "vector", "vector_query"),
            ("app/memory.py", "delete", "sql_delete"),
            ("app/memory.py", "prompt_assembly", "memory_in_prompt"),
            ("AGENTS.md", "instruction_file", "agents.md"),
        ]:
            self.assertIn(expected, found)

    def test_reports_line_numbers(self):
        _, result = self.run_cli(self.root)
        lines = {m["line"] for m in result["matches"] if m["pattern"] == "sql_delete"}
        self.assertEqual(lines, {6})

    def test_skips_git_dependencies_env_and_binaries(self):
        _, result = self.run_cli(self.root)
        files = {m["file"] for m in result["matches"]}
        self.assertFalse(any(f.startswith((".git/", "node_modules/")) or f in (".env", "blob.py") for f in files))
        self.assertEqual(result["skipped"]["env"], 1)
        self.assertEqual(result["skipped"]["binary_or_large"], 1)

    def test_never_prints_line_contents(self):
        stdout, _ = self.run_cli(self.root)
        self.assertNotIn(SECRET, stdout)
        self.assertNotIn("DELETE FROM memories", stdout)

    def test_does_not_follow_symlinks_outside_root(self):
        outside = Path(self.tmp.name) / "outside"
        write(outside / "secret_memory.py", "history.append(x)\n")
        try:
            os.symlink(outside / "secret_memory.py", self.root / "linked_file.py")
            os.symlink(outside, self.root / "linked_dir", target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("this platform does not allow creating symlinks")
        _, result = self.run_cli(self.root)
        files = {m["file"] for m in result["matches"]}
        self.assertNotIn("linked_file.py", files)
        self.assertFalse(any(f.startswith("linked_dir/") for f in files))
        self.assertEqual(result["skipped"]["symlink_outside_root"], 1)

    def test_skips_its_own_installed_copy(self):
        for skills_dir in (".agents/skills", ".claude/skills"):
            write(self.root / skills_dir / "agent-memory-audit" / "references" / "checks.md", "history.append(x)\n")
        _, result = self.run_cli(self.root)
        self.assertFalse(any("agent-memory-audit/" in m["file"] for m in result["matches"]))

    def test_rejects_missing_path(self):
        out = subprocess.run([sys.executable, str(SCANNER), str(self.root / "nope")], capture_output=True, text=True)
        self.assertEqual(out.returncode, 2)

    def test_uses_no_network_or_third_party_modules(self):
        tree = ast.parse(SCANNER.read_text(encoding="utf-8"))
        imported = {alias.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
        imported |= {node.module.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        self.assertLessEqual(imported, {"json", "os", "re", "sys"})

    def test_locates_planted_flaw_sites_in_vulnerable_fixture(self):
        result = scan_memory.scan(ROOT / "examples" / "vulnerable-support-agent")
        categories = {m["category"] for m in result["matches"] if m["file"] == "agent.py"}
        self.assertLessEqual({"vector", "history", "delete", "prompt_assembly", "store_client"}, categories)


if __name__ == "__main__":
    unittest.main()
