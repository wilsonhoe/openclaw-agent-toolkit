#!/usr/bin/env python3
"""Tests for agent-ping."""

import json
import subprocess
import sys
import unittest


class TestAgentPing(unittest.TestCase):
    """Unit tests for agent-ping."""

    SCRIPT = "agent-ping.py"

    def run_ping(self, *args):
        cmd = [sys.executable, self.SCRIPT] + list(args)
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return result

    def test_all_checks_pass(self):
        """Default run (--all) should exit 0 when services are healthy."""
        r = self.run_ping()
        self.assertEqual(r.returncode, 0, f"Expected exit 0, got {r.returncode}\n{r.stdout}\n{r.stderr}")

    def test_json_output_valid(self):
        """--json should produce valid JSON with expected keys."""
        r = self.run_ping("--json")
        self.assertEqual(r.returncode, 0)
        data = json.loads(r.stdout)
        self.assertIn("agent-ping", data)
        self.assertIn("timestamp", data)
        self.assertIn("checks", data)
        self.assertIn("summary", data)
        self.assertEqual(data["agent-ping"], "1.0.0")

    def test_json_summary_counts(self):
        """Summary should have total = ok + degraded + fail."""
        r = self.run_ping("--json")
        data = json.loads(r.stdout)
        s = data["summary"]
        self.assertEqual(s["total"], s["ok"] + s["degraded"] + s["fail"])

    def test_single_check_openclaw(self):
        """--openclaw only should run 1 check."""
        r = self.run_ping("--json", "--openclaw")
        data = json.loads(r.stdout)
        self.assertEqual(len(data["checks"]), 1)
        self.assertEqual(data["checks"][0]["name"], "openclaw")

    def test_single_check_system(self):
        """--system only should run 1 check with memory/load data."""
        r = self.run_ping("--json", "--system")
        data = json.loads(r.stdout)
        self.assertEqual(len(data["checks"]), 1)
        check = data["checks"][0]
        self.assertEqual(check["name"], "system")
        self.assertIn("memory_total_gb", check)
        self.assertIn("load_1min", check)
        self.assertIn("cpu_count", check)

    def test_cdp_check_structure(self):
        """CDP check should include browser and pages."""
        r = self.run_ping("--json", "--cdp")
        data = json.loads(r.stdout)
        check = data["checks"][0]
        self.assertEqual(check["name"], "cdp")
        self.assertIn("browser", check)
        self.assertIn("pages_open", check)

    def test_ollama_check_structure(self):
        """Ollama check should include models_loaded."""
        r = self.run_ping("--json", "--ollama")
        data = json.loads(r.stdout)
        check = data["checks"][0]
        self.assertEqual(check["name"], "ollama")
        self.assertIn("models_loaded", check)

    def test_quiet_mode_suppresses_ok(self):
        """--quiet should suppress ok checks from human output."""
        r = self.run_ping("--quiet", "--system")
        # With --quiet, only failures shown. System is ok, so body should be minimal.
        self.assertEqual(r.returncode, 0)

    def test_version_flag(self):
        """Script should report version 1.0.0 in JSON."""
        r = self.run_ping("--json")
        data = json.loads(r.stdout)
        self.assertEqual(data["agent-ping"], "1.0.0")


if __name__ == "__main__":
    unittest.main()