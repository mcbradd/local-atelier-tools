"""Exercise the documented contract with synthetic measurements."""
from copy import deepcopy
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from scripts.principles import validate


class Principles(unittest.TestCase):
    def setUp(self):
        guide = Path("agents/local-atelier/SKILL.md").read_text(encoding="utf8")
        examples = re.findall(r"Example (?:contract|evidence)\.json\n\n\x60\x60\x60json\n(.*?)\n\x60\x60\x60", guide, re.S)
        self.contract, self.evidence = map(json.loads, examples)
        self.scene = self.contract["scenes"][0]
        self.rules = self.scene["principles"]
        self.values = self.evidence["scenes"]["dock"]

    def check(self):
        return validate(self.contract, self.evidence)

    def test_inclusive_bounds_and_multiple_scenes(self):
        self.values["water"]["gap_mm"] = 0
        self.values["lighting"]["clipped_percent"] = 1
        self.values["detail"]["width_range_mm"] = 4
        second = deepcopy(self.scene)
        second["id"] = "dock-2"
        second["principles"]["contact"] = {
            "intent": "Hold the railing",
            "checks": [{"metric": "gap_mm", "max": 2}, {"metric": "slip-mm", "max": 1}],
        }
        self.contract["scenes"].append(second)
        values = deepcopy(self.values)
        values["contact"] = {"gap_mm": 2, "slip-mm": 1}
        values["water"]["gap_mm"] = 8
        self.evidence["scenes"]["dock-2"] = values
        self.assertEqual(self.check(), {"scenes": 2, "checks": 10, "exemptions": 1})

    def test_reports_failures_together(self):
        self.values["water"]["gap_mm"] = -1
        self.values["effects"]["delay_frames"] = 2
        with self.assertRaisesRegex(ValueError, r"(?s)dock.water.gap_mm.*below.*dock.effects.delay_frames.*above"):
            self.check()

    def test_required_and_unexpected_fields(self):
        for mapping in (self.contract, self.evidence, self.scene, self.rules,
                        self.rules["water"], self.rules["water"]["checks"][0],
                        self.evidence["scenes"], self.values, self.values["water"]):
            with self.subTest(mapping=mapping):
                mapping["other"] = 1
                with self.assertRaises(ValueError):
                    self.check()
                del mapping["other"]
                key = next(iter(mapping))
                value = mapping.pop(key)
                with self.assertRaises(ValueError):
                    self.check()
                mapping[key] = value
        self.values["contact"] = {}
        with self.assertRaisesRegex(ValueError, "unexpected.*contact"):
            self.check()

    def test_invalid_rules(self):
        for rule in (None, [], {"reason": " "}, {"reason": "dry", "checks": []},
                     {"intent": "", "checks": []}, {"intent": "water", "checks": []},
                     {"intent": "water", "checks": [{"metric": "gap_mm"}]},
                     {"intent": "water", "checks": [{"metric": "gap_mm", "min": 9, "max": 8}]},
                     {"intent": "water", "checks": [{"metric": "gap_mm", "min": 0}] * 2}):
            with self.subTest(rule=rule):
                self.rules["water"] = rule
                with self.assertRaises(ValueError):
                    self.check()
        for key in self.rules:
            self.rules[key] = {"reason": "No relevant object"}
        with self.assertRaisesRegex(ValueError, "at least one principle"):
            self.check()

    def test_invalid_numbers_and_identifiers(self):
        for value in (None, True, "2", float("inf"), float("-inf"), float("nan"), [], {}):
            for mapping, key in ((self.rules["water"]["checks"][0], "min"), (self.values["water"], "gap_mm")):
                with self.subTest(value=value, key=key):
                    old = mapping[key]
                    mapping[key] = value
                    with self.assertRaisesRegex(ValueError, "finite number"):
                        self.check()
                    mapping[key] = old
        for name in ("", "two words", "a.b", "a/b", 3):
            self.scene["id"] = name
            with self.assertRaises(ValueError):
                self.check()

    def test_versions_and_scenes(self):
        for version in (True, 1.0, 0, "1"):
            self.contract["version"] = version
            with self.assertRaises(ValueError):
                self.check()
        self.contract["version"] = 1
        self.contract["scenes"].append(deepcopy(self.scene))
        with self.assertRaisesRegex(ValueError, "Duplicate scene"):
            self.check()
        self.contract["scenes"] = []
        with self.assertRaises(ValueError):
            self.check()

    def test_both_cli_entry_points(self):
        with TemporaryDirectory() as temp:
            contract = Path(temp, "contract.json")
            evidence = Path(temp, "evidence.json")
            contract.write_text(json.dumps(self.contract), encoding="utf-8-sig")
            for command in (["atelier.py", "principles"], ["scripts/principles.py"]):
                args = [sys.executable, *command, contract, evidence]
                evidence.write_text(json.dumps(self.evidence), encoding="utf8")
                result = subprocess.run(args, capture_output=True, check=True)
                self.assertEqual(json.loads(result.stdout), self.check())
                for broken in ('{"version":1,"version":1}', '{"version":', '{"version":1,"scenes":null}'):
                    evidence.write_text(broken, encoding="utf8")
                    result = subprocess.run(args, capture_output=True)
                    self.assertEqual(result.returncode, 1)
                    self.assertFalse(result.stdout)
                    self.assertNotIn(b"Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
