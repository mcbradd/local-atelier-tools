"""Validate local scene measurements against five production principles."""
import argparse
import json
import math
from pathlib import Path
import re
import sys

PRINCIPLES = ("water", "contact", "lighting", "effects", "detail")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key {key!r}")
        result[key] = value
    return result


def read(path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
    except (ValueError, OSError, RecursionError) as error:
        raise ValueError(f"{path}: {error}") from error


def exact_keys(value, expected, path):
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected an object")
    missing = set(expected) - value.keys()
    extra = value.keys() - set(expected)
    if missing or extra:
        raise ValueError(f"{path}: missing {sorted(missing)}, unexpected {sorted(extra)}")


def identifier(value, path):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise ValueError(f"{path}: expected letters, digits, hyphens or underscores")
    return value


def description(value, path):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{path}: expected a nonempty description")


def number(value, path):
    if type(value) is int or (type(value) is float and math.isfinite(value)):
        return value
    raise ValueError(f"{path}: expected a finite number")


def limits(checks, path):
    if not isinstance(checks, list) or not checks:
        raise ValueError(f"{path}: expected at least one check")
    bounds = {}
    for index, check in enumerate(checks):
        item = f"{path}[{index}]"
        if not isinstance(check, dict) or not {"min", "max"} & check.keys():
            raise ValueError(f"{item}: expected min, max or both")
        exact_keys(check, {"metric"} | (check.keys() & {"min", "max"}), item)
        metric = identifier(check["metric"], f"{item}.metric")
        if metric in bounds:
            raise ValueError(f"{item}: duplicate metric {metric}")
        low = number(check["min"], f"{item}.min") if "min" in check else None
        high = number(check["max"], f"{item}.max") if "max" in check else None
        if low is not None and high is not None and low > high:
            raise ValueError(f"{item}: min exceeds max")
        bounds[metric] = (low, high)
    return bounds


def scene_rules(scene, index):
    path = f"contract.scenes[{index}]"
    exact_keys(scene, {"id", "principles"}, path)
    name = identifier(scene["id"], f"{path}.id")
    principles = scene["principles"]
    exact_keys(principles, PRINCIPLES, name)
    rules = {}
    for key, rule in principles.items():
        item = f"{name}.{key}"
        if isinstance(rule, dict) and "reason" in rule:
            exact_keys(rule, {"reason"}, item)
            description(rule["reason"], f"{item}.reason")
            continue
        exact_keys(rule, {"intent", "checks"}, item)
        description(rule["intent"], f"{item}.intent")
        rules[key] = limits(rule["checks"], f"{item}.checks")
    if not rules:
        raise ValueError(f"{name}: at least one principle must apply")
    return name, rules


def validate(contract, evidence):
    """Validate two decoded objects and return counts for a successful review."""
    for name, document in (("contract", contract), ("evidence", evidence)):
        exact_keys(document, {"version", "scenes"}, name)
        if type(document["version"]) is not int or document["version"] != 1:
            raise ValueError(f"{name}.version: expected integer 1")
    scenes = contract["scenes"]
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("contract.scenes: expected at least one scene")
    rules = {}
    for index, scene in enumerate(scenes):
        name, active = scene_rules(scene, index)
        if name in rules:
            raise ValueError(f"Duplicate scene {name}")
        rules[name] = active

    measured = evidence["scenes"]
    exact_keys(measured, rules, "evidence.scenes")
    checks = exemptions = 0
    failures = []
    for name, active in rules.items():
        exact_keys(measured[name], active, name)
        exemptions += len(PRINCIPLES) - len(active)
        for principle, bounds in active.items():
            path = f"{name}.{principle}"
            values = measured[name][principle]
            exact_keys(values, bounds, path)
            for metric, (low, high) in bounds.items():
                item = f"{path}.{metric}"
                value = number(values[metric], item)
                if low is not None and value < low:
                    failures.append(f"{item}: {value} below min {low}")
                if high is not None and value > high:
                    failures.append(f"{item}: {value} above max {high}")
                checks += 1
    if failures:
        raise ValueError("\n".join(failures))
    return {"scenes": len(rules), "checks": checks, "exemptions": exemptions}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contract", type=Path, help="Scene intentions, limits and exemptions")
    parser.add_argument("evidence", type=Path, help="Measured values for applicable principles")
    args = parser.parse_args()
    try:
        result = validate(read(args.contract), read(args.evidence))
    except ValueError as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
