#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.9"
# ///
"""check_harness.py — Check that Claude Code and GitHub Copilot CLI would load the plugin and each of its skills.

Usage:
    uv run build/check_harness.py [plugin/okf-builder]

Runs `uvx --python 3.13 skillevaluator==1.0.1 harness-check <plugin dir> --json <tmp>/harness.json` in a temporary
directory of its own, so nothing is written in the checkout, and reads `harness_compatibility` from that file: one
entry per target (the plugin and each skill) and harness, each with a `status` of `loads`, `degraded` or `not_loaded`.

The targets expected are the plugin and every <plugin dir>/skills/*/SKILL.md on disk. It fails, with one line per
problem and exit 1, when an expected target is missing from the JSON, when a target has no `claude-code` or no
`copilot-cli` entry, or when a target is not `loads` in either of them, naming the target, the harness, the status
and each finding's id and message; when uvx exits non-zero or writes no JSON, it fails with the command's output.
Otherwise it prints one line per target that is not `loads` in each other harness the tool covers, then the count
of targets that load, and exits 0. Only the JSON decides: the tool exits 0 when a target does not load.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

PIN = "skillevaluator==1.0.1"
REQUIRED = ("claude-code", "copilot-cli")
PLUGIN_SUFFIX = " (plugin)"


def target_name(key: str) -> str:
    """A key of harness_compatibility is a target's absolute path, with ' (plugin)' after the plugin's."""
    if key.endswith(PLUGIN_SUFFIX):
        return Path(key[: -len(PLUGIN_SUFFIX)]).name + PLUGIN_SUFFIX
    return Path(key).name


def expected_targets(plugin: Path) -> list[str]:
    return [plugin.name + PLUGIN_SUFFIX] + sorted(p.parent.name for p in plugin.glob("skills/*/SKILL.md"))


def read(report: object, expected: list[str]) -> tuple[list[str], list[str]]:
    """The problems and the notes of a harness-check JSON report, for the targets expected."""
    compat = report.get("harness_compatibility") if isinstance(report, dict) else None
    if not isinstance(compat, dict):
        return ["harness: the JSON holds no harness_compatibility"], []
    entries = {target_name(k): v for k, v in compat.items()}
    problems, notes = [], []
    for target in expected:
        if target not in entries:
            problems.append(f"harness: {target} is missing from the JSON")
            continue
        listed = entries[target] if isinstance(entries[target], list) else []
        by_harness = {e.get("harness"): e for e in listed if isinstance(e, dict)}
        for harness in REQUIRED:
            entry = by_harness.get(harness)
            if entry is None:
                problems.append(f"harness: {target} has no {harness} entry")
            elif entry.get("status") != "loads":
                findings = "; ".join(f"{f.get('id')}: {f.get('message')}" for f in entry.get("findings") or [])
                problems.append(f"harness: {target} is {entry.get('status')} in {harness}"
                                + (f" ({findings})" if findings else ""))
        for harness, entry in sorted(by_harness.items(), key=lambda item: str(item[0])):
            if harness in REQUIRED:
                continue
            if entry.get("status") != "loads":
                notes.append(f"harness: {target} is {entry.get('status')} in {harness}")
    return problems, notes


def verdict(report: object, plugin: Path) -> tuple[list[str], int]:
    """The lines to print and the exit code for a harness-check JSON report on the plugin directory given."""
    expected = expected_targets(plugin)
    problems, notes = read(report, expected)
    if problems:
        return problems, 1
    return notes + [f"harness: {len(expected)} targets load in {' and '.join(REQUIRED)}"], 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    plugin = Path(args[0] if args else "plugin/okf-builder").resolve()
    if not (plugin / "skills").is_dir():
        print(f"harness: no skills/ under {plugin}")
        return 1
    with tempfile.TemporaryDirectory(prefix="okf-harness-") as tmp:
        out = Path(tmp) / "harness.json"
        cmd = ["uvx", "--python", "3.13", PIN, "harness-check", str(plugin), "--json", str(out)]
        try:
            proc = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True)
        except FileNotFoundError:
            print("harness: uvx is not on PATH")
            return 1
        if proc.returncode != 0 or not out.is_file():
            print(f"harness: {' '.join(cmd)} exited {proc.returncode}" + ("" if out.is_file() else ", no JSON written"))
            print((proc.stdout + proc.stderr).strip())
            return 1
        try:
            report = json.loads(out.read_text(encoding="utf-8"))
        except ValueError as e:
            print(f"harness: {out.name} is not JSON ({e})")
            return 1
    lines, code = verdict(report, plugin)
    for line in lines:
        print(line)
    return code


if __name__ == "__main__":
    sys.exit(main())
