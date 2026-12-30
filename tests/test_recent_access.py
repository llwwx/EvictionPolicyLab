"""Regressions for recent access."""

import json
import unittest
from pathlib import Path

from evictionpolicylab import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"


def example(name="recent_access"):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))


class RecentAccessTests(unittest.TestCase):
    def test_published_report_and_input_stability(self):
        data = example()
        self.assertEqual(analyze(data, ROOT), example("recent_access.report"))
        self.assertEqual(data, example())

    def test_touch_changes_tie_break(self):
        data = example()
        report = analyze(data, ROOT)
        decision = report["details"]["events"][-1]["eviction_trace"]
        self.assertEqual(
            decision, [{"id": "b", "priority": 1, "last_access": 2, "freed_tokens": 2}]
        )
        del data["events"][1]["touch"]
        self.assertFalse(analyze(data, ROOT)["ok"])

    def test_priority_and_protection_take_precedence(self):
        data = example()
        a, b = data["events"][0]["add"]
        a["priority"] = 0
        b["pinned"] = True
        got = analyze(data, ROOT)
        self.assertEqual(got["details"]["events"][1]["evicted"], ["a"])
        a["pinned"] = True
        self.assertEqual(analyze(data, ROOT)["details"]["events"][1]["evicted"], ["c"])

    def test_repeated_access_is_ordered(self):
        data = example()
        data["events"][1]["touch"] = ["a", "a", "b"]
        got = analyze(data, ROOT)["details"]["events"][1]
        self.assertEqual(got["eviction_trace"][0]["last_access"], 4)
        self.assertEqual(got["evicted"], ["a"])

    def test_touch_requires_an_active_chunk_and_explicit_policy(self):
        data = example()
        for mode in ("oldest", None, "other"):
            with self.assertRaises(ValueError):
                analyze(dict(data, tie_break=mode), ROOT)
        for bad in (["c"], [None], "a"):
            data["events"][1]["touch"] = bad
            with self.assertRaises(ValueError):
                analyze(data, ROOT)
        data["events"][1].update(remove=["a"], touch=["a"])
        with self.assertRaises(ValueError):
            analyze(data, ROOT)
