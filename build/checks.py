#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.9"
# dependencies = ["pyyaml"]
# ///
"""checks.py — Every check of `just test`, one named step each.

Usage:
    uv run build/checks.py [STEP ...]    every step in order, or only the steps named
    uv run build/checks.py --list        the steps, in order, with what each checks

Each step runs the scripts as a person would, through `uv run`, and fails on the first exit code or assertion
that differs from what it expects. Steps write only to one temporary directory per run, removed at the end,
and to dist/, which the exporters own. The m365 step builds dist/m365/, which builtin-profile and m365-agent read.
Prints one line per result and exits 1 on the first failing step.
"""
from __future__ import annotations

import argparse
import ast
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = Path("plugin/okf-builder")
REF = PLUGIN / "skills" / "okf-standard"
S = REF / "scripts"
EX = Path("examples/knowledge")
FIXTURES = Path("examples/fixtures")
M365 = Path("dist/m365/package/skills")
SCRIPTS = ("okf_init", "okf_index", "okf_lint", "okf_profile", "okf_migrate", "okf_audit", "okf_projection",
           "okf_obsidian", "okf_close", "okf_viewer")
CLOSING = FIXTURES / "closing-instance" / "knowledge"
# The note that replaces okf-distill's Closing mode in the M365 package, exactly
M365_NO_CLOSING = ("## Closing mode\n\nClosing an operational instance is not available in Microsoft 365 Copilot: it needs "
                   "okf_close.py, which this package does not ship. Close the instance from Claude Code or from the GitHub "
                   "Copilot pack.\n")
INIT = ("--title", "T", "--description", "D", "--actor", "human:test")
# check_skills.py's last line when every skill passes, whole (build/check_skills.py)
SKILLS_CHECKED = ("{n} skills: frontmatter valid, descriptions within limits, in the third person and without angle "
                  "brackets or straight double quotes")
LIVE = "okf-live"
INIT_RENAME = ("When the setup is written, pass on its last line to the person: Obsidian names the vault after its "
               "folder, so 'Rename vault' renames `knowledge/` on disk and must not be used; to undo it, rename the "
               "folder back to `knowledge`.")


class Fail(Exception):
    pass


def expect(cond: object, message: str) -> None:
    if not cond:
        raise Fail(message)


def run(*args: object, ok: tuple[int, ...] = (0,)) -> str:
    cmd = [str(a) for a in args]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if proc.returncode not in ok:
        output = (proc.stdout + proc.stderr).strip()
        raise Fail(f"{' '.join(cmd)} exited {proc.returncode}\n{output[-3000:]}")
    return proc.stdout


def uv(script: Path, *args: object, ok: tuple[int, ...] = (0,)) -> str:
    return run("uv", "run", "-q", script, *args, ok=ok)


def last_line(text: str) -> str:
    lines = [line for line in text.splitlines() if line.strip()]
    return lines[-1] if lines else ""


def lint(bundle: Path, *flags: str, script: Path = S / "okf_lint.py", zero_errors: bool = False) -> None:
    """Lint must exit 0; with zero_errors, its summary must also say 0 errors."""
    summary = last_line(uv(script, bundle, *flags))
    if zero_errors:
        expect(" 0 errors" in summary, f"{bundle}: {summary}")
    print(summary)


def lint_allowing(bundle: Path, allowed: frozenset[str] = frozenset()) -> None:
    """Spec-only lint judged by its JSON findings, not its exit code: no error, and every warning's code in allowed.
    Fails naming the bundle and each refused finding with its code and path."""
    report = json.loads(uv(S / "okf_lint.py", bundle, "--no-profile", "--json", ok=(0, 1)))
    refused = [f for f in report["findings"] if f["level"] != "WARN" or f["code"] not in allowed]
    expect(not refused, f"{bundle}: lint findings not allowed (allowed warnings: {', '.join(sorted(allowed)) or 'none'}):\n"
           + "\n".join(f"  {f['level']} {f['code']} {f['path']}: {f['message']}" for f in refused))
    print(f"{bundle}: {report['errors']} errors · {report['warnings']} warnings, "
          f"allowed warnings: {', '.join(sorted(allowed)) or 'none'}")


def text(path: Path) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


# --------------------------------------------------------------------------
# Steps, in the order they run
# --------------------------------------------------------------------------
def unit(tmp: Path) -> None:
    """each script's inline tests (uv run --with pytest <script> --test)"""
    for name in SCRIPTS:
        out = run("uv", "run", "-q", "--with", "pytest", S / f"{name}.py", "--test")
        print(f"{name}.py: {last_line(out).strip('= ')}")


def init_02(tmp: Path) -> None:
    """init 0.2 (profile knowledge/3.0), then index --check and lint --strict"""
    k = tmp / "init-0.2" / "knowledge"
    uv(S / "okf_init.py", "--root", k.parent, *INIT)
    uv(S / "okf_index.py", k, "--check")
    lint(k, "--strict")
    for d in ("base/decisions", "base/policies", "base/questions", "fragments"):
        expect((k / d).is_dir(), f"init did not create {d}/")
    expect((k / "project.md").is_file(), "init did not create project.md")
    expect((k / "projections" / ".gitkeep").is_file(), "init did not create projections/.gitkeep")
    expect("knowledge/3.0" in (k / "index.md").read_text(encoding="utf-8"), "index.md does not declare knowledge/3.0")
    expect(not (k / "decisions").exists(), "init created decisions/ outside base/")


GUIDE = "OKF-WRITING-GUIDE.md"
# The line between a concept template's frontmatter and its first heading that points to the guide, exactly
GUIDE_POINTER = ("{{How to write this concept: OKF-WRITING-GUIDE.md, in the okf-standard skill's references. "
                 "Delete this line.}}")
# The note of each section of a decision (SDR-0028 decision 4), exactly, in the order of the sections
DECISION_NOTES = {
    "Context": ("The forces that make a decision needed now, in one paragraph. Then a worked example, before and after. "
                "Not how the decision was reached: that is in the source fragment."),
    "Decision": "What is decided, as numbered points, each one sentence a reader can act on.",
    "Alternatives considered": "One row per option really weighed, with the reason it lost in a phrase.",
    "Consequences": "What changes for the reader. One line each: positive, accepted debt, follow-up.",
    "Related": "Links only, one per line.",
}
# Each entry of the guide's section 6, in its order, with the concept templates whose notes it gives
GUIDE_ENTRIES = {
    "Decision and Architecture Decision": ("decision.md", "adr.md"), "API": ("api.md",),
    "Architecture View": ("architecture-view.md",), "Attested Computation": ("computation.md",),
    "Metric": ("metric.md",), "Open Question": ("open-question.md",), "Playbook": ("playbook.md",),
    "Policy": ("policy.md",), "Project": ("project.md",), "Reference": ("reference.md",), "Runbook": ("runbook.md",),
    "System": ("system.md",), "Table": ("table.md",), "Term": ("term.md",),
}
# The heading of the guide's section that gives the notes of each type's template
GUIDE_BY_TYPE = "## 6. By concept type"
# The skills that write or verify a concept, each of which names the guide
GUIDE_SKILLS = ("okf-capture", "okf-distill", "okf-review", "okf-standard")
# A note: one {{...}} on a line of its own, with no "|" and no "}}" inside it
NOTE_RE = re.compile(r"^\{\{((?:(?!\}\})[^|])*)\}\}$")
# A line of a guide entry: the section's name in bold, then its note
GUIDE_NOTE_RE = re.compile(r"^- \*\*([^*]+)\*\*: (.+)$")


def guide_entries(path: Path) -> dict[str, dict[str, str]]:
    """The entries of the guide's section 6, in order: each ### heading with its notes, section by section. An entry
    runs to the next ### or ## heading or the end of the file; each of its lines is blank or one "- **<Section>**:
    <note>" line, and no heading or section appears twice."""
    lines = text(path).splitlines()
    expect(lines.count(GUIDE_BY_TYPE) == 1, f"{path}: no single {GUIDE_BY_TYPE!r} heading")
    entries: dict[str, dict[str, str]] = {}
    current = None
    for line in lines[lines.index(GUIDE_BY_TYPE) + 1:]:
        if line.startswith("## "):
            break
        if line.startswith("### "):
            current = line[4:]
            expect(current not in entries, f"{path}: section 6 has the entry ### {current} twice")
            entries[current] = {}
        elif current is not None and line:
            m = GUIDE_NOTE_RE.match(line)
            expect(m, f"{path}: entry ### {current} has a line that is not '- **<Section>**: <note>': {line!r}")
            expect(m.group(1) not in entries[current], f"{path}: entry ### {current} names # {m.group(1)} twice")
            entries[current][m.group(1)] = m.group(2)
    return entries


def template_notes(path: Path, notes: dict[str, str]) -> None:
    """The template has frontmatter, the guide's pointer once, as its first body line, and the # sections of notes, read
    as lint reads headings (none inside a code fence or an HTML comment). Each section holds exactly one line that is
    wholly a {{...}} outside a code fence, as lint reads a placeholder or as NOTE_RE reads a note (which allows a lone
    brace inside): its note, in its strict form, the line after
    its heading and a blank line, followed by a blank line or the end of the section, and equal to its note in notes."""
    sys.path.insert(0, str(ROOT / S))
    from okf_common import PLACEHOLDER_RE, body_sections, scan_body, split_frontmatter

    raw, body = split_frontmatter(text(path))
    expect(raw is not None, f"{path}: no frontmatter: the template does not open with a '---' line closed by another")
    expect(text(path).count(GUIDE_POINTER) == 1 and body.startswith(f"\n{GUIDE_POINTER}\n\n# "),
           f"{path}: the pointer to the guide is not the one line between the frontmatter and the first heading")
    lines = body.splitlines()
    scanned = scan_body(lines)
    sections = [s for s in body_sections(lines) if s.level == 1]
    headings = [s.title for s in sections]
    expect(headings == list(notes), f"{path}: sections {headings}, expected {list(notes)}")
    for s in sections:
        heading, section = s.title, lines[s.line + 1:s.end]
        found = [line for line, b in zip(section, scanned[s.line + 1:s.end])
                 if not b.code and (PLACEHOLDER_RE.fullmatch(b.text.strip()) or NOTE_RE.match(b.text.strip()))]
        expect(len(found) == 1,
               f"{path}: section # {heading} has {len(found)} lines that are wholly a placeholder, not one note: {found}")
        expect(section[:2] == ["", found[0]] and NOTE_RE.match(found[0]),
               f"{path}: section # {heading} does not have its note, with no indent, trailing space or '|', as the line "
               f"after its heading and a blank line: {found[0]!r}")
        expect(section[2:3] in ([], [""]),
               f"{path}: section # {heading} has no blank line under its note: {section[2:3]}")
        got = NOTE_RE.match(found[0]).group(1)
        expect(got == notes[heading], f"{path}: section # {heading} has the note {got!r}, not {notes[heading]!r}")


def writing_guide(tmp: Path) -> None:
    """OKF-WRITING-GUIDE.md's section 6 lists its 14 entries in order; each concept template, in the plugin and in the
    root copy, has the pointer to the guide and one note per section equal to its guide entry's, decision.md and
    adr.md also to DECISION_NOTES, and holds no {{ once each one-line placeholder is filled; okf-capture,
    okf-distill, okf-review and okf-standard name the guide"""
    entries = guide_entries(REF / "references" / GUIDE)
    expect(list(entries) == list(GUIDE_ENTRIES),
           f"{GUIDE}: section 6 has the entries {list(entries)}, expected {list(GUIDE_ENTRIES)}")
    names = [name for files in GUIDE_ENTRIES.values() for name in files]
    for path in (p for name in names for p in (REF / "templates" / name, Path("templates") / name)):
        filled = re.sub(r"\{\{(.*?)\}\}", "Text.", text(path))
        left = [line for line in filled.splitlines() if "{{" in line]
        expect(not left, f"{path}: a placeholder or note is not on one line, so {{{{ is left once each one-line "
                         f"placeholder is filled: {left}")
    for name in GUIDE_ENTRIES["Decision and Architecture Decision"]:
        for path in (REF / "templates" / name, Path("templates") / name):
            template_notes(path, DECISION_NOTES)
    for heading, files in GUIDE_ENTRIES.items():
        for path in (p for name in files for p in (REF / "templates" / name, Path("templates") / name)):
            template_notes(path, entries[heading])
    print(f"{GUIDE}: section 6 lists {len(entries)} entries; {len(names)} templates: the pointer to the guide, and "
          f"one note per section equal to the guide's (decision.md and adr.md also to DECISION_NOTES)")
    missing = [s for s in GUIDE_SKILLS if GUIDE not in text(PLUGIN / "skills" / s / "SKILL.md")]
    expect(not missing, f"SKILL.md does not name {GUIDE}: {', '.join(missing)}")
    print(f"{', '.join(GUIDE_SKILLS)} name {GUIDE}")


def _place(path: Path) -> str:
    """A path as a message names it: relative to the repository when inside it, else whole."""
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def guide_beside_standard(root: Path) -> int:
    """Each OKF-STANDARD.md under root, or in a zip under it or root itself a zip, has OKF-WRITING-GUIDE.md beside it, byte for byte the
    source; returns how many places carry it."""
    import zipfile

    source = (ROOT / REF / "references" / GUIDE).read_bytes()
    places = 0
    for p in sorted(root.rglob("*")) if root.is_dir() else [root]:
        if p.name == "OKF-STANDARD.md":
            guide = p.with_name(GUIDE)
            expect(guide.is_file() and guide.read_bytes() == source,
                   f"{_place(guide)}: missing or not byte for byte the source")
            places += 1
        elif p.suffix == ".zip":
            with zipfile.ZipFile(p) as zf:
                names = set(zf.namelist())
                for n in sorted(names):
                    if n.rsplit("/", 1)[-1] == "OKF-STANDARD.md":
                        g = n[:-len("OKF-STANDARD.md")] + GUIDE
                        expect(g in names and zf.read(g) == source,
                               f"{_place(p)}:{g}: missing or not byte for byte the source")
                        places += 1
    expect(places, f"{_place(root)} carries no OKF-STANDARD.md")
    return places


def guide_planted(tmp: Path, skill: Path, name: str) -> None:
    """guide_beside_standard on copies of the okf-standard skill at skill, in a directory and inside a zip: the copy
    as built passes, and the guide removed or altered by one byte fails with the message naming the place, exactly."""
    import zipfile

    def removed(guide: Path) -> None:
        guide.unlink()

    def altered(guide: Path) -> None:
        data = guide.read_bytes()
        guide.write_bytes(bytes([data[0] ^ 1]) + data[1:])

    for case, plant in (("as built", None), ("removed", removed), ("altered", altered)):
        base = tmp / f"guide-planted-{name}" / case.replace(" ", "-")
        copy = base / "dir" / "okf-standard"
        shutil.copytree(ROOT / skill, copy)
        if plant:
            plant(copy / "references" / GUIDE)
        archive = base / "okf-standard.zip"
        with zipfile.ZipFile(archive, "w") as zf:
            for f in sorted(copy.rglob("*")):
                if f.is_file():
                    zf.write(f, f.relative_to(copy.parent))
        for where, root, place in (("directory", base / "dir", str(copy / "references" / GUIDE)),
                                   ("zip", archive, f"{archive}:okf-standard/references/{GUIDE}")):
            if plant is None:
                expect(guide_beside_standard(root) == 1, f"guide_beside_standard fails on the copy as built ({where})")
                continue
            try:
                guide_beside_standard(root)
            except Fail as e:
                want = f"{place}: missing or not byte for byte the source"
                expect(str(e) == want, f"the guide {case} ({where}): the check says {str(e)!r}, not {want!r}")
            else:
                raise Fail(f"guide_beside_standard passes with the guide {case} ({where})")
    print(f"guide_beside_standard passes on {skill} copied as built, and fails naming the place with the guide "
          "removed or altered by one byte, in a directory and in a zip")


def decision_template(tmp: Path) -> None:
    """templates/decision.md filled in as DEC-0001 of a fresh bundle: no {{ left and its empty Alternatives considered
    row filled (PLACEHOLDER_LEFT), its frontmatter whole, lint --strict with no finding, and listed under # Decisions of base/decisions/index.md. That no text of a note or of the pointer
    is left is the writing-guide step's: it checks each one sits whole inside one {{...}}, which filling replaces"""
    k = tmp / "decision-template" / "knowledge"
    uv(S / "okf_init.py", "--root", k.parent, *INIT)
    fill = {"nnnn": "0001", "title": "How we work", "one_sentence_description": "The team works in pairs.",
            "tags": "team", "actor": "human:test", "now": "2026-11-14T00:00:00Z"}
    filled = re.sub(r"\{\{(.*?)\}\}", lambda m: fill.get(m.group(1), "Text."), text(REF / "templates" / "decision.md"))
    expect("{{" not in filled, f"decision.md filled in still holds a placeholder:\n{filled}")
    rel = "base/decisions/DEC-0001-how-we-work.md"
    filled = filled.replace("| | | | |", "| Every hour | Fresher data | Overloads the ledger | Peak load |")
    (k / rel).write_text(filled.replace(": ...", ": none."), encoding="utf-8")
    fm = yaml.safe_load(filled.split("---\n")[1])
    fm["generated"]["at"] = str(fm["generated"]["at"])
    want = {"type": "Decision", "title": "DEC-0001: How we work", "description": "The team works in pairs.",
            "tags": ["decision", "team"], "status": "draft", "decision_id": "DEC-0001", "decision_status": "proposed",
            "supersedes": None, "superseded_by": None,
            "generated": {"by": "human:test", "at": "2026-11-14 00:00:00+00:00"}, "sources": []}
    expect(fm == want, f"decision.md filled in gives the frontmatter {fm}")
    uv(S / "okf_index.py", k)
    report = json.loads(uv(S / "okf_lint.py", k, "--strict", "--json", ok=(0, 1)))
    expect(report["findings"] == [], json.dumps(report["findings"], indent=2))
    index = (k / "base" / "decisions" / "index.md").read_text(encoding="utf-8")
    listed = ("# Decisions\n\n* [DEC-0001: How we work](DEC-0001-how-we-work.md) - The team works in pairs. "
              "_(draft)_\n")
    expect(listed in index, f"base/decisions/index.md does not list the decision under # Decisions:\n{index}")
    print("decision.md filled in: decision_id DEC-0001, lint --strict finds nothing, listed under # Decisions")


def init_01(tmp: Path) -> None:
    """init 0.1, then lint --strict"""
    root = tmp / "init-0.1"
    uv(S / "okf_init.py", "--root", root, *INIT, "--okf-version", "0.1")
    lint(root / "knowledge", "--strict")


def google_fixtures(tmp: Path) -> None:
    """Google's fixtures pass spec-only lint: v0.1 with no finding, v0.2 with no error and STALE as its only warning"""
    lint_allowing(FIXTURES / "google-crypto-bitcoin-v0.1")
    lint_allowing(FIXTURES / "google-acme-retail-v0.2", frozenset({"STALE"}))


def migration(tmp: Path) -> None:
    """migration 0.1→0.2 with no finding, and round trip 0.2→0.1→0.2 with no error and STALE as its only warning"""
    m1, m2, m3 = tmp / "m1", tmp / "m2", tmp / "m3"
    uv(S / "okf_migrate.py", FIXTURES / "google-crypto-bitcoin-v0.1", "--to", "0.2", "--out", m1)
    lint(m1, "--no-profile", "--strict")
    expect("**Migration**" in (m1 / "log.md").read_text(encoding="utf-8"), "0.1→0.2 wrote no Migration log entry")
    uv(S / "okf_migrate.py", FIXTURES / "google-acme-retail-v0.2", "--to", "0.1", "--keep-extensions", "--out", m2)
    lint(m2, "--no-profile")
    uv(S / "okf_migrate.py", m2, "--to", "0.2", "--out", m3, "--force")
    lint_allowing(m3, frozenset({"STALE"}))


def profile_migration(tmp: Path) -> None:
    """profile migration knowledge/2.0→3.0 of the frozen fixture: 0 errors, and its 10 known warnings
    (BROKEN_LINK and VERIFIED_STALE on ADR-0001, STALE, SECTION_EMPTY x2 and PLACEHOLDER_LEFT x5 on project.md)"""
    p3 = tmp / "p3"
    uv(S / "okf_migrate.py", FIXTURES / "knowledge-2.0", "--profile", "knowledge/3.0", "--out", p3)
    lint(p3, zero_errors=True)
    expect((p3 / "base" / "decisions").is_dir() and not (p3 / "decisions").exists(), "decisions/ not moved under base/")
    expect("knowledge/3.0" in (p3 / "index.md").read_text(encoding="utf-8"), "index.md does not declare knowledge/3.0")
    expect("**Migration**" in (p3 / "log.md").read_text(encoding="utf-8"), "2.0→3.0 wrote no Migration log entry")


def m365(tmp: Path) -> None:
    """M365 export: within the companion limit, okf-capture carrying decision.md and okf-distill pointing to that
    copy, each exported skill self-contained, its okf_migrate.py migrating
    the knowledge/2.0 fixture, its okf_projection.py checking the example bundle's two projections, lag-alert-summary and
    onboarding-brief, with their three PROJ_REF_DRAFT warnings whole (exit 0, 1 with --strict), and req-0001's handoff
    with no findings, its okf-init
    shipping a running okf_obsidian.py whose last line is the 'Rename vault' warning and carrying step 7's sentence
    on it, as the source does, and its okf-lint reporting the fragment and question codes; its okf-review
    carrying the note in place of the review page item, okf_viewer named nowhere in the package, and the export
    stopping on okf_viewer planted; OKF-WRITING-GUIDE.md beside each OKF-STANDARD.md, the check failing on a planted
    copy, okf-standard's inventory block naming the guide, and the skills and standalone zips that write or verify a
    concept naming it; the agent package naming the guide nowhere, its okf-capture and templates writing each section
    from its note, its okf-capture carrying the guide's eight style rules and its okf-review saying where they are,
    the check failing on a rule the package does not follow, and the export stopping on the guide's name planted;
    okf-live built with 0 companions"""
    built = run("python3", "build/export_m365.py").splitlines()
    expect(f"skill {LIVE}: 0 companions" in built, f"the M365 export does not print 'skill {LIVE}: 0 companions'")
    init, migrate, lint_skill = M365 / "okf-init" / "scripts", M365 / "okf-migrate" / "scripts", M365 / "okf-lint"
    root = tmp / "m365"
    uv(init / "okf_init.py", "--root", root, *INIT)
    lint(root / "knowledge", "--strict", script=init / "okf_lint.py")
    p3 = tmp / "m365-p3"
    uv(migrate / "okf_migrate.py", FIXTURES / "knowledge-2.0", "--profile", "knowledge/3.0", "--out", p3)
    lint(p3, script=migrate / "okf_lint.py", zero_errors=True)

    sibling = {p.stem for p in (ROOT / S).glob("*.py")}
    for d in sorted((ROOT / M365).glob("*/scripts")):
        for py in sorted(d.glob("*.py")):
            nodes = list(ast.walk(ast.parse(py.read_text(encoding="utf-8"))))
            mods = {n.module for n in nodes if isinstance(n, ast.ImportFrom) and n.module} | {
                a.name for n in nodes if isinstance(n, ast.Import) for a in n.names}
            missing = sorted(m + ".py" for m in mods & sibling if not (d / f"{m}.py").is_file())
            expect(not missing, f"{py.relative_to(ROOT)} imports {', '.join(missing)}, which its skill does not ship")
    uv(M365 / "okf-index" / "scripts" / "okf_index.py", root / "knowledge", "--check")
    print("each exported script ships the scripts it imports; exported okf_index.py checks a fresh bundle")
    for skill in ("okf-capture", "okf-fragment", "okf-distill"):
        expect("scripts/okf_migrate.py" in text(M365 / skill / "SKILL.md")
               and (ROOT / M365 / skill / "scripts" / "okf_migrate.py").is_file(),
               f"{skill}: names okf_migrate.py but does not ship it")
    expect("(okf-projection skill) scripts/okf_projection.py" in text(M365 / "okf-distill" / "SKILL.md")
           and not (ROOT / M365 / "okf-distill" / "scripts" / "okf_projection.py").exists(),
           "okf-distill: does not point to okf-projection's okf_projection.py")
    companions = {skill: len([f for f in (ROOT / M365 / skill).rglob("*") if f.is_file() and f.name != "SKILL.md"])
                  for skill in ("okf-capture", "okf-distill")}
    expect(companions == {"okf-capture": 20, "okf-distill": 20},
           f"companion files {companions}: okf-capture and okf-distill each ship 20")
    expect("`templates/decision.md`" in text(M365 / "okf-capture" / "SKILL.md")
           and (ROOT / M365 / "okf-capture" / "templates" / "decision.md").is_file(),
           "okf-capture: names decision.md but does not ship it")
    expect("`(okf-capture skill) templates/decision.md`" in text(M365 / "okf-distill" / "SKILL.md")
           and not (ROOT / M365 / "okf-distill" / "templates" / "decision.md").exists(),
           "okf-distill: does not point to okf-capture's decision.md")
    print("companion files", companions, "; okf-capture ships decision.md and okf-distill points to it")
    print(guide_beside_standard(ROOT / "dist" / "m365"), f"places in dist/m365 carry {GUIDE} beside OKF-STANDARD.md, "
          "byte for byte the source")
    guide_planted(tmp, M365 / "okf-standard", "m365")
    _m365_inventory(M365 / "okf-standard" / "SKILL.md")
    _guide_named_by(M365, "dist/m365/skills", [Path("dist/m365/skills") / f"{s}.zip" for s in GUIDE_SKILLS])
    projection = M365 / "okf-projection" / "scripts" / "okf_projection.py"
    expect((ROOT / projection).is_file(), "okf-projection: does not ship okf_projection.py")
    report = json.loads(uv(projection, EX, "--json"))
    slugs = [p["slug"] for p in report["projections"]]
    expect(slugs == EX_PROJECTIONS, slugs)
    expect(report["findings"] == EX_DRAFT_REFS, report["findings"])
    uv(projection, EX, "--strict", ok=(1,))
    req = json.loads(uv(projection, EX / _EX_OPEN, "--json"))
    expect([p["slug"] for p in req["projections"]] == ["handoff"] and req["findings"] == [], req)
    print("exported okf_projection.py checks", slugs, f"with their {len(EX_DRAFT_REFS)} PROJ_REF_DRAFT warnings "
          f"(exit 0, 1 with --strict), and {_EX_OPEN}'s handoff with no findings")

    expect("scripts/okf_obsidian.py" in text(M365 / "okf-init" / "SKILL.md")
           and (ROOT / init / "okf_obsidian.py").is_file(), "okf-init: names okf_obsidian.py but does not ship it")
    viewer = tmp / "m365-obsidian"
    shutil.copytree(root / "knowledge", viewer)
    out = uv(init / "okf_obsidian.py", viewer)
    for f in (".obsidian/app.json", ".obsidian/.gitignore", "knowledge.base"):
        expect((viewer / f).is_file(), f"exported okf_obsidian.py did not write {f}")
    warned = ("Obsidian names the vault after its folder: 'Rename vault' would rename m365-obsidian/ on disk. Do not "
              "use it; to undo it, rename the folder back to m365-obsidian.")
    expect(last_line(out) == warned, f"exported okf_obsidian.py's last line is {last_line(out)!r}, not {warned!r}")
    print("exported okf_obsidian.py writes the viewer setup and ends with the 'Rename vault' warning")
    _init_rename({"source": PLUGIN / "skills" / "okf-init" / "SKILL.md", "Cowork package": M365 / "okf-init" / "SKILL.md"})

    q = tmp / "m365-questions"
    shutil.copytree(root / "knowledge", q)
    gen = "generated: { by: human:test, at: 2026-11-02T00:00:00Z }\n"
    (q / "fragments" / "2026-11-02-meeting.md").write_text(
        "---\ntype: Knowledge Fragment\ntitle: M\ndescription: M.\nparticipants: [Alice]\n"
        f"distillation_status: done\n{gen}---\n\n# Record\n\nText.\n", encoding="utf-8")
    for slug, title, status, body in (("who", "Q", "closed", "Who?"), ("whom", "A", "answered", "Whom?")):
        (q / "base" / "questions" / f"{slug}.md").write_text(
            f"---\ntype: Open Question\ntitle: {title}\ndescription: {title}.\nowner: human:test\n"
            f"question_status: {status}\nasked_in: /fragments/2026-11-02-meeting.md\n{gen}---\n\n"
            f"# Question\n\n{body}\n", encoding="utf-8")
    found = {f["code"] for f in json.loads(uv(lint_skill / "scripts" / "okf_lint.py", q, "--json", ok=(0, 1)))["findings"]}
    wanted = {"FRAGMENT_NO_FIELD", "BAD_ACTOR", "BAD_DISTILLATION_STATUS", "BAD_QUESTION_STATUS", "QUESTION_NO_ANSWER"}
    expect(wanted <= found, f"exported okf-lint missed {sorted(wanted - found)}")
    print("exported okf-lint reports", ", ".join(sorted(wanted)))

    sys.path.insert(0, str(ROOT / "build"))
    import export_m365

    expect(export_m365.M365_NO_CLOSING == M365_NO_CLOSING, f"M365_NO_CLOSING is {export_m365.M365_NO_CLOSING!r}")
    shipped = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "dist" / "m365").rglob("okf_close.py"))
    expect(not shipped, f"okf_close.py reaches the M365 package: {shipped}")
    distill = text(M365 / "okf-distill" / "SKILL.md")
    at = distill.find("\n## Closing mode\n") + 1
    expect(at > 0, "the exported okf-distill has no Closing mode note")
    end = distill.find("\n## ", at)
    section = distill[at:end + 1 if end >= 0 else len(distill)]
    expect(section.rstrip() + "\n" == M365_NO_CLOSING, f"the exported Closing mode is {section!r}")
    rest = distill[:at] + distill[at + len(section):]
    for leak in ("okf_close", "## Closing mode", export_m365.CLOSING_ROUTING.strip()):
        expect(leak not in rest, f"the exported okf-distill still holds {leak!r} outside its note")

    def description(md: str) -> str:
        return yaml.safe_load(md.split("---\n")[1])["description"]

    source = description(text(PLUGIN / "skills" / "okf-distill" / "SKILL.md"))
    expect(export_m365.CLOSING_DESCRIPTION in source, "the source okf-distill description has no closing sentence")
    expect(description(distill) == source.replace(export_m365.CLOSING_DESCRIPTION, ""),
           f"the exported okf-distill description is {description(distill)!r}")
    print("exported okf-distill: no okf_close.py, its Closing mode replaced by the note, its description without closing")

    expect(export_m365.M365_NO_VIEWER == M365_NO_VIEWER, f"M365_NO_VIEWER is {export_m365.M365_NO_VIEWER!r}")
    _review_note(M365 / "okf-review" / "SKILL.md", M365_NO_VIEWER)
    leaks = names_viewer(ROOT / "dist" / "m365")
    expect(not leaks, f"dist/m365 names okf_viewer: {leaks}")
    expect(export_m365.AGENT_VIEWER in text(PLUGIN / "agents" / "knowledge-architect.md"),
           "the source agent does not name the Knowledge Viewer's script in the part the M365 package removes")
    agent_md = PLUGIN / "agents" / "knowledge-architect.md"
    planted_agent = tmp / "planted-agent.md"
    planted_agent.write_text(text(agent_md).replace("# Limits\n", "# Limits\n\nRun okf_viewer.py.\n"), encoding="utf-8")
    for where, plant in _viewer_plants():
        _expect_refused(export_m365, tmp, f"m365-{where}", plant)
    _expect_refused(export_m365, tmp, "m365-agent", lambda plugin: None, agent=planted_agent)
    print("exported okf-review: its review page item replaced by the note; dist/m365 names okf_viewer nowhere, and "
          "the export stops on okf_viewer planted in a skill, in okf-review outside that item or in the agent")
    _agent_without_guide(export_m365, tmp)
    _agent_style_rules(export_m365, tmp)


# The inventory block of the exported okf-standard SKILL.md, exactly: its references/ line names the guide
M365_INVENTORY = """## Where everything is

In this package each skill carries the scripts and templates it uses, in its own `scripts/` and `templates/`. This skill carries only the references:

```
references/OKF-STANDARD.md | OKF-WRITING-GUIDE.md | OKF-COMPATIBILITY.md | OKF-SPEC-v0.1.md | OKF-SPEC-v0.2.md
```
"""
# What the agent package's copies say in place of the guide, exactly
AGENT_CAPTURE_WRITE = "4. **Write** from the template `templates/<type>.md`, each section from the note in its template:"
AGENT_POINTER = ("{{How to write this concept: write each section from its note, the line in double braces under its "
                 "heading, and replace the note with the section's text. Delete this line.}}")


def _m365_inventory(skill_md: Path) -> None:
    """The exported okf-standard SKILL.md holds one inventory block, from its heading to its closing fence, equal to
    M365_INVENTORY."""
    body = text(skill_md)
    heading = "## Where everything is\n"
    expect(body.count(heading) == 1, f"{skill_md}: holds {body.count(heading)} inventory headings, not one")
    at = body.index(heading)
    fence = body.index("```\n", at)
    end = body.index("```\n", fence + 4) + 4
    block = body[at:end]
    expect(block == M365_INVENTORY, f"{skill_md}: its inventory block is {block!r}, not {M365_INVENTORY!r}")
    print(f"{skill_md}: its inventory block names {GUIDE} in references/")


def _guide_named_by(skills: Path, label: str, zips: list[Path]) -> None:
    """okf-capture, okf-distill, okf-review and okf-standard name the guide in skills and in each of zips' SKILL.md."""
    import zipfile

    missing = [s for s in GUIDE_SKILLS if GUIDE not in text(skills / s / "SKILL.md")]
    for z in zips:
        with zipfile.ZipFile(ROOT / z) as zf:
            if GUIDE not in zf.read("SKILL.md").decode("utf-8"):
                missing.append(str(z))
    expect(not missing, f"{skills}: these do not name {GUIDE}: {', '.join(missing)}")
    print(f"{', '.join(GUIDE_SKILLS)} name {GUIDE} in {skills}" + (f" and {label}/*.zip" if zips else ""))


def _agent_without_guide(exporter, tmp: Path) -> None:
    """The agent package, its directory and its zip, names OKF-WRITING-GUIDE.md nowhere; its okf-capture says to
    write each section from the note in its template and each template's pointer line is AGENT_POINTER; the export
    stops on the guide's name planted in a skill or in the agent."""
    for where in (ROOT / "dist" / "m365" / "agent-package", ROOT / "dist" / "m365" / "okf-knowledge-architect-m365.zip"):
        leaks = files_naming(where, GUIDE.encode())
        expect(not leaks, f"{where.relative_to(ROOT)} names {GUIDE}: {leaks}")
    skills = Path("dist/m365/agent-package/skills")
    capture = text(skills / "okf-capture" / "SKILL.md").splitlines()
    expect(capture.count(AGENT_CAPTURE_WRITE) == 1,
           f"{skills}/okf-capture/SKILL.md does not hold the line {AGENT_CAPTURE_WRITE!r} once")
    templates = sorted((ROOT / skills).glob("*/templates/*.md"))
    pointed = [t for t in templates if exporter.GUIDE_POINTER in text(Path(PLUGIN, "skills", "okf-standard", "templates", t.name))]
    bad = [str(t.relative_to(ROOT)) for t in pointed if text(t).split("---\n", 2)[2].splitlines()[1] != AGENT_POINTER]
    expect(pointed and not bad, f"these agent package templates do not carry {AGENT_POINTER!r} as their pointer: {bad}")
    print(f"the agent package names {GUIDE} nowhere; its okf-capture writes each section from the note in its "
          f"template, and its {len(pointed)} templates with a pointer carry the agent's pointer line")

    def in_skill(plugin: Path) -> None:
        md = plugin / "skills" / "okf-lint" / "SKILL.md"
        md.write_text(md.read_text(encoding="utf-8") + f"\nRead {GUIDE}.\n", encoding="utf-8")

    agent = tmp / "planted-guide-agent.md"
    agent.write_text(text(PLUGIN / "agents" / "knowledge-architect.md").replace("# Limits\n", f"# Limits\n\nRead {GUIDE}.\n"),
                     encoding="utf-8")
    expect(GUIDE in agent.read_text(encoding="utf-8"), "the agent has no # Limits to plant the guide's name in")
    _expect_refused(exporter, tmp, "m365-guide-skill", in_skill, word=GUIDE)
    _expect_refused(exporter, tmp, "m365-guide-agent", lambda plugin: None, agent=agent, word=GUIDE)
    print(f"the export stops on {GUIDE} planted in a skill of the agent package or in the agent")


# A style rule in the guide's section 2: a numbered item at column zero, its text in bold
GUIDE_RULE_RE = re.compile(r"^\d+\. \*\*.+\*\*$")
# The agent package's okf-capture: the lead-in under step 4 and the indentation of the rule lines after it, exactly
AGENT_RULES_LEAD = "   - Every section follows these eight style rules:"
AGENT_RULE_INDENT = "     "
# The agent package's okf-review sentence on what the person checks, exactly
AGENT_REVIEW = ("The person checks each section of each concept against its note in the template of the concept's type, "
                "which the skill that writes that type carries, and checks each concept against the eight style rules, "
                "which okf-capture in this package lists under its step 4.")


def guide_rules(guide: Path) -> list[str]:
    """The style rules of the guide's section 2, from its '## 2. ' heading to the next '## ' heading: each line that
    is a numbered item at column zero with its text in bold, whole."""
    lines = (guide if guide.is_absolute() else ROOT / guide).read_text(encoding="utf-8").splitlines()
    starts = [i for i, line in enumerate(lines) if line.startswith("## 2. ")]
    expect(len(starts) == 1, f"{_place(guide)}: no single '## 2. ' heading")
    rules = []
    for line in lines[starts[0] + 1:]:
        if line.startswith("## "):
            break
        if GUIDE_RULE_RE.match(line):
            rules.append(line)
    expect(len(rules) == 8, f"{_place(guide)}: section 2 holds {len(rules)} style rules, not eight: {rules}")
    return rules


def agent_rules(guide: Path, capture: str, where: str) -> None:
    """capture, the agent package's okf-capture SKILL.md, holds AGENT_RULES_LEAD once, and right after it the guide's
    eight style rules in order, each indented by AGENT_RULE_INDENT and otherwise equal to its line in the guide's
    section 2; a rule that differs or is missing fails naming the rule."""
    rules = guide_rules(guide)
    lines = capture.splitlines()
    expect(lines.count(AGENT_RULES_LEAD) == 1, f"{where}: does not hold the lead-in {AGENT_RULES_LEAD!r} once")
    held = []
    for line in lines[lines.index(AGENT_RULES_LEAD) + 1:]:
        if not line.startswith(AGENT_RULE_INDENT):
            break
        held.append(line[len(AGENT_RULE_INDENT):])
    for i, rule in enumerate(rules):
        got = held[i] if i < len(held) else None
        expect(got == rule, f"{where}: the style rule {rule!r} is not rule line {i + 1} under the lead-in, which is {got!r}")
    expect(len(held) == len(rules), f"{where}: holds {len(held)} lines under the lead-in, not the guide's {len(rules)} rules")


def _agent_style_rules(exporter, tmp: Path) -> None:
    """The agent package's okf-capture, in its directory and in its zip, carries the guide's eight style rules under
    AGENT_RULES_LEAD, and its okf-review holds AGENT_REVIEW once; a rule edited in the guide reaches the package on the
    next export; the check fails naming the rule when the guide changes a rule the package does not follow, when the
    package holds seven, and when a planted exporter drops or alters a rule."""
    import contextlib
    import zipfile

    guide = REF / "references" / GUIDE
    rules = guide_rules(guide)
    apkg = Path("dist/m365/agent-package")
    capture = text(apkg / "skills" / "okf-capture" / "SKILL.md")
    agent_rules(guide, capture, f"{apkg}/skills/okf-capture/SKILL.md")
    zp = ROOT / "dist" / "m365" / "okf-knowledge-architect-m365.zip"
    with zipfile.ZipFile(zp) as zf:
        zipped = zf.read("skills/okf-capture/SKILL.md").decode("utf-8")
        review = zf.read("skills/okf-review/SKILL.md").decode("utf-8")
    agent_rules(guide, zipped, f"{_place(zp)}:skills/okf-capture/SKILL.md")
    for where, md in ((f"{apkg}/skills/okf-review/SKILL.md", text(apkg / "skills" / "okf-review" / "SKILL.md")),
                      (f"{_place(zp)}:skills/okf-review/SKILL.md", review)):
        expect(md.count(AGENT_REVIEW) == 1, f"{where}: does not hold {AGENT_REVIEW!r} once")
    print(f"the agent package's okf-capture carries the guide's {len(rules)} style rules under its step 4, in its "
          "directory and its zip, and its okf-review says the person checks them there")

    def refused(name: str, check, rule: str) -> None:
        try:
            check()
        except Fail as e:
            expect(rule in str(e), f"{name}: the check failed without naming the rule {rule!r}: {e}")
        else:
            raise Fail(f"agent_rules passes with {name}")

    edited = rules[2].replace(".**", ", always.**")
    expect(edited != rules[2], "no rule to edit")
    plugin = tmp / "plugin-m365-rules"
    shutil.copytree(ROOT / PLUGIN, plugin, ignore=shutil.ignore_patterns("__pycache__"))
    planted_guide = plugin / "skills" / "okf-standard" / "references" / GUIDE
    planted_guide.write_text(planted_guide.read_text(encoding="utf-8").replace(rules[2] + "\n", edited + "\n", 1),
                             encoding="utf-8")
    refused("the guide changing a rule the package does not follow",
            lambda: agent_rules(planted_guide, capture, "planted guide"), edited)
    refused("the package holding seven rules",
            lambda: agent_rules(guide, capture.replace(AGENT_RULE_INDENT + rules[4] + "\n", "", 1), "seven rules"),
            rules[4])

    def export(name: str) -> str:
        out = tmp / f"out-m365-{name}"
        with contextlib.redirect_stdout(io.StringIO()):
            exporter.main(["--out", str(out)])
        return text(out / "agent-package" / "skills" / "okf-capture" / "SKILL.md")

    saved = exporter.PLUGIN
    exporter.PLUGIN = plugin
    try:
        rebuilt = export("rules-edited")
    finally:
        exporter.PLUGIN = saved
    agent_rules(planted_guide, rebuilt, "rebuilt from the edited guide")
    expect(AGENT_RULE_INDENT + edited in rebuilt.splitlines(), f"the rebuilt package does not carry {edited!r}")
    print(f"a rule edited in the guide reaches the package on the next export ({edited!r}); the check fails naming "
          "the rule when the guide changes it and the package does not follow, and when the package holds seven")

    read = exporter.style_rules
    for name, planted, rule in (("dropped", lambda g: read(g)[:7], rules[7]),
                                ("altered", lambda g: [r.replace("**", "**Always ", 1) if i == 0 else r
                                                       for i, r in enumerate(read(g))], rules[0])):
        exporter.style_rules = planted
        try:
            built = export(f"rule-{name}")
        finally:
            exporter.style_rules = read
        refused(f"an exporter that {name} a rule", lambda: agent_rules(guide, built, f"rule {name}"), rule)
    print("the check fails naming the rule on an exporter planted to drop a rule or alter one")


# The notes that replace okf-review step 11's review page item in the M365 package and the Copilot pack, exactly
M365_NO_VIEWER = ("    - **A review page private to the person**: the Knowledge Viewer, the review page this channel uses, "
                  "is not available in Microsoft 365 Copilot: this package does not ship the script that builds and "
                  "checks it. Record the person's verification through a structured question, the channel above, or "
                  "run the round from Claude Code.\n")
COPILOT_NO_VIEWER = ("    - **A review page private to the person**: the Knowledge Viewer, the review page this channel "
                     "uses, is not available in this GitHub Copilot pack: the pack does not ship the script that builds "
                     "and checks it. Record the person's verification through a structured question, the channel above, "
                     "or run the round from Claude Code.\n")


# The sentence of okf-review's review page item that keeps a page from naming a commit that does not exist
REVIEW_DIRTY = ("When it reports `(dirty)`, commit the bundle's changes first and build again, so the page names a "
                "commit that exists.")


def review_dirty(skill_md: Path) -> None:
    """okf-review's one review page item holds REVIEW_DIRTY once."""
    sys.path.insert(0, str(ROOT / "build"))
    import export_m365

    items = export_m365.VIEWER_RE.findall(text(skill_md))
    expect(len(items) == 1 and items[0].count(REVIEW_DIRTY) == 1,
           f"{skill_md}: its review page item does not hold {REVIEW_DIRTY!r}")


def names_viewer(root: Path) -> list[str]:
    """The files under root (or root, a file), and the members of the zips among them, that name okf_viewer."""
    return files_naming(root, b"okf_viewer")


def files_naming(root: Path, word: bytes) -> list[str]:
    """The files under root (or root, a file), and the members of the zips among them, that hold word."""
    import zipfile

    found = []
    for p in sorted(root.rglob("*")) if root.is_dir() else [root]:
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix() if root.is_dir() else p.name
        if p.suffix == ".zip":
            with zipfile.ZipFile(p) as zf:
                found += [f"{rel}:{n}" for n in zf.namelist() if word in zf.read(n)]
        elif word in p.read_bytes():
            found.append(rel)
    return found


def _review_note(skill_md: Path, note: str) -> None:
    """The exported okf-review carries the note, once, where the review page item stood: after the structured question
    and before the closing bullets of step 11."""
    review = text(skill_md)
    expect(review.count("**A review page private to the person**") == 1 and
           f"`generated.at`.\n{note}    - If neither channel is available" in review,
           f"{skill_md}: step 11 does not carry the note in place of the review page item")


def _viewer_plants():
    """Each plant of okf_viewer outside the part the exporters replace, on a copy of the plugin."""
    def other_skill(plugin: Path) -> None:
        md = plugin / "skills" / "okf-lint" / "SKILL.md"
        md.write_text(md.read_text(encoding="utf-8") + "\nRun okf_viewer.py.\n", encoding="utf-8")

    def review_outside(plugin: Path) -> None:
        md = plugin / "skills" / "okf-review" / "SKILL.md"
        src = md.read_text(encoding="utf-8")
        step = "12. **Index and validate** after any change:"
        expect(step in src, "okf-review has no step 12 to plant okf_viewer in")
        md.write_text(src.replace(step, step[:-1] + " (okf_viewer.py builds nothing here):"), encoding="utf-8")

    return (("skill", other_skill), ("review", review_outside))


def _expect_refused(exporter, tmp: Path, name: str, plant, agent: Path | None = None, word: str = "okf_viewer") -> None:
    """The exporter, run on a copy of the plugin with word planted, stops the build naming word."""
    import contextlib

    plugin = tmp / f"plugin-{name}"
    shutil.copytree(ROOT / PLUGIN, plugin, ignore=shutil.ignore_patterns("__pycache__"))
    plant(plugin)
    saved = exporter.PLUGIN, getattr(exporter, "AGENT_SRC", None)
    exporter.PLUGIN = plugin
    if agent is not None:
        exporter.AGENT_SRC = agent
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            exporter.main(["--out", str(tmp / f"out-{name}")])
    except SystemExit as e:
        expect(word in str(e.code), f"{name}: the export stopped for another reason: {e.code}")
    else:
        raise Fail(f"{exporter.__name__} exported {word} planted ({name}) without stopping")
    finally:
        exporter.PLUGIN = saved[0]
        if agent is not None:
            exporter.AGENT_SRC = saved[1]


def _angle_bracket_planted(tmp: Path) -> None:
    """check_skills.py refuses an angle bracket in a description, with one line, and never reads the body."""
    def skill(case: str, description: str, body: str) -> Path:
        root = tmp / f"skills-angle-{case}"
        (root / "x").mkdir(parents=True)
        (root / "x" / "SKILL.md").write_text(f"---\nname: x\ndescription: {description}\n---\n{body}\n",
                                             encoding="utf-8")
        return root

    got = uv(Path("build/check_skills.py"), skill("description", "Renders projections/<slug>/ of a bundle.", "Body."),
             ok=(1,))
    expect(got == "x: description holds an angle bracket (<, >)\n", f"angle bracket in the description: {got!r}")
    got = uv(Path("build/check_skills.py"), skill("greater", "Compares a > b.", "Body."), ok=(1,))
    expect(got == "x: description holds an angle bracket (<, >)\n", f"closing angle bracket in the description: {got!r}")
    uv(Path("build/check_skills.py"), skill("body", "Renders the projections/ directory of a bundle.",
                                            "Run it on <bundle>."))
    print("check_skills.py refuses a < and a > planted in a description, each with one line, and passes one in the body")


def _straight_quote_planted(tmp: Path) -> None:
    """check_skills.py refuses a straight double quote in a description with one line, passes a trigger phrase in curly
    quotes even when it holds "we", and never counts the delimiters of a double-quoted YAML scalar."""
    def skill(case: str, description: str) -> Path:
        root = tmp / f"skills-quote-{case}"
        (root / "x").mkdir(parents=True)
        (root / "x" / "SKILL.md").write_text(f"---\nname: x\ndescription: {description}\n---\nBody.\n",
                                             encoding="utf-8")
        return root

    got = uv(Path("build/check_skills.py"), skill("straight", 'Use when the user says "okf ask".'), ok=(1,))
    expect(got == 'x: description holds a straight double quote ("); quote trigger phrases with “ ”\n',
           f"straight double quote in the description: {got!r}")
    uv(Path("build/check_skills.py"), skill("curly", "Use when the user says “what do we know about…”."))
    got = uv(Path("build/check_skills.py"), skill("person", "Reads what we know."), ok=(1,))
    expect(got == "x: description is not in the third person (we)\n", f"first person in the description: {got!r}")
    uv(Path("build/check_skills.py"), skill("delimiters", '"Reads the bundle."'))
    print("check_skills.py refuses a straight double quote planted in a description with one line, passes a curly-quoted "
          "trigger phrase holding 'we' and a double-quoted YAML scalar")


def _init_rename(copies: dict[str, Path]) -> None:
    """okf-init's step 7 carries INIT_RENAME once in each copy."""
    for where, path in copies.items():
        n = text(path).count(INIT_RENAME)
        expect(n == 1, f"okf-init in the {where} ({path}): the 'Rename vault' sentence of step 7 occurs {n} times, "
                       "not once")
    print(f"okf-init: step 7's 'Rename vault' sentence once in the {', '.join(copies)}")


def copilot(tmp: Path) -> None:
    """Copilot pack: every skill exported with its SKILL.md and the @okf agent naming each one; okf-init's step 7
    carrying the 'Rename vault' sentence, as the source does; each SKILL.md's
    frontmatter valid, its description within the limits, in the third person and without angle brackets or straight
    double quotes, the check refusing a < or a > planted in a description and passing one in the body, refusing a
    straight double quote planted in a description and passing a curly-quoted trigger phrase; okf-review's review page item
    replaced by the note, okf_viewer named nowhere in the pack, and the export stopping on okf_viewer planted;
    OKF-WRITING-GUIDE.md beside each OKF-STANDARD.md, the check failing on a planted copy, and the skills that write
    or verify a concept naming it; check_skills.py's last line, on the source and on the pack, the whole count line
    with n the source's skills, okf-live among them"""
    run("python3", "build/export_copilot.py", "--zip")
    pack = ROOT / "dist" / "copilot"
    sys.path.insert(0, str(ROOT / "build"))
    import export_copilot

    expect(export_copilot.COPILOT_NO_VIEWER == COPILOT_NO_VIEWER,
           f"COPILOT_NO_VIEWER is {export_copilot.COPILOT_NO_VIEWER!r}")
    _review_note(pack / ".github" / "skills" / "okf-review" / "SKILL.md", COPILOT_NO_VIEWER)
    for where in (pack, ROOT / "dist" / "okf-copilot-pack.zip"):
        leaks = names_viewer(where)
        expect(not leaks, f"{where.relative_to(ROOT)} names okf_viewer: {leaks}")
    for where, plant in _viewer_plants():
        _expect_refused(export_copilot, tmp, f"copilot-{where}", plant)
    print("exported okf-review: its review page item replaced by the note; the Copilot pack names okf_viewer "
          "nowhere, and the export stops on okf_viewer planted in a skill or in okf-review outside that item")
    src = sorted(p.parent.name for p in (ROOT / PLUGIN / "skills").glob("*/SKILL.md"))
    out = sorted(p.parent.name for p in (pack / ".github" / "skills").glob("*/SKILL.md"))
    expect(out == src, f"exported skills differ: source {src}, pack {out}")
    agent = (pack / ".github" / "agents" / "okf.agent.md").read_text(encoding="utf-8")
    missing = [s for s in src if s not in agent]
    expect(not missing, "okf.agent.md does not name: " + ", ".join(missing))
    expect((pack / "AGENTS.okf.md").is_file(), "the pack has no AGENTS.okf.md")
    print("copilot pack:", len(out), "skills, all named by the @okf agent")
    _init_rename({"source": PLUGIN / "skills" / "okf-init" / "SKILL.md",
                  "Copilot pack": Path("dist/copilot/.github/skills/okf-init/SKILL.md")})
    for where in (pack, ROOT / "dist" / "okf-copilot-pack.zip"):
        carried = guide_beside_standard(where)
        print(f"{where.relative_to(ROOT)}: {carried} place(s) carry {GUIDE} beside OKF-STANDARD.md, byte for byte the source")
    guide_planted(tmp, pack / ".github" / "skills" / "okf-standard", "copilot")
    _guide_named_by(pack / ".github" / "skills", "", [])
    expect(LIVE in src, f"{LIVE} is not among the skills of {PLUGIN / 'skills'}: {src}")
    checked = SKILLS_CHECKED.format(n=len(src))
    for skills in (ROOT / PLUGIN / "skills", pack / ".github" / "skills"):
        line = last_line(uv(Path("build/check_skills.py"), skills))
        expect(line == checked, f"check_skills.py on {skills.relative_to(ROOT)}: {line!r}, not {checked!r}")
        print(line)
    _angle_bracket_planted(tmp)
    _straight_quote_planted(tmp)


def builtin_profile(tmp: Path) -> None:
    """the built-in Domain Profile matches §4 of the standard and is inlined byte for byte in each exported
    okf_profile.py (reads the m365 step's output)"""
    print(last_line(uv(S / "okf_profile.py", "--check-builtin", REF / "references" / "OKF-STANDARD.md")))
    src = (ROOT / REF / "profiles" / "knowledge-3.0.md").read_bytes()
    exported = sorted((ROOT / "dist" / "m365").glob("*/skills/*/scripts/okf_profile.py"))
    expect(exported, "no exported okf_profile.py: run the m365 step first")

    def inlined(path: Path) -> list[bytes]:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        return [n.value.value.encode("utf-8") for n in tree.body
                if isinstance(n, ast.AnnAssign) and getattr(n.target, "id", "") == "BUILTIN_TEXT"
                and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str)]

    differ = [str(p.relative_to(ROOT)) for p in exported if inlined(p) != [src]]
    expect(not differ, "inlined built-in profile differs from the source: " + ", ".join(differ))
    print(len(exported), "exported okf_profile.py inline the built-in profile byte for byte")


def copies(tmp: Path) -> None:
    """build/copies.py writes standard/OKF-WRITING-GUIDE.md equal to its source, and the committed root standard/
    and templates/ match the ones it writes"""
    out = tmp / "copies"
    run("python3", "build/copies.py", out)
    guide = out / "standard" / GUIDE
    expect(guide.is_file() and guide.read_bytes() == (ROOT / REF / "references" / GUIDE).read_bytes(),
           f"build/copies.py does not write standard/{GUIDE} equal to its source")
    try:
        for sub in ("standard", "templates"):
            run("diff", "-rq", sub, out / sub)
    except Fail as e:
        raise Fail(f"root copies are stale: run just copies\n{e}") from None
    print("root standard/ and templates/ match their source")


def m365_agent(tmp: Path) -> None:
    """the M365 agent within its limits and matching build/m365-agent.json (reads the m365 step's output)"""
    expect((ROOT / "dist" / "m365" / "okf-knowledge-architect-m365.zip").is_file(), "no M365 agent zip")
    agent = json.loads(text(Path("dist/m365/agent-package/declarativeAgent.json")))
    config = json.loads(text(Path("build/m365-agent.json")))
    expect(len(agent["instructions"]) <= 8000 and len(agent["agent_skills"]) <= 8, f"{agent['name']}: over the limits")
    expect([s["folder"] for s in agent["agent_skills"]] == ["./skills/" + k for k in config["agent_skills"]],
           "agent_skills differ from build/m365-agent.json")
    print("agent", len(agent["instructions"]), "chars,", len(agent["agent_skills"]), "M365 skills")


# The sentences okf-live holds word for word, each once (ADR-0043 decisions 4, 8 and 5)
LIVE_FIXED = (
    "While the event is in progress, write nothing in knowledge/: keep each answer in the session.",
    "Ask again before writing whether the repository is public and whether the participants agree to a verbatim "
    "record in it; unless they agree, write nothing.",
    "Stop here: do not distill until someone who was there has confirmed the record.",
)
# okf-live names no transcription tool and no cadence (ADR-0043 decision 2): whole words, case ignored
LIVE_DENIED = re.compile(r"\b(granola|otter|fireflies|zoom|teams|google meet|whisper)\b|\bevery \d+ (seconds?|minutes?)\b",
                         re.I)
# The marks okf-distill step 5 shows on an item a live answer covers (ADR-0043 decision 6), backticks included
LIVE_MARKS = ("`confirmed live HH:MM`", "`corrected live HH:MM`")
# README.md's counts of the plugin's skills, each once, with n the skills in the source
README_COUNTS = ("the {n} skills with scripts and templates", "{n} self-contained skills", "preloads all {n}")


def _live_in_m365_agent(config: dict, agent_package: Path) -> list[str]:
    """What puts okf-live among the M365 agent's skills: its config's agent_skills, or a copy in its package."""
    found = []
    if LIVE in config.get("agent_skills", []):
        found.append(f"agent_skills names {LIVE}")
    if (agent_package / "skills" / LIVE).exists():
        found.append(f"{agent_package.name}/skills/{LIVE} exists")
    return found


def live_capture(tmp: Path) -> None:
    """okf-live (ADR-0043): its three fixed sentences once each in the source, the Copilot pack, the Cowork package
    and its standalone zip; no transcription tool or cadence named in the source, the check failing on each planted;
    in the Claude agent's skills, not among the M365 agent's skills nor named in its instructions, each check failing
    on its planted bug; okf-distill step 5's two live marks in the source, the pack, the Cowork package and the agent
    package; README.md's three counts of the skills (reads the m365 and copilot steps' output)"""
    import contextlib
    import zipfile

    sys.path.insert(0, str(ROOT / "build"))
    import export_m365

    n = len(sorted((ROOT / PLUGIN / "skills").glob("*/SKILL.md")))
    source = PLUGIN / "skills" / LIVE / "SKILL.md"
    copies = {"source": text(source),
              "Copilot pack": text(Path("dist/copilot/.github/skills") / LIVE / "SKILL.md"),
              "Cowork package": text(M365 / LIVE / "SKILL.md")}
    with zipfile.ZipFile(ROOT / "dist" / "m365" / "skills" / f"{LIVE}.zip") as zf:
        copies["standalone zip"] = zf.read("SKILL.md").decode("utf-8")
    for where, body in copies.items():
        counts = [body.count(s) for s in LIVE_FIXED]
        expect(counts == [1, 1, 1], f"{LIVE} in the {where}: the fixed sentences occur {counts} times, not once each")
    print(f"{LIVE}: its {len(LIVE_FIXED)} fixed sentences occur once each in the {', '.join(copies)}")

    def denied(body: str) -> list[str]:
        return sorted({m.group(0).lower() for m in LIVE_DENIED.finditer(body)})

    found = denied(copies["source"])
    expect(not found, f"{source} names a transcription tool or a cadence: {found}")
    for plant in ("Granola", "every 3 minutes"):
        expect(denied(copies["source"] + f"\nTranscribe with {plant}.\n"), f"the denylist misses {plant!r} planted")
    print(f"{source} names no transcription tool and no cadence; the check fails on 'Granola' and 'every 3 minutes' "
          "planted")

    agent_md = ROOT / PLUGIN / "agents" / "knowledge-architect.md"
    agent = export_m365.read_agent(agent_md)
    expect(LIVE in agent["claude_skills"], f"{LIVE} is not in the Claude agent's skills: {agent['claude_skills']}")

    config = json.loads(text(Path("build/m365-agent.json")))
    apkg = ROOT / "dist" / "m365" / "agent-package"
    found = _live_in_m365_agent(config, apkg)
    expect(not found, f"{LIVE} is among the M365 agent's skills: {found}")
    planted = dict(config, agent_skills=[LIVE if s == "okf-ask" else s for s in config["agent_skills"]])
    planted_path = tmp / "m365-agent-live.json"
    planted_path.write_text(json.dumps(planted), encoding="utf-8")
    export_m365.read_agent(agent_md, planted_path)
    expect(_live_in_m365_agent(json.loads(planted_path.read_text(encoding="utf-8")), apkg),
           f"the check misses {LIVE} put in place of okf-ask in a copy of build/m365-agent.json")
    package = tmp / "agent-package-live"
    (package / "skills" / LIVE).mkdir(parents=True)
    expect(_live_in_m365_agent(config, package), f"the check misses a planted agent-package/skills/{LIVE}")
    print(f"{LIVE} is not among the M365 agent's skills; the check fails on it in place of okf-ask in a copy of the "
          "config, which read_agent accepts, and on a planted package copy")

    instructions = json.loads(text(Path("dist/m365/agent-package/declarativeAgent.json")))["instructions"]
    expect(LIVE not in instructions, f"the M365 agent's instructions name {LIVE}")
    row = f"| An event is in progress | `{LIVE}` | Confirm what you understood, batch by batch. |\n"
    expect(len(row) < 150, f"the planted row has {len(row)} characters")
    # The planted row takes the place of okf-ask's, so the copy does not grow past the 8,000 characters the agent nears
    source_md = agent_md.read_text(encoding="utf-8")
    ask_row = next((ln + "\n" for ln in source_md.splitlines() if ln.startswith("| A question about the project | `okf-ask` |")), "")
    expect(len(ask_row) >= len(row), f"no Routines row of okf-ask at least {len(row)} characters long to plant in place of")
    planted_md = tmp / "knowledge-architect-live.md"
    planted_md.write_text(source_md.replace(ask_row, row, 1), encoding="utf-8")
    expect(row in planted_md.read_text(encoding="utf-8"), "no Routines row to plant in place of")
    saved = export_m365.AGENT_SRC
    export_m365.AGENT_SRC = planted_md
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            export_m365.build_agent_package(tmp / "agent-live", ROOT / M365,
                                            json.loads(text(Path("dist/m365/package/manifest.json"))))
    finally:
        export_m365.AGENT_SRC = saved
    exported = json.loads((tmp / "agent-live" / "agent-package" / "declarativeAgent.json").read_text(encoding="utf-8"))
    expect(LIVE in exported["instructions"],
           f"the check misses a Routines row naming {LIVE} planted in the agent, which the export accepts")
    print(f"{LIVE} is in the Claude agent's skills and not in the M365 agent's instructions; the check fails on a "
          f"{len(row)}-character Routines row naming it in place of okf-ask's, which the export accepts")

    distills = {"source": PLUGIN / "skills" / "okf-distill" / "SKILL.md",
                "Copilot pack": Path("dist/copilot/.github/skills/okf-distill/SKILL.md"),
                "Cowork package": M365 / "okf-distill" / "SKILL.md",
                "agent package": Path("dist/m365/agent-package/skills/okf-distill/SKILL.md")}
    missing = [f"{where}: {mark}" for where, path in distills.items() for mark in LIVE_MARKS if mark not in text(path)]
    expect(not missing, f"okf-distill does not hold the live marks: {missing}")
    print(f"okf-distill holds {' and '.join(LIVE_MARKS)} in the {', '.join(distills)}")

    readme = text(Path("README.md"))
    counts = {p.format(n=n): readme.count(p.format(n=n)) for p in README_COUNTS}
    expect(all(c == 1 for c in counts.values()), f"README.md's counts of the {n} skills: {counts}")
    print(f"README.md counts {n} skills once in each of {', '.join(repr(p) for p in counts)}")


# What okf-distill and okf-capture never guess about a metric, each named in both skills: its owner, whether a
# sanctioned computation exists, and when it goes stale
METRIC_UNKNOWNS = ("`owner`", "sanctioned computation", "`stale_after`")
# okf-distill step 4's metric row, its second cell word for word
METRIC_ROW = ("A `Metric` in `base/metrics/` (template `metric.md`), by one of the five kinds below. What the record "
              "does not say is never guessed: who owns the definition (`owner`), whether a sanctioned computation "
              "exists, and when it goes stale (`stale_after`) each become an `Open Question` by the next row. A "
              "sanctioned computation in the record is an `Attested Computation` in `base/computations/` (template "
              "`computation.md`) that the Metric links to")
# okf-capture step 2's metric line starts with this
METRIC_LINE = '- "metric X is computed…" →'


def _metric_wrong(distill: str, capture: str) -> list[str]:
    """What okf-distill's metric row and okf-capture's metric line lack: the row's second cell once, as a cell of its
    table, and each of METRIC_UNKNOWNS in that row and in the line."""
    wrong = []
    rows = [line for line in distill.splitlines() if f"| {METRIC_ROW} |" in line]
    if distill.count(METRIC_ROW) != 1 or len(rows) != 1:
        wrong.append(f"okf-distill holds its metric row {distill.count(METRIC_ROW)} times, not once")
    lines = [line for line in capture.splitlines() if line.strip().startswith(METRIC_LINE)]
    if len(lines) != 1:
        wrong.append(f"okf-capture holds {len(lines)} lines starting {METRIC_LINE!r}, not one")
    for name, found in (("okf-distill's metric row", rows), ("okf-capture's metric line", lines)):
        wrong += [f"{name} does not name {u}" for u in METRIC_UNKNOWNS if found and u not in found[0]]
    return wrong


TICKETS = "okf-tickets"
# The sentences okf-tickets holds word for word, each once (ADR-0046 decisions 5, 2 and 7)
TICKETS_FIXED = (
    "Create nothing in the tracker before the person approves the proposal.",
    "A ref with bundle is what the work must respect: it never becomes a ticket.",
    "Never read, sync or change a ticket's state: a delivery closes by distilling.",
)
# okf-tickets names no tracker (ADR-0046 decision 5, AGENTS.md rule 5): whole words, case ignored
TICKETS_DENIED = re.compile(r"\b(jira|beads|bd|linear|github issues|asana|trello|azure boards)\b", re.I)


def _skill_in_m365_agent(skill: str, config: dict, agent_package: Path) -> list[str]:
    """What puts a skill among the M365 agent's skills: its config's agent_skills, or a copy in its package."""
    found = []
    if skill in config.get("agent_skills", []):
        found.append(f"agent_skills names {skill}")
    if (agent_package / "skills" / skill).exists():
        found.append(f"{agent_package.name}/skills/{skill} exists")
    return found


def _tickets_counts(body: str) -> list[int]:
    return [body.count(s) for s in TICKETS_FIXED]


def tickets(tmp: Path) -> None:
    """okf-tickets (ADR-0046): its three fixed sentences once each in the source, the Copilot pack, the Cowork
    package and its standalone zip, the check failing on one removed and on one doubled; no tracker named in the
    source, the check failing on 'Jira' and on 'bd' planted; in the Claude agent's skills, the check failing on it
    removed; not among the M365 agent's skills nor named in its instructions, each check failing on its planted bug;
    the M365 export printing 'skill okf-tickets: 0 companions' and its Cowork copy pointing to okf-projection's
    okf_projection.py (reads the m365 and copilot steps' output)"""
    import contextlib
    import zipfile

    sys.path.insert(0, str(ROOT / "build"))
    import export_m365

    source = PLUGIN / "skills" / TICKETS / "SKILL.md"
    copies = {"source": text(source),
              "Copilot pack": text(Path("dist/copilot/.github/skills") / TICKETS / "SKILL.md"),
              "Cowork package": text(M365 / TICKETS / "SKILL.md")}
    with zipfile.ZipFile(ROOT / "dist" / "m365" / "skills" / f"{TICKETS}.zip") as zf:
        copies["standalone zip"] = zf.read("SKILL.md").decode("utf-8")
    for where, body in copies.items():
        counts = _tickets_counts(body)
        expect(counts == [1, 1, 1], f"{TICKETS} in the {where}: the fixed sentences occur {counts} times, not once each")
    first = TICKETS_FIXED[0]
    expect(_tickets_counts(copies["source"].replace(first, "", 1)) != [1, 1, 1],
           "the check misses a fixed sentence removed")
    expect(_tickets_counts(copies["source"] + "\n" + first + "\n") != [1, 1, 1],
           "the check misses a fixed sentence doubled")
    print(f"{TICKETS}: its {len(TICKETS_FIXED)} fixed sentences occur once each in the {', '.join(copies)}; the check "
          "fails on one removed and on one doubled")

    def denied(body: str) -> list[str]:
        return sorted({m.group(0).lower() for m in TICKETS_DENIED.finditer(body)})

    found = denied(copies["source"])
    expect(not found, f"{source} names a tracker: {found}")
    for plant in ("Jira", "bd"):
        expect(denied(copies["source"] + f"\nCreate the tickets with {plant}.\n"), f"the denylist misses {plant!r} planted")
    print(f"{source} names no tracker; the check fails on 'Jira' and on 'bd' planted")

    agent_md = ROOT / PLUGIN / "agents" / "knowledge-architect.md"
    agent = export_m365.read_agent(agent_md)
    expect(TICKETS in agent["claude_skills"], f"{TICKETS} is not in the Claude agent's skills: {agent['claude_skills']}")
    config = json.loads(text(Path("build/m365-agent.json")))
    apkg = ROOT / "dist" / "m365" / "agent-package"
    found = _skill_in_m365_agent(TICKETS, config, apkg)
    expect(not found, f"{TICKETS} is among the M365 agent's skills: {found}")
    planted = dict(config, agent_skills=[TICKETS if s == "okf-ask" else s for s in config["agent_skills"]])
    planted_path = tmp / "m365-agent-tickets.json"
    planted_path.write_text(json.dumps(planted), encoding="utf-8")
    export_m365.read_agent(agent_md, planted_path)
    expect(_skill_in_m365_agent(TICKETS, json.loads(planted_path.read_text(encoding="utf-8")), apkg),
           f"the check misses {TICKETS} put in place of okf-ask in a copy of build/m365-agent.json")
    package = tmp / "agent-package-tickets"
    (package / "skills" / TICKETS).mkdir(parents=True)
    expect(_skill_in_m365_agent(TICKETS, config, package), f"the check misses a planted agent-package/skills/{TICKETS}")
    print(f"{TICKETS} is not among the M365 agent's skills; the check fails on it in place of okf-ask in a copy of "
          "the config, which read_agent accepts, and on a planted package copy")

    source_md = agent_md.read_text(encoding="utf-8")
    line = f"  - {TICKETS}\n"
    expect(source_md.count(line) == 1, f"the Claude agent does not list {TICKETS} once")
    removed = tmp / "knowledge-architect-no-tickets.md"
    removed.write_text(source_md.replace(line, "", 1), encoding="utf-8")
    expect(TICKETS not in export_m365.read_agent(removed)["claude_skills"],
           f"the check misses {TICKETS} removed from the Claude agent's skills")
    print(f"{TICKETS} is in the Claude agent's skills; the check fails on it removed")

    instructions = json.loads(text(Path("dist/m365/agent-package/declarativeAgent.json")))["instructions"]
    expect(TICKETS not in instructions, f"the M365 agent's instructions name {TICKETS}")
    row = f"| A delivery's handoff is ready | `{TICKETS}` | Propose its epic and tickets. |\n"
    # The planted row takes the place of okf-ask's, so the copy does not grow past the 8,000 characters the agent nears
    ask_row = next((ln + "\n" for ln in source_md.splitlines() if ln.startswith("| A question about the project | `okf-ask` |")), "")
    expect(len(ask_row) >= len(row), f"no Routines row of okf-ask at least {len(row)} characters long to plant in place of")
    planted_md = tmp / "knowledge-architect-tickets.md"
    planted_md.write_text(source_md.replace(ask_row, row, 1), encoding="utf-8")
    expect(row in planted_md.read_text(encoding="utf-8"), "no Routines row to plant in place of")
    saved = export_m365.AGENT_SRC
    export_m365.AGENT_SRC = planted_md
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            export_m365.build_agent_package(tmp / "agent-tickets", ROOT / M365,
                                            json.loads(text(Path("dist/m365/package/manifest.json"))))
    finally:
        export_m365.AGENT_SRC = saved
    exported = json.loads((tmp / "agent-tickets" / "agent-package" / "declarativeAgent.json").read_text(encoding="utf-8"))
    expect(TICKETS in exported["instructions"],
           f"the check misses a Routines row naming {TICKETS} planted in the agent, which the export accepts")
    print(f"{TICKETS} is not named in the M365 agent's instructions; the check fails on a {len(row)}-character "
          "Routines row naming it in place of okf-ask's, which the export accepts")

    built = run("python3", "build/export_m365.py", "--out", tmp / "m365-tickets").splitlines()
    expect(f"skill {TICKETS}: 0 companions" in built, f"the M365 export does not print 'skill {TICKETS}: 0 companions'")
    pointer = "(okf-projection skill) scripts/okf_projection.py"
    expect(pointer in copies["Cowork package"] and not (ROOT / M365 / TICKETS / "scripts").exists(),
           f"{TICKETS}: the Cowork copy does not name {pointer!r}, or ships scripts of its own")
    print(f"the M365 export prints 'skill {TICKETS}: 0 companions'; its Cowork copy names {pointer!r}")

def metric_routing(tmp: Path) -> None:
    """okf-distill step 4's metric row once and okf-capture's metric line, both naming the owner, whether a sanctioned
    computation exists and stale_after, in the source, the Copilot pack, the Cowork package and the agent package; the
    check failing on the row removed or reworded and on each name dropped from the line (reads the m365 and copilot
    steps' output)"""
    places = {"source": PLUGIN / "skills",
              "Copilot pack": Path("dist/copilot/.github/skills"),
              "Cowork package": M365,
              "agent package": Path("dist/m365/agent-package/skills")}
    for where, skills in places.items():
        wrong = _metric_wrong(text(skills / "okf-distill" / "SKILL.md"), text(skills / "okf-capture" / "SKILL.md"))
        expect(not wrong, f"in the {where}: {'; '.join(wrong)}")
    print(f"okf-distill's metric row once and okf-capture's metric line, both naming {', '.join(METRIC_UNKNOWNS)}, in "
          f"the {', '.join(places)}")

    distill = text(places["source"] / "okf-distill" / "SKILL.md")
    capture = text(places["source"] / "okf-capture" / "SKILL.md")
    row = next(line for line in distill.splitlines() if f"| {METRIC_ROW} |" in line) + "\n"
    line = next(line for line in capture.splitlines() if line.strip().startswith(METRIC_LINE))
    plants = {"the row removed": (distill.replace(row, "", 1), capture),
              "the row reworded": (distill.replace("each become an `Open Question`", "each may become an `Open Question`", 1),
                                   capture)}
    for u in METRIC_UNKNOWNS:
        plants[f"{u} dropped from the line"] = (distill, capture.replace(line, line.replace(u, "it"), 1))
    missed = [name for name, (d, c) in plants.items() if not _metric_wrong(d, c)]
    expect(not missed, f"the metric check misses: {missed}")
    print(f"the metric check fails on {', '.join(plants)}")


# The texts of SDR-0032 each file holds word for word, each once: the standard's §2.1 and the okf-projection skill
PROJECTION_TEXT = {
    REF / "references" / "OKF-STANDARD.md": (
        "| `template` | No | The template the projection follows, as free text. `template: handoff` marks a handoff, the "
        "only value with a meaning; any other text is left alone, so a team can name its own templates (SDR-0032) |",
        "| `versions` | Deliverable | One entry per delivered version: `version`, `date`, `commit`, and to whom it was "
        "sent. Before the first delivery it is an empty list, `versions: []`; the key is never left out (SDR-0032) |",
        "a `template` that is not text; ",
        "| `PROJ_REF_DRAFT` | warning | A ref of a `deliverable` or `canonical` projection whose concept says "
        "`status: draft`, named; a ref to a directory, once for each draft concept in it (SDR-0032) |",
        "**Draft refs** (SDR-0032): `PROJ_REF_DRAFT` tells the reader of a projection that a ref names a concept no "
        "person has settled yet. It is read from `projection.yaml` and from the `status` of each concept a ref names, "
        "never from `content.md`, so nothing written in the content silences it. Only an explicit `status: draft` "
        "warns: a concept without `status` (it counts as `stable`, §3), a `deprecated` one and a ref to another "
        "projection do not, nor does any ref of a `transient` projection or of one with `frozen: true`. A ref with "
        "`bundle` warns like any other while the instance is not closed; once it is closed its refs with `bundle` do "
        "not warn, since the parent is no longer read, and refs into its own `base/` still do."),
    PLUGIN / "skills" / "okf-projection" / "SKILL.md": (
        "`PROJ_DRIFT` and `PROJ_REF_DRAFT` are warnings: drift asks for a refresh, and a draft ref tells the person "
        "that a `deliverable` or `canonical` projection cites a concept in `status: draft` (SDR-0032).",
        "Report the errors by slug, the `PROJ_DRIFT` and `PROJ_REF_DRAFT` warnings,",
        "A deliverable one is written with `versions: []` until it is delivered: the key is never left out, and its "
        "first entry (`version`, `date`, `commit`, and to whom it was sent) is added at delivery, step 5 (SDR-0032).",
        "`template` is an optional key, free text: `template: handoff` marks a handoff, the only value with a "
        "meaning, and any other text is left alone (SDR-0032)."),
}
PROJECTION_BAD_VALUE_ROW = "| `PROJ_BAD_VALUE` |"


def _projection_text_wrong(texts: dict[Path, str]) -> list[str]:
    wrong = [f"{path}: {t[:60]!r}... is there {texts[path].count(t)} times, not once"
             for path, fixed in PROJECTION_TEXT.items() for t in fixed if texts[path].count(t) != 1]
    standard = REF / "references" / "OKF-STANDARD.md"
    phrase = PROJECTION_TEXT[standard][2]
    rows = [line for line in texts[standard].splitlines() if line.startswith(PROJECTION_BAD_VALUE_ROW)]
    if len(rows) != 1 or phrase not in rows[0]:
        wrong.append(f"{standard}: {phrase!r} is not in the one line that starts {PROJECTION_BAD_VALUE_ROW!r}")
    return wrong


def projection_text(tmp: Path) -> None:
    """SDR-0032's texts, each once in its file: the standard's §2.1 rows of template and versions, the PROJ_BAD_VALUE
    phrase on template in that code's row, the PROJ_REF_DRAFT row and the Draft refs paragraph, and the okf-projection
    skill's sentences on the two warnings, the report of step 2, versions: [] and template; the check failing on each
    text removed and on the phrase moved out of the PROJ_BAD_VALUE row"""
    texts = {path: text(path) for path in PROJECTION_TEXT}
    wrong = _projection_text_wrong(texts)
    expect(not wrong, "; ".join(wrong))
    n = sum(len(fixed) for fixed in PROJECTION_TEXT.values())
    print(f"{n} texts of SDR-0032, each once: {', '.join(str(p) for p in PROJECTION_TEXT)}; the template phrase in the "
          "PROJ_BAD_VALUE row")
    plants = {f"{path.name} text {i} removed": {**texts, path: texts[path].replace(t, "", 1)}
              for path, fixed in PROJECTION_TEXT.items() for i, t in enumerate(fixed, 1)}
    standard = REF / "references" / "OKF-STANDARD.md"
    phrase = PROJECTION_TEXT[standard][2]
    plants["the template phrase moved out of the PROJ_BAD_VALUE row"] = {
        **texts, standard: texts[standard].replace(phrase, "", 1) + "\n" + phrase + "\n"}
    missed = [name for name, planted in plants.items() if not _projection_text_wrong(planted)]
    expect(not missed, f"the projection text check misses: {missed}")
    print(f"the projection text check fails on each of the {n} texts removed and on the template phrase moved out of "
          "the PROJ_BAD_VALUE row")


# The sentences each skill holds word for word, each once, settling a fragment's bundle (ADR-0044 decisions 1 to 6)
DESTINATION_FIXED = {
    "okf-fragment": (
        "Settle the destination before writing (ADR-0044): when the bundle declares operational kinds and holds an open "
        "instance, the fragment goes to the instance the record names by its id or its title, and say so before writing; "
        "when the record names none, ask the person, with the domain bundle and each open instance as the choices.",
        "A record about both a unit of work and how such work is done is one fragment, in the instance: what lasts "
        "reaches the domain bundle when the instance closes.",
        "A closed instance is never a destination: a record about one goes to the domain bundle and may link the "
        "instance."),
    "okf-distill": (
        "List the pending fragments by bundle, those of the domain bundle and those of each open instance, and distill "
        "each into the bundle that holds it.",),
    "okf-capture": (
        "Settle the destination as okf-fragment step 1 does (ADR-0044), from what the person asks or by asking, before "
        "writing.",),
}
# What okf-fragment step 1 reads the open instances from: one line naming each
DESTINATION_READ = ("okf_lint.py", "--json", "`instances`", "`state`", "`closed`")
DESTINATION_ADR = "ADR-0044"
# The sentence each of the three skills holds once: the Domain Profile in force is read on the bundle chosen
# (OKF-STANDARD §2.2)
DESTINATION_PROFILE = ("Read the Domain Profile in force on the bundle chosen, once the destination is settled: for an "
                       "instance it is the domain bundle's chain, then the instance's own `base/profile.md` "
                       "(OKF-STANDARD §2.2).")
# A log step names the log.md of the bundle chosen, never this one
DESTINATION_NO_LOG = "knowledge/log.md"
# The skills none of whose log steps names DESTINATION_NO_LOG: the three above, and okf-review, which names the log.md
# of the bundle under review
DESTINATION_NO_LOG_SKILLS = (*DESTINATION_FIXED, "okf-review")
# The log steps, each with the text it had when it named knowledge/log.md (the planted reverts)
DESTINATION_LOGS = {
    "okf-fragment step 7": ("okf-fragment", "to the `log.md` of the bundle chosen in step 1 under",
                            "to `knowledge/log.md` under"),
    "okf-fragment Backfill step 5": ("okf-fragment",
                                     "entry in the `log.md` of the bundle that holds the fragments under",
                                     "entry in `knowledge/log.md` under"),
    "okf-capture step 5": ("okf-capture", "add an entry to the `log.md` of the bundle chosen in step 1 under",
                           "add an entry to `knowledge/log.md` under"),
    "okf-distill step 9": ("okf-distill", "in the `log.md` of the bundle that holds the fragment (and",
                           "in `knowledge/log.md` (and"),
    "okf-review step 2": ("okf-review", "recorded in the `log.md` of the bundle under review (the latest",
                          "recorded in `knowledge/log.md` (the latest"),
    "okf-review step 9": ("okf-review", "to the `log.md` of the bundle under review under today's date",
                          "to `knowledge/log.md` under today's date"),
    "okf-review Audit mode step 6": ("okf-review", "in the `log.md` of the bundle under review, in this form",
                                     "in `knowledge/log.md`, in this form"),
}


def _destination_wrong(skills: dict[str, str]) -> list[str]:
    """What the three skills lack: each fixed sentence once, DESTINATION_PROFILE once in each, no DESTINATION_NO_LOG
    in them or in okf-review, and a line of okf-fragment's step 1 naming every word of DESTINATION_READ."""
    wrong = [f"{skill} holds {s[:40]!r}… {skills[skill].count(s)} times, not once"
             for skill, fixed in DESTINATION_FIXED.items() for s in fixed if skills[skill].count(s) != 1]
    wrong += [f"{skill} holds the Domain Profile sentence {skills[skill].count(DESTINATION_PROFILE)} times, not once"
              for skill in DESTINATION_FIXED if skills[skill].count(DESTINATION_PROFILE) != 1]
    wrong += [f"{skill} names {DESTINATION_NO_LOG}" for skill in DESTINATION_NO_LOG_SKILLS
              if DESTINATION_NO_LOG in skills[skill]]
    step1 = re.search(r"^1\. \*\*Find the bundle\*\*.*?(?=^2\. )", skills["okf-fragment"], re.S | re.M)
    if not step1 or not any(all(w in ln for w in DESTINATION_READ) for ln in step1.group(0).splitlines()):
        wrong.append(f"okf-fragment step 1 has no line naming {', '.join(DESTINATION_READ)}")
    return wrong


def fragment_destination(tmp: Path) -> None:
    """okf-fragment, okf-distill and okf-capture settle a fragment's bundle (ADR-0044): their five fixed sentences once
    each, the sentence reading the Domain Profile in force on the bundle chosen (OKF-STANDARD §2.2) once in each and
    no knowledge/log.md in any nor in okf-review, in the source, the Copilot pack, the Cowork package and the agent package, okf-fragment
    step 1 reading the open instances from okf_lint.py --json's instances and state, and the agent naming ADR-0044 in
    its source and its M365 instructions; each check failing on its planted bug (reads the m365 and copilot steps' output)"""
    places = {"source": PLUGIN / "skills",
              "Copilot pack": Path("dist/copilot/.github/skills"),
              "Cowork package": M365,
              "agent package": Path("dist/m365/agent-package/skills")}
    for where, root in places.items():
        wrong = _destination_wrong({skill: text(root / skill / "SKILL.md") for skill in DESTINATION_NO_LOG_SKILLS})
        expect(not wrong, f"in the {where}: {'; '.join(wrong)}")
    n = sum(len(f) for f in DESTINATION_FIXED.values())
    print(f"the {n} destination sentences occur once each, the Domain Profile sentence once in each of the three "
          f"skills, none of them nor okf-review names {DESTINATION_NO_LOG}, and okf-fragment step 1 reads `instances` and `state` from "
          f"okf_lint.py --json, in the {', '.join(places)}")

    source = {skill: text(places["source"] / skill / "SKILL.md") for skill in DESTINATION_NO_LOG_SKILLS}
    plants = {}
    for skill, fixed in DESTINATION_FIXED.items():
        for i, s in enumerate(fixed, 1):
            plants[f"{skill} sentence {i} removed"] = dict(source, **{skill: source[skill].replace(s, "", 1)})
            reworded = s.replace(" ", "  ", 1)
            plants[f"{skill} sentence {i} reworded"] = dict(source, **{skill: source[skill].replace(s, reworded, 1)})
    for w in ("`instances`", "`state`"):
        plants[f"{w} dropped from okf-fragment step 1"] = dict(
            source, **{"okf-fragment": source["okf-fragment"].replace(w, w.strip("`"))})
    for skill in DESTINATION_FIXED:
        plants[f"{skill} Domain Profile sentence removed"] = dict(
            source, **{skill: source[skill].replace(DESTINATION_PROFILE, "", 1)})
        plants[f"{skill} Domain Profile sentence reworded"] = dict(
            source, **{skill: source[skill].replace(DESTINATION_PROFILE, DESTINATION_PROFILE.replace(" ", "  ", 1), 1)})
    for name, (skill, now, before) in DESTINATION_LOGS.items():
        expect(source[skill].count(now) == 1, f"{name} does not read {now!r} once")
        plants[f"{name} back to {DESTINATION_NO_LOG}"] = dict(source, **{skill: source[skill].replace(now, before, 1)})
    expect(not _destination_wrong(source), "the destination check fails on the source itself")
    missed = [name for name, skills in plants.items() if not _destination_wrong(skills)]
    expect(not missed, f"the destination check misses: {missed}")
    print(f"the destination check fails on each of the {n} sentences removed and reworded, on the Domain Profile "
          f"sentence removed and reworded in each skill, on each of the {len(DESTINATION_LOGS)} log steps back to "
          f"{DESTINATION_NO_LOG}, and on `instances` and `state` dropped from okf-fragment step 1")

    sys.path.insert(0, str(ROOT / "build"))
    import export_m365

    agent = export_m365.read_agent(ROOT / PLUGIN / "agents" / "knowledge-architect.md")["instructions"]
    instructions = json.loads(text(Path("dist/m365/agent-package/declarativeAgent.json")))["instructions"]
    missing = [where for where, body in (("source", agent), ("M365 instructions", instructions))
               if DESTINATION_ADR not in body]
    expect(not missing, f"the agent does not name {DESTINATION_ADR} in its {', '.join(missing)}")
    expect(len(agent) <= 8000 and len(instructions) <= 8000, "the agent is over 8000 characters")
    print(f"the agent names {DESTINATION_ADR} in its source ({len(agent)} characters) and its M365 instructions "
          f"({len(instructions)} characters), both within 8000")


# The decision port (SDR-0034): the template's path as every package names it, with or without its prefix
DECISION_TEMPLATE = "templates/decision-fragment.md"
# The texts okf-fragment's section "A decision" holds once each, in the source and in every package
DECISION_FRAGMENT_TEXTS = (
    "`ask` when the decision was requested before work continued, `return` when it was already taken and is recorded "
    "afterwards",
    "The answer is the person's literal words",
    "One fragment per decision, even when a channel collects several at once.",
    "is the instance the decision is about, settled as step 1 says",
    "Record the question, each option and the answer as they were shown and given.",
    "A decision left unanswered stays on the page and gets no fragment.",
    "`origin: structured question`",
    "`origin: pending-decisions page`",
    DECISION_TEMPLATE)
DECISION_HEADING = "### 4.2 The decision port"
DECISION_CODE = "BAD_DECISION_MODE"
# How many times each file names the code: the standard in §4.1 twice, §4.2 and §7; the built-in profile in its
# field, in "What lint reports from it" and in the field's item
DECISION_CODE_COUNTS = {"standard": 4, "profile": 3}
# The texts that follow in the other files, each once
DECISION_FOLLOWS = {"okf-lint": "`BAD_DECISION_MODE` (warning)", "okf-standard": DECISION_TEMPLATE,
                    "profile": "- `decision_mode`, optional:"}
DECISION_FILES = {"standard": REF / "references" / "OKF-STANDARD.md", "profile": REF / "profiles" / "knowledge-3.0.md",
                  "okf-lint": PLUGIN / "skills" / "okf-lint" / "SKILL.md",
                  "okf-standard": PLUGIN / "skills" / "okf-standard" / "SKILL.md"}


def _decision_fragment_wrong(body: str) -> list[str]:
    return [f"{t[:50]!r}... is there {body.count(t)} times, not once" for t in DECISION_FRAGMENT_TEXTS
            if body.count(t) != 1]


def _decision_files_wrong(texts: dict[str, str]) -> list[str]:
    """What the standard, the built-in profile, okf-lint and okf-standard lack: §4.2's heading once, between §4.1 and
    §5; the code as many times as DECISION_CODE_COUNTS says; each text of DECISION_FOLLOWS once."""
    wrong = []
    lines = texts["standard"].splitlines()
    heads = [lines.index(h) if lines.count(h) == 1 else None
             for h in ("### 4.1 Domain Profile", DECISION_HEADING, "## 5. Reserved files")]
    if None in heads or not heads[0] < heads[1] < heads[2]:
        wrong.append(f"the standard does not hold {DECISION_HEADING!r} once, between §4.1 and §5")
    wrong += [f"{name} names {DECISION_CODE} {texts[name].count(DECISION_CODE)} times, not {n}"
              for name, n in DECISION_CODE_COUNTS.items() if texts[name].count(DECISION_CODE) != n]
    wrong += [f"{name} holds {t!r} {texts[name].count(t)} times, not once" for name, t in DECISION_FOLLOWS.items()
              if texts[name].count(t) != 1]
    return wrong


def decision_port(tmp: Path) -> None:
    """SDR-0034's decision port: the standard's §4.2 heading once between §4.1 and §5 and BAD_DECISION_MODE named 4
    times there and 3 times in the built-in profile, okf-lint naming the code and okf-standard the template once,
    the profile's decision_mode item once; okf-fragment's nine texts of a decision once each in the source, the
    Copilot pack, the Cowork package and the agent package; the template in okf-fragment's Cowork and agent copies
    byte for byte the source and in no copy of okf-capture or okf-distill; each check failing on its planted bug
    (reads the m365 and copilot steps' output)"""
    texts = {name: text(path) for name, path in DECISION_FILES.items()}
    wrong = _decision_files_wrong(texts)
    expect(not wrong, "; ".join(wrong))
    print(f"{DECISION_FILES['standard']} holds {DECISION_HEADING!r} once between §4.1 and §5; {DECISION_CODE} is named "
          f"{DECISION_CODE_COUNTS['standard']} times there and {DECISION_CODE_COUNTS['profile']} times in the built-in "
          f"profile; {', '.join(f'{n} holds {t!r}' for n, t in DECISION_FOLLOWS.items())} once")
    standard = texts["standard"]
    section = standard[standard.index(DECISION_HEADING):standard.index("\n---\n\n## 5. Reserved files")]
    plants = {"the §4.2 heading removed": {**texts, "standard": standard.replace(DECISION_HEADING + "\n", "", 1)},
              "the §4.2 heading renamed": {**texts, "standard": standard.replace(DECISION_HEADING,
                                                                                 "### 4.2 Decisions", 1)},
              "§4.2 moved after §5": {**texts, "standard": standard.replace(section, "", 1) + "\n" + section}}
    plants |= {f"one {DECISION_CODE} removed from {name}": {**texts, name: texts[name].replace(DECISION_CODE, "X", 1)}
               for name in DECISION_CODE_COUNTS}
    plants["the code dropped from §7"] = {**texts, "standard": standard.replace(
        f"nor `return` (`{DECISION_CODE}`)", "nor `return`", 1)}
    plants |= {f"{t!r} removed from {name}": {**texts, name: texts[name].replace(t, "", 1)}
               for name, t in DECISION_FOLLOWS.items()}
    missed = [name for name, planted in plants.items() if planted == texts or not _decision_files_wrong(planted)]
    expect(not missed, f"the decision port's check of the standard and the other files misses: {missed}")
    print(f"that check fails on each of its {len(plants)} planted bugs: {', '.join(plants)}")

    places = {"source": PLUGIN / "skills", "Copilot pack": Path("dist/copilot/.github/skills"),
              "Cowork package": M365, "agent package": Path("dist/m365/agent-package/skills")}
    for where, root in places.items():
        wrong = _decision_fragment_wrong(text(root / "okf-fragment" / "SKILL.md"))
        expect(not wrong, f"okf-fragment in the {where}: {'; '.join(wrong)}")
    copilot = ".github/skills/okf-standard/" + DECISION_TEMPLATE
    expect(copilot in text(places["Copilot pack"] / "okf-fragment" / "SKILL.md"),
           f"the Copilot pack's okf-fragment does not name {copilot}")
    print(f"okf-fragment holds its {len(DECISION_FRAGMENT_TEXTS)} texts of a decision once each in the "
          f"{', '.join(places)}; the Copilot pack's names {copilot}")
    source = text(places["source"] / "okf-fragment" / "SKILL.md")
    fragment_plants = {}
    for i, t in enumerate(DECISION_FRAGMENT_TEXTS, 1):
        fragment_plants[f"text {i} removed"] = source.replace(t, "", 1)
        fragment_plants[f"text {i} doubled"] = source + "\n" + t + "\n"
        fragment_plants[f"text {i} reworded"] = source.replace(t, t.replace(" ", "  ", 1) if " " in t
                                                               else t.replace("-", "_"), 1)
    missed = [name for name, planted in fragment_plants.items() if planted == source
              or not _decision_fragment_wrong(planted)]
    expect(not missed, f"the okf-fragment check misses: {missed}")
    print(f"that check fails on each of the {len(DECISION_FRAGMENT_TEXTS)} texts removed, doubled and reworded")

    template = (ROOT / REF / DECISION_TEMPLATE).read_bytes()
    for where in ("Cowork package", "agent package"):
        copy = ROOT / places[where] / "okf-fragment" / DECISION_TEMPLATE
        expect(copy.is_file() and copy.read_bytes() == template,
               f"okf-fragment in the {where}: {DECISION_TEMPLATE} missing or not byte for byte the source")
    shipped = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "dist" / "m365").rglob("decision-fragment.md")
                     if p.parent.parent.name in ("okf-capture", "okf-distill"))
    expect(not shipped, f"{DECISION_TEMPLATE} reaches okf-capture or okf-distill: {shipped}")
    print(f"okf-fragment's Cowork and agent copies carry {DECISION_TEMPLATE} byte for byte the source; no copy of "
          "okf-capture or okf-distill carries it")


# The sentence each of the five skills holds once: how the id of the person at the keyboard is got (ADR-0045)
PERSON_ID = ("The id of the person at the keyboard (ADR-0045): propose a `human:<id>` the bundle already uses that "
             "equals the part of `git config user.email` before the `@` or `git config user.name` in kebab-case, else "
             "`git config user.name` in kebab-case; where git gives nothing, ask the person; the person confirms it "
             "before anything is written with it, once per session, and no `human:` id or placeholder is written before "
             "that.")
PERSON_SKILLS = ("okf-init", "okf-fragment", "okf-capture", "okf-distill", "okf-review")
# The sentence okf-standard holds once: who signs the content the plugin writes (ADR-0045 point 5)
PERSON_SIGN = ("When this plugin writes content it synthesizes itself, the actor in `generated.by` is "
               "`okf-builder/<model>`; content the person supplies or dictates is signed with the `human:<id>` they "
               "confirmed (ADR-0045).")
# The sentence okf-distill's Closing mode holds once, before its step 2 writes anything: no closing without the id the
# person confirmed, which okf_close.py --by needs
PERSON_CLOSE = ("Closing needs the id the person confirmed (*The person at the keyboard* above): when they confirmed "
                "none, say that a closing is recorded under the id of the person who approves it, and do not run "
                "`okf_close.py`.")
# The texts the rule replaced, which must be absent: okf-init's own derivation, okf-review's bare question and
# okf-standard's one actor for all the content the plugin writes
PERSON_GONE = {"okf-init": "user.email` before the `@`; confirm", "okf-review": "(ask for it)",
               "okf-standard": "When this plugin writes content, it uses"}
# The lines that held a PERSON_GONE text, each with the text it had before (the planted reverts)
PERSON_REVERTS = {
    "okf-init step 2 actor": ("okf-init", "`actor`: the person's `human:<id>`, as *The person at the keyboard* above "
                              "says, confirmed before the script runs.",
                              "`actor`: the user's `human:<id>` (derive it from `git config user.email` before the "
                              "`@`; confirm)."),
    "okf-review step 9": ("okf-review", "as the person's `human:<id>` (*The person at the keyboard* above).",
                          "as the person's `human:<id>` (ask for it)."),
    "okf-review Audit mode step 6": ("okf-review", "with the person's `human:<id>` (*The person at the keyboard* "
                                     "above):", "with the person's `human:<id>` (ask for it):"),
    "okf-standard Actors line": ("okf-standard", PERSON_SIGN + " **Never** invent",
                                 "When this plugin writes content, it uses `okf-builder/<model>` as the actor in "
                                 "`generated.by`; **never** invent"),
}
CLOSING_SECTION = re.compile(r"^## Closing mode\n.*?(?=^## |\Z)", re.M | re.S)


def _person_wrong(skills: dict[str, str], closing: bool) -> list[str]:
    """What the five skills lack: PERSON_ID once in each, and no PERSON_GONE text in its skill; okf-standard, where
    given, PERSON_SIGN once; okf-distill, when it carries its Closing mode, PERSON_CLOSE once, in that section before
    its step 2."""
    wrong = [f"{skill} holds the person's id sentence {skills[skill].count(PERSON_ID)} times, not once"
             for skill in PERSON_SKILLS if skills[skill].count(PERSON_ID) != 1]
    wrong += [f"{skill} holds {gone!r}" for skill, gone in PERSON_GONE.items() if skill in skills and gone in skills[skill]]
    if "okf-standard" in skills and skills["okf-standard"].count(PERSON_SIGN) != 1:
        wrong.append(f"okf-standard holds the signing sentence {skills['okf-standard'].count(PERSON_SIGN)} times, not once")
    if closing:
        n = skills["okf-distill"].count(PERSON_CLOSE)
        section = CLOSING_SECTION.search(skills["okf-distill"])
        before_step2 = section.group(0).split("\n2. **Loose ends**")[0] if section else ""
        if n != 1:
            wrong.append(f"okf-distill holds the closing sentence {n} times, not once")
        elif PERSON_CLOSE not in before_step2:
            wrong.append("okf-distill holds the closing sentence outside its Closing mode before step 2")
    return wrong


def person_id(tmp: Path) -> None:
    """okf-init, okf-fragment, okf-capture, okf-distill and okf-review get the id of the person at the keyboard by one
    rule (ADR-0045): its sentence once in each, okf-init without its e-mail derivation and okf-review without '(ask for
    it)', in the source, the Copilot pack, the Cowork package and the agent package; okf-standard's signing sentence
    once and its old actor line gone, where okf-standard is exported (not the agent package); okf-distill's closing
    sentence once in its Closing mode before step 2, where that section is exported (the source and the Copilot pack);
    each check failing on its planted bug (reads the m365 and copilot steps' output)"""
    # Each place: its root, whether it carries okf-standard, whether its okf-distill carries Closing mode
    places = {"source": (PLUGIN / "skills", True, True),
              "Copilot pack": (Path("dist/copilot/.github/skills"), True, True),
              "Cowork package": (M365, True, False),
              "agent package": (Path("dist/m365/agent-package/skills"), False, False)}
    for where, (root, standard, closing) in places.items():
        names = PERSON_SKILLS + (("okf-standard",) if standard else ())
        wrong = _person_wrong({skill: text(root / skill / "SKILL.md") for skill in names}, closing)
        expect(not wrong, f"in the {where}: {'; '.join(wrong)}")
    print(f"the person's id sentence occurs once in each of the {len(PERSON_SKILLS)} skills, okf-init holds no "
          f"{PERSON_GONE['okf-init']!r} and okf-review no {PERSON_GONE['okf-review']!r}, in the {', '.join(places)}; "
          f"okf-standard's signing sentence once and no {PERSON_GONE['okf-standard']!r}, in the "
          f"{', '.join(w for w, (_, s, _) in places.items() if s)}; okf-distill's closing sentence once in its Closing "
          f"mode before step 2, in the {', '.join(w for w, (_, _, c) in places.items() if c)}")

    source = {skill: text(places["source"][0] / skill / "SKILL.md") for skill in PERSON_SKILLS + ("okf-standard",)}
    plants = {}
    for skill, sentence, finding in (("okf-standard", PERSON_SIGN, "okf-standard holds the signing sentence 0 times"),
                                     ("okf-distill", PERSON_CLOSE, "okf-distill holds the closing sentence 0 times")):
        plants[f"{skill} {finding.split()[3]} sentence removed"] = (
            dict(source, **{skill: source[skill].replace(sentence, "", 1)}), finding)
        plants[f"{skill} {finding.split()[3]} sentence reworded"] = (
            dict(source, **{skill: source[skill].replace(sentence, sentence.replace(" ", "  ", 1), 1)}), finding)
    step7 = "7. **Close**: run `uv run"
    expect(source["okf-distill"].count(step7) == 1, f"okf-distill does not read {step7!r} once")
    plants["okf-distill closing sentence moved to step 7"] = (
        dict(source, **{"okf-distill": source["okf-distill"].replace(PERSON_CLOSE, "", 1).replace(
            step7, f"7. **Close**: {PERSON_CLOSE} Run `uv run", 1)}),
        "okf-distill holds the closing sentence outside its Closing mode before step 2")
    for skill in PERSON_SKILLS:
        plants[f"{skill} sentence removed"] = (dict(source, **{skill: source[skill].replace(PERSON_ID, "", 1)}),
                                               f"{skill} holds the person's id sentence 0 times")
        plants[f"{skill} sentence reworded"] = (
            dict(source, **{skill: source[skill].replace(PERSON_ID, PERSON_ID.replace(" ", "  ", 1), 1)}),
            f"{skill} holds the person's id sentence 0 times")
    for name, (skill, now, before) in PERSON_REVERTS.items():
        expect(source[skill].count(now) == 1, f"{name} does not read {now!r} once")
        plants[f"{name} reverted"] = (dict(source, **{skill: source[skill].replace(now, before, 1)}),
                                      f"{skill} holds {PERSON_GONE[skill]!r}")
    expect(not _person_wrong(source, True), "the person's id check fails on the source itself")
    missed = [name for name, (skills, finding) in plants.items()
              if not any(w.startswith(finding) for w in _person_wrong(skills, True))]
    expect(not missed, f"the person's id check misses: {missed}")
    print(f"the person's id check fails on the sentence removed and reworded in each of the {len(PERSON_SKILLS)} "
          f"skills, on okf-standard's signing sentence and okf-distill's closing sentence removed and reworded, on "
          f"the closing sentence moved to step 7, and on each of the {len(PERSON_REVERTS)} lines reverted, each with "
          f"its own finding")


# The knowledge impact mode of okf-review (SDR-0033): the sentences it holds word for word, each once and in this
# order inside the mode
IMPACT_FIXED = (
    "It never decides the level alone: the person confirms or corrects it, and the level they give is the one "
    "recorded.",
    "It changes nothing in the bundle: no concept, no fragment and no `log.md` entry.",
    "The reference point is the one the person names, a commit, a tag or a branch; by default the branch the change "
    "will be merged into, never the last review of step 2.",
    "A `Knowledge Fragment`, an `index.md` and a `log.md` are not concepts here.",
    "The level of a change is the highest that any of its files reaches.",
    "Creating a decision, a policy, a requirement or an acceptance criterion, or changing what one says, is always "
    "level 2. Correcting a typo, a link or a path in one is level 1.",
    "Any other concept is level 2 only when what it states as a rule changes; otherwise level 1.",
    "A change that touches no concept and applies one is level 1.",
    "A change that touches no concept and applies none is level 0, and so is one that only adds fragments.",
    "Write nothing, the line included, before the person answers.",
    "Knowledge impact: <n>. Reason: <reason>. Confirmed by: <actor>",
    "The line goes in the pull request's description, on a line of its own outside any commit override block.",
    "When the person confirms no id, give no line and say that the pull request is missing its confirmation.",
)
IMPACT_DESCRIPTION = ("Its knowledge impact mode proposes the level of a change, 0, 1 or 2, for a person to confirm.",
                      "“knowledge impact”")
IMPACT_HEADING = "## Knowledge impact mode"
IMPACT_ROUTE = "follow **Knowledge impact mode** below instead of the steps."
IMPACT_CITE = "OKF-STANDARD §6.1"
IMPACT_SECTION = re.compile(r"^## Knowledge impact mode\n.*?(?=^## |\Z)", re.M | re.S)
# The mode names no decision of this repository, nothing that writes to the bundle and no vendor (AGENTS.md rule 5)
IMPACT_DENIED = re.compile(r"\b(?:SDR|DEC|ADR)-\d+|okf-capture|okf-fragment|okf-distill|okf_index|\* \*\*"
                           r"|\b(?i:AskUserQuestion|Claude|Copilot|Gemini|GitHub|gh)\b")
# Section 6.1 of the standard as SDR-0033 decides it, whole, between the last paragraph of section 6 and the rule
# above section 7
IMPACT_STANDARD_HEADING = "### 6.1 Knowledge impact"
IMPACT_STANDARD = """### 6.1 Knowledge impact

Knowledge impact is a level, 0, 1 or 2, given to a change by what it does to the bundle's concepts.

| Level | When | Example |
|---|---|---|
| 0 | The change touches no concept; adding only fragments is level 0 | A bug fix that changes no rule; a pull request that only adds a meeting's fragment |
| 1 | It applies existing concepts, or creates or edits concepts without changing a rule or decision | Code that implements a decision already recorded; clarifying a term's wording |
| 2 | It creates or changes a rule or decision | A new decision; a changed policy; a use case that now states a different rule |

- Creating a decision, a policy, a requirement or an acceptance criterion, or changing what one says, is always level 2. Correcting a typo, a link or a path in one is level 1.
- Any other concept is level 2 only when what it states as a rule changes; otherwise level 1.
- The knowledge impact mode of `okf-review` proposes the level with its reason, and a person confirms or corrects it. The skill never decides alone.
- The pull request's description records the level, the reason and who confirmed it, in one line outside any commit override block: `Knowledge impact: <n>. Reason: <reason>. Confirmed by: <actor>`. A pull request without the three is missing its confirmation.
- Knowledge impact is not change risk. How much damage a wrong change could do, and who may merge it, is a different measure with its own name, defined where changes are built and merged, not in this standard. The two can disagree, and a pull request may show both.
- A team that adopts the levels cites the plugin version whose standard it read. What a team does at each level, who approves and what waits, is that team's own rule, not this standard's."""
IMPACT_SIX_LAST = ("A concept is written, and a person verifies it at Human review, against `OKF-WRITING-GUIDE.md`: each "
                   "section holds only what its template's note says, and the concept follows the guide's eight style "
                   "rules.")
IMPACT_SEVEN = "\n\n---\n\n## 7. Conformance\n"
IMPACT_STANDARD_SECTION = re.compile(r"^### 6\.1 Knowledge impact\n.*?(?=\n+(?:---\n|#{2,3} )|\Z)", re.M | re.S)
# The standard's numbered sections, which section 6.1 leaves as they are
STANDARD_SECTIONS = ["## 1. Principles", "## 2. Directory structure", "## 3. Concept document",
                     "## 4. Profile type vocabulary", "## 5. Reserved files", "## 6. Knowledge lifecycle",
                     "## 7. Conformance", "## 8. Consumption by agents (Claude Code / Cowork)",
                     "## 9. Supported OKF and profile versions", "## 10. References"]


def _impact_skill_wrong(body: str) -> list[str]:
    """What a copy of okf-review lacks for its knowledge impact mode: the description's sentence and trigger, the
    routing line before the first section, one mode section, each fixed sentence once and, when every one is there
    once in one section, inside it in order; the citation of §6.1 and no denied name in the mode."""
    wrong = []
    found = re.search(r"^description: (.*)$", body, re.M)
    description = found.group(1) if found else ""
    wrong += [f"the description does not hold {t!r}" for t in IMPACT_DESCRIPTION if t not in description]
    head = body.split("\n## ", 1)[0]
    if not any(line.endswith(IMPACT_ROUTE) for line in head.splitlines()):
        wrong.append("no line before the first section routes to Knowledge impact mode")
    sections = body.splitlines().count(IMPACT_HEADING)
    if sections != 1:
        wrong.append(f"okf-review holds {sections} Knowledge impact mode sections, not one")
    counts = [body.count(s) for s in IMPACT_FIXED]
    wrong += [f"okf-review holds '{s}' {n} times, not once" for s, n in zip(IMPACT_FIXED, counts) if n != 1]
    mode = "\n".join(m.group(0) for m in IMPACT_SECTION.finditer(body))
    if sections == 1 and counts == [1] * len(IMPACT_FIXED):
        at = [mode.find(s) for s in IMPACT_FIXED]
        if -1 in at or at != sorted(at):
            wrong.append("the fixed sentences are not inside the mode in their order")
    if mode and IMPACT_CITE not in mode:
        wrong.append(f"the mode does not cite {IMPACT_CITE}")
    denied = sorted({m.group(0) for m in IMPACT_DENIED.finditer(mode)})
    if denied:
        wrong.append(f"the mode names {denied}")
    return wrong


def _impact_standard_wrong(body: str) -> list[str]:
    """What a copy of the standard lacks: its ten numbered sections as they are, one section 6.1 equal to
    IMPACT_STANDARD and, when it is, standing between the last paragraph of section 6 and the rule above section 7."""
    wrong = []
    numbered = [line for line in body.splitlines() if re.match(r"## \d+\. ", line)]
    if numbered != STANDARD_SECTIONS:
        wrong.append(f"the standard's numbered sections are {numbered}, not {STANDARD_SECTIONS}")
    n = body.splitlines().count(IMPACT_STANDARD_HEADING)
    if n != 1:
        return wrong + [f"the standard holds {n} sections 6.1 Knowledge impact, not one"]
    section = IMPACT_STANDARD_SECTION.search(body)
    if section.group(0) != IMPACT_STANDARD:
        wrong.append("section 6.1 differs from SDR-0033's text")
    elif not (body[:section.start()].endswith(IMPACT_SIX_LAST + "\n\n")
              and body[section.end():].startswith(IMPACT_SEVEN)):
        wrong.append("section 6.1 is not between the last paragraph of section 6 and the rule above section 7")
    return wrong


def _impact_skill_plants(source: str) -> dict[str, tuple[str, str]]:
    """The planted copies of okf-review, each with the start of the one finding it must give."""
    s = IMPACT_FIXED
    held = lambda i, n=0: f"okf-review holds '{s[i - 1]}' {n} times, not once"  # noqa: E731
    order = "the fixed sentences are not inside the mode in their order"
    reworded = lambda i, old, new: source.replace(s[i - 1], s[i - 1].replace(old, new, 1), 1)  # noqa: E731
    return {
        "sentence 1 removed": (source.replace(s[0], "", 1), held(1)),
        "sentence 2 replaced by a log entry": (source.replace(s[1], "It adds an entry to the log.", 1), held(2)),
        "a log entry's form after sentence 2": (
            source.replace(s[1], s[1] + " Then add `* **Update**: the level` to the log.", 1), "the mode names ['* **']"),
        "okf-fragment after sentence 13": (source.replace(s[12], s[12] + " Keep the answer with `okf-fragment`.", 1),
                                           "the mode names ['okf-fragment']"),
        "sentence 3 allowing the last review": (reworded(3, "never the last review of step 2",
                                                         "or the last review of step 2"), held(3)),
        "sentence 4 removed": (source.replace(s[3], "", 1), held(4)),
        "sentence 5 on the first file": (reworded(5, "the highest that any of its files reaches",
                                                  "the one its first file reaches"), held(5)),
        "sentence 6 unless the person says otherwise": (
            reworded(6, "is always level 2", "is level 2 unless the person says otherwise"), held(6)),
        "sentence 7 whenever edited": (reworded(7, "only when what it states as a rule changes; otherwise level 1",
                                                "whenever it is edited"), held(7)),
        "sentence 8 at level 0": (reworded(8, "level 1", "level 0"), held(8)),
        "sentence 9 removed": (source.replace(s[8], "", 1), held(9)),
        "sentence 10 until": (reworded(10, "before", "until"), held(10)),
        "sentence 11 doubled at the end": (source + "\n" + s[10] + "\n", held(11, 2)),
        "sentence 11 above sentence 10": (source.replace(s[10], "", 1).replace(s[9], s[10] + " " + s[9], 1), order),
        "sentence 12 above ## Steps": (source.replace(s[11], "", 1).replace("\n## Steps\n", f"\n{s[11]}\n\n## Steps\n", 1),
                                       order),
        "sentence 13 removed": (source.replace(s[12], "", 1), held(13)),
        "the routing line's ending removed": (source.replace(IMPACT_ROUTE, "", 1),
                                              "no line before the first section routes to Knowledge impact mode"),
        "a second mode section": (source + f"\n{IMPACT_HEADING}\n\nAs above.\n",
                                  "okf-review holds 2 Knowledge impact mode sections, not one"),
        "the description's sentence removed": (source.replace(IMPACT_DESCRIPTION[0] + " ", "", 1),
                                               f"the description does not hold {IMPACT_DESCRIPTION[0]!r}"),
        "the description's trigger removed": (source.replace(IMPACT_DESCRIPTION[1] + ", ", "", 1),
                                              f"the description does not hold {IMPACT_DESCRIPTION[1]!r}"),
        "§6.1 not cited": (source.replace(IMPACT_CITE, "the standard"), f"the mode does not cite {IMPACT_CITE}"),
        "SDR-0033 named": (source.replace(f"{IMPACT_CITE} defines", f"{IMPACT_CITE} and SDR-0033 define", 1),
                           "the mode names ['SDR-0033']"),
        "AskUserQuestion named": (source.replace("**Ask the person** to", "**Ask the person** with AskUserQuestion to", 1),
                                  "the mode names ['AskUserQuestion']"),
    }


def _impact_standard_plants(source: str) -> dict[str, tuple[str, str]]:
    """The planted copies of the standard, each with the start of the one finding it must give."""
    differs = "section 6.1 differs from SDR-0033's text"
    between = "section 6.1 is not between the last paragraph of section 6 and the rule above section 7"
    rows = IMPACT_STANDARD.splitlines()
    level2 = next(r for r in rows if r.startswith("| 2 |"))
    decision4 = next(r for r in rows if r.startswith("- The knowledge impact mode of"))
    section8 = "\n\n---\n\n## 8. "
    return {
        "the level 1 row narrowed": (source.replace(
            "or creates or edits concepts without changing a rule or decision", "or edits concepts", 1), differs),
        "the level 2 row removed": (source.replace(level2 + "\n", "", 1), differs),
        "a level 3 row added": (source.replace(level2, level2 + "\n| 3 | It removes a rule | A deleted policy |", 1),
                                differs),
        "the item of decision 4 removed": (source.replace(decision4 + "\n", "", 1), differs),
        "'not change risk' removed": (source.replace("Knowledge impact is not change risk. ", "", 1), differs),
        "the plugin version removed": (source.replace(
            "A team that adopts the levels cites the plugin version whose standard it read. ", "", 1), differs),
        "the team's rule given to the standard": (source.replace("is that team's own rule", "is set by this standard", 1),
                                                  differs),
        "the heading numbered 6.2": (source.replace(IMPACT_STANDARD_HEADING, "### 6.2 Knowledge impact", 1),
                                     "the standard holds 0 sections 6.1 Knowledge impact, not one"),
        "a section 11 added": (source + "\n## 11. Knowledge impact in practice\n", "the standard's numbered sections are"),
        "section 6.1 moved to the end of section 7": (source.replace("\n\n" + IMPACT_STANDARD, "", 1).replace(
            section8, "\n\n" + IMPACT_STANDARD + section8, 1), between),
        "the last paragraph of section 6 deleted": (source.replace(IMPACT_SIX_LAST + "\n\n", "", 1), between),
    }


def knowledge_impact(tmp: Path) -> None:
    """okf-review's knowledge impact mode (SDR-0033): its thirteen fixed sentences once each and in order inside the
    mode, its routing line, the description's sentence and trigger, the citation of OKF-STANDARD §6.1 and no decision,
    bundle writer or vendor named in it, in the source, the Copilot pack, the Cowork package and the agent package;
    the standard's section 6.1 as SDR-0033's text, between the last paragraph of section 6 and the rule above section
    7, with the ten numbered sections unchanged; each planted copy giving exactly its one finding (reads the m365 and
    copilot steps' output)"""
    places = {"source": PLUGIN / "skills", "Copilot pack": Path("dist/copilot/.github/skills"),
              "Cowork package": M365, "agent package": Path("dist/m365/agent-package/skills")}
    for where, root in places.items():
        wrong = _impact_skill_wrong(text(root / "okf-review" / "SKILL.md"))
        expect(not wrong, f"okf-review in the {where}: {'; '.join(wrong)}")
    standard_path = REF / "references" / "OKF-STANDARD.md"
    standard = text(standard_path)
    wrong = _impact_standard_wrong(standard)
    expect(not wrong, f"{standard_path}: {'; '.join(wrong)}")
    print(f"okf-review holds its knowledge impact mode, its {len(IMPACT_FIXED)} fixed sentences once each and in "
          f"order, in the {', '.join(places)}; {standard_path} holds section 6.1 as SDR-0033's text, between section 6 "
          f"and section 7, and its {len(STANDARD_SECTIONS)} numbered sections")

    source = text(places["source"] / "okf-review" / "SKILL.md")
    plants = [(name, body, finding, _impact_skill_wrong) for name, (body, finding) in _impact_skill_plants(source).items()]
    plants += [(name, body, finding, _impact_standard_wrong)
               for name, (body, finding) in _impact_standard_plants(standard).items()]
    missed = []
    for name, body, finding, finder in plants:
        got = finder(body)
        if body in (source, standard) or len(got) != 1 or not got[0].startswith(finding):
            missed.append(f"{name}: {got}")
        else:
            print(f"planted {name}: {got[0]}")
    expect(not missed, f"the knowledge impact check does not give exactly its one finding for: {missed}")
    print(f"each of the {len(plants)} planted copies gives exactly its one finding")


def bundles(tmp: Path) -> None:
    """this repo's bundles are on knowledge/3.0; the 2.0 fixture equals examples/knowledge at 00e510e, before
    its migration"""
    for bundle in (Path("knowledge"), EX):
        expect(not json.loads(uv(S / "okf_lint.py", bundle, "--json"))["profile_outdated"], f"{bundle}: profile outdated")
    archive = subprocess.run(["git", "archive", "00e510e", str(EX)], cwd=ROOT, capture_output=True, check=True).stdout
    frozen = tmp / "frozen"
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        if hasattr(tarfile, "data_filter"):
            tar.extractall(frozen, filter="data")
        else:
            tar.extractall(frozen)
    run("diff", "-r", frozen / EX, FIXTURES / "knowledge-2.0")
    print("knowledge and examples/knowledge on knowledge/3.0; the 2.0 fixture is frozen")


def index(tmp: Path) -> None:
    """every index.md of knowledge and examples/knowledge is what okf_index.py would write"""
    for bundle in (Path("knowledge"), EX):
        summary = last_line(uv(S / "okf_index.py", bundle, "--check", ok=(0, 1)))
        expect(summary == "0 index.md out of date", f"{bundle}: {summary}")
        print(bundle, summary)


def workflows(tmp: Path) -> None:
    """each workflow in .claude/workflows/ and the knowledge concept naming it in resource link both ways
    (DEC-0003 decision 5); each session's prompt file in build/sessions/ names the other session, DEC-0006 and the
    runbook, only paths that exist, in 25 lines at most (DEC-0006 decisions 1 and 7); just router and just worker
    start claude under the session's name with files that exist and each session's model and effort, and just
    sessions starts both recipes once each with hc run, in the background, without a parent and under those names,
    with the caller's PATH and just's absolute path, and shows each in the Herdr.app space okf-builder in a tab named
    after its recipe; run against stub programs, just sessions tells a missing herdr-app from a closed Herdr.app and
    its last line names only the sessions it placed; okf-layer-ticket.js starts with export const meta as a pure literal
    and, run with node (the step fails when node is not on PATH) with stubbed agents, gives the returns, agents called
    and prompts of okf-u00's tables: a classifier ruling owner, or not_blocking quoting an item of the bar, goes to
    for_owner and never to a fix agent; a rebase whose other changed files main already holds keeps its reviewed_sha,
    and the rebase prompt says such a file is not a finding and does not make only_conflicting false, and that any
    line added or altered outside the conflicting files is;
    fix agents and a resumed builder work on a detached HEAD; each of three planted bugs turns it red"""
    expect(shutil.which("node"), "node is not on PATH: the workflows step runs .claude/workflows/okf-layer-ticket.js "
           "with node and stubbed agents; install node and run it again")
    found = sorted(p.relative_to(ROOT) for p in (ROOT / ".claude" / "workflows").glob("*.js"))
    expect(found, "no workflow in .claude/workflows")
    resource = re.compile(r"^resource: (/\.claude/workflows/\S+)\s*$", re.M)
    concepts = [(str(p.relative_to(ROOT / "knowledge")), m.group(1))
                for p in sorted((ROOT / "knowledge").rglob("*.md"))
                for m in [resource.search(p.read_text(encoding="utf-8"))] if m]
    bad = [f"{r}: named by {c}, missing" for c, r in concepts if not (ROOT / r[1:]).is_file()]
    bad += [f"{w}: no concept names it in resource" for w in found if not [c for c, r in concepts if r == f"/{w}"]]
    bad += [f"{w}: does not name knowledge/{c}" for w in found for c, r in concepts
            if r == f"/{w}" and f"knowledge/{c}" not in (ROOT / w).read_text(encoding="utf-8")]
    expect(not bad, "; ".join(bad))
    print(len(found), "workflows linked both ways with", len(concepts), "concepts")
    _sessions(tmp)
    _layer_ticket(tmp)


SESSIONS = {"router": "okf-router-session", "worker": "okf-worker-session"}
METHOD = ("knowledge/base/decisions/DEC-0006-two-sessions-three-kinds-of-change.md", "knowledge/base/runbooks/build-in-layers.md")
SESSION_LINES = 25
ROUTER_SETTINGS = "build/sessions/router.settings.json"
ROUTER_DENY = "Edit(./**)"
SESSION_MODEL = {"router": ("claude-fable-5-2", "low"), "worker": ("claude-opus-5-5", "medium")}


def _in_repo(name: str) -> bool:
    path = (ROOT / name.lstrip("/")).resolve()
    return path.exists() and path.is_relative_to(ROOT)


def _sessions(tmp: Path) -> None:
    """A repository path in a prompt file is any run of path characters holding a slash, in backticks or not."""
    bad = []
    for recipe, session in SESSIONS.items():
        prompt = f"build/sessions/{recipe}.md"
        dry = subprocess.run(["just", "--dry-run", recipe, "--resume"], cwd=ROOT, capture_output=True, text=True)
        expect(dry.returncode == 0, f"just --dry-run {recipe} exited {dry.returncode}\n{dry.stderr.strip()}")
        words = dry.stderr.split()
        flags = dict(zip(words, words[1:]))
        if words[:1] != ["claude"] or flags.get("-n") != session:
            bad.append(f"just {recipe}: does not start claude -n {session}")
        model, effort = SESSION_MODEL[recipe]
        if (flags.get("--model"), flags.get("--effort")) != (model, effort):
            bad.append(f"just {recipe}: passes --model {flags.get('--model')} --effort {flags.get('--effort')}, "
                       f"not --model {model} --effort {effort}")
        if words[-1:] != ["--resume"]:
            bad.append(f"just {recipe}: its arguments do not reach claude")
        passed = {"--append-system-prompt-file": prompt}
        if recipe == "router":
            passed["--settings"] = ROUTER_SETTINGS
        for flag, file in passed.items():
            named = flags.get(flag)
            if named != file:
                bad.append(f"just {recipe}: {flag} names {named}, not {file}")
            if named and not (ROOT / named).is_file():
                bad.append(f"just {recipe}: names {named}, missing")
        if not (ROOT / prompt).is_file():
            bad.append(f"{prompt}: missing")
            continue
        body = (ROOT / prompt).read_text(encoding="utf-8")
        lines = len(body.splitlines())
        if lines > SESSION_LINES:
            bad.append(f"{prompt}: {lines} lines, over {SESSION_LINES}")
        if session not in body:
            bad.append(f"{prompt}: does not name its own session {session}")
        bad += [f"{prompt}: does not name the other session {other}" for other in SESSIONS.values()
                if other != session and other not in body]
        bad += [f"{prompt}: does not name {m}" for m in METHOD if m not in body]
        paths = sorted({m.rstrip(".") for m in re.findall(r"[\w.~-]*(?:/[\w.~-]*)+", body)})
        bad += [f"{prompt}: names {p}, missing from the repository" for p in paths if not _in_repo(p)]
    settings = ROOT / ROUTER_SETTINGS
    if settings.is_file():
        deny = json.loads(settings.read_text(encoding="utf-8")).get("permissions", {}).get("deny", [])
        if ROUTER_DENY not in deny:
            bad.append(f"{ROUTER_SETTINGS}: does not deny {ROUTER_DENY}")
    bad += _hc_sessions()
    bad += _sessions_run(tmp)
    expect(not bad, "; ".join(bad))
    print(len(SESSIONS), "session prompt files name each other and paths that exist; just", " and just ".join(SESSIONS),
          "pass them, the router's with a settings file that denies", ROUTER_DENY)
    print("; ".join(f"just {recipe} passes --model {model} --effort {effort}" for recipe, (model, effort) in SESSION_MODEL.items()))
    print("just sessions starts just", " and just ".join(SESSIONS), "once each with hc run --bg --no-parent, named",
          " and ".join(SESSIONS.values()) + ", through", " ".join(HC_ENV), "and just's absolute path")
    print("just sessions shows both in the Herdr.app space", SPACE + ", in the tabs", " and ".join(SESSIONS))
    print("just sessions, run against stub hc, claude, herdr-app and sleep in", len(SESSIONS_ROWS),
          "cases, gives each case's stdout, stderr and exit code exactly, calls hc label and herdr-app do with exactly "
          "the expected arguments and never calls hc run")


HC_ENV = ["/usr/bin/env", "PATH=$PATH"]
SPACE = "okf-builder"
HERDR_APP_STEPS = {
    rf"herdr-app do space\.new --name {SPACE}\b": f"create the Herdr.app space {SPACE} when it is missing",
    r'hc label "\$1" herdr\.space="\$space"': "label each session's terminal with herdr.space",
    r"herdr-app do tab\.rename\b": "name each session's tab",
    rf"\bplace {SESSIONS['router']} router\b": "place okf-router-session in the tab router",
    rf"\bplace {SESSIONS['worker']} worker\b": "place okf-worker-session in the tab worker",
}


def _hc_sessions() -> list[str]:
    """Read from just --dry-run sessions, which prints the recipe and runs nothing: hc is neither needed nor called.
    hc looks a program up on its server's PATH, so each terminal is given env by its absolute path, the caller's
    PATH and just by its absolute path; the recipe refuses to start when claude is not on that PATH."""
    dry = subprocess.run(["just", "--dry-run", "sessions"], cwd=ROOT, capture_output=True, text=True)
    expect(dry.returncode == 0, f"just --dry-run sessions exited {dry.returncode}\n{dry.stderr.strip()}")
    started, bad = [], []
    for line in re.findall(r"^\s*(hc run\b.*)$", dry.stderr, re.M):
        words = [w for w in shlex.split(line) if not w.startswith(">")]
        at = 2
        while at < len(words) and words[at].startswith("--"):
            at += 2 if words[at] in ("--name", "--cwd") else 1
        options, argv = words[:at], words[at:]
        flags = dict(zip(options, options[1:]))
        program = Path(argv[2]) if len(argv) == 4 else Path()
        resolvable = argv[:2] == HC_ENV and program.is_absolute() and program.name == "just" and program.is_file()
        command = f"just {argv[3]}" if resolvable else " ".join(argv)
        started.append((flags.get("--name"), command))
        if not resolvable:
            bad.append(f"just sessions: hc run for {flags.get('--name')} starts {command or 'no command'}, not "
                       f"{' '.join(HC_ENV)} and just by its absolute path: hc looks a program up on its server's PATH")
        bad += [f"just sessions: hc run for {command or 'no command'} lacks {flag}" for flag in ("--bg", "--no-parent")
                if flag not in options]
        if Path(flags.get("--cwd", "")).resolve() != ROOT.resolve():
            bad.append(f"just sessions: hc run for {command or 'no command'} has --cwd {flags.get('--cwd')}, not the repository root")
    expected = sorted((session, f"just {recipe}") for recipe, session in SESSIONS.items())
    if sorted(started, key=str) != expected:
        bad.append(f"just sessions: hc run starts {started}, not {expected} once each")
    if not re.search(r"^\s*if ! command -v claude\b", dry.stderr, re.M):
        bad.append("just sessions: does not refuse to start when claude is not on the PATH it hands to hc")
    if re.search(r"\bherdr (?:workspace|tab|pane)\b", dry.stderr):
        bad.append("just sessions: still drives herdr 0.9")
    for step, text in HERDR_APP_STEPS.items():
        if not re.search(step, dry.stderr):
            bad.append(f"just sessions: does not {text}")
    return bad


ALREADY = [f"sessions: {s} is already running" for s in SESSIONS.values()]
UNPLACED = {s: f"sessions: {s} is not in the Herdr.app space {SPACE}; reach it with hc attach {s}" for s in SESSIONS.values()}
ATTACH = " and ".join(f"hc attach {s}" for s in SESSIONS.values())
# Each case: whether herdr-app is on PATH, whether its ls succeeds, whether the space okf-builder exists, the sessions
# whose tab is in it, then the rest of stdout and the whole of stderr
SESSIONS_ROWS = {
    "herdr-app not on PATH": (False, False, False, (), [
        f"sessions: herdr-app is not on PATH, so the sessions were not placed in the Herdr.app space {SPACE}; "
        f"reach them with {ATTACH}"], []),
    "herdr-app ls fails": (True, False, False, (), [
        f"sessions: Herdr.app is not open, so neither session is in its window; reach them with {ATTACH}"], []),
    "both placed": (True, True, False, ("okf-router-session", "okf-worker-session"), [
        f"sessions: both are in the Herdr.app space {SPACE}, in the tabs router and worker"], []),
    "both placed, the space exists": (True, True, True, ("okf-router-session", "okf-worker-session"), [
        f"sessions: both are in the Herdr.app space {SPACE}, in the tabs router and worker"], []),
    "only okf-router-session placed": (True, True, True, ("okf-router-session",), [
        f"sessions: okf-router-session is in the Herdr.app space {SPACE}, in the tab router"],
        [UNPLACED["okf-worker-session"]]),
    "only okf-worker-session placed": (True, True, True, ("okf-worker-session",), [
        f"sessions: okf-worker-session is in the Herdr.app space {SPACE}, in the tab worker"],
        [UNPLACED["okf-router-session"]]),
    "neither placed": (True, True, True, (), [], [UNPLACED["okf-router-session"], UNPLACED["okf-worker-session"]]),
}
STUB_HC = """case "$1" in
    server|label|run) exit 0 ;;
    get) printf '{"name": "%s", "state": "live", "address": "terminal-%s"}\\n' "$3" "$3" ;;
    *) exit 1 ;;
esac
"""
STUB_SPACE = "space-1"
STUB_PLACEHOLDER = "placeholder-1"
LABELS = [f"label {s} herdr.space={STUB_SPACE}" for s in SESSIONS.values()]
RENAME = {s: f"do tab.rename --id tab-{s} --name {tab}" for tab, s in SESSIONS.items()}
# Each case's calls to hc label and to herdr-app do, in order
SESSIONS_CALLS = {
    "herdr-app not on PATH": ([], []),
    "herdr-app ls fails": ([], []),
    "both placed": (LABELS, [
        f"do space.new --name {SPACE} --folder {ROOT} --tab placeholder --focus false",
        RENAME["okf-router-session"], RENAME["okf-worker-session"],
        f"do tab.close --id {STUB_PLACEHOLDER} --confirmed true"]),
    "both placed, the space exists": (LABELS, [RENAME["okf-router-session"], RENAME["okf-worker-session"]]),
    "only okf-router-session placed": (LABELS, [RENAME["okf-router-session"]]),
    "only okf-worker-session placed": (LABELS, [RENAME["okf-worker-session"]]),
    "neither placed": (LABELS, []),
}


def _stub(path: Path, bash: str, body: str) -> None:
    """A bash script that records its arguments in calls.<name> beside it, using only bash's builtins"""
    calls = path.parent / f"calls.{path.name}"
    path.write_text(f"#!{bash}\nprintf '%s\\n' \"$*\" >> {shlex.quote(str(calls))}\n{body}", encoding="utf-8")
    path.chmod(0o755)


def _stub_path(stubs: Path) -> str:
    """The stub directory first, then the directories of bash, grep and seq, none of them ~/.local/bin or a directory
    that holds an hc or a herdr-app"""
    dirs = [str(stubs)]
    for program in ("bash", "grep", "seq"):
        found = shutil.which(program)
        expect(found, f"just sessions run: {program} is not on PATH")
        folder = Path(found).parent
        expect(folder != Path.home() / ".local" / "bin" and not any((folder / p).exists() for p in ("hc", "herdr-app")),
               f"just sessions run: {program} lives in {folder}, beside an hc or a herdr-app")
        if str(folder) not in dirs:
            dirs.append(str(folder))
    return ":".join(dirs)


def _calls(path: Path) -> list[str]:
    """The calls a stub recorded, one per line, or none when it was never called"""
    return path.read_text(encoding="utf-8").splitlines() if path.is_file() else []


def _sessions_run(tmp: Path) -> list[str]:
    """Runs the real recipe, just sessions, once per case of SESSIONS_ROWS, against stubs under tmp. Before each run,
    hc must resolve to its stub and herdr-app to its stub or to nothing on the run's PATH, or the check fails without
    running the recipe: the real hc and herdr-app are never called."""
    just, bash = shutil.which("just"), shutil.which("bash")
    expect(just and bash, "just sessions run: just or bash is not on PATH")
    bad = []
    for n, (case, (app, opens, space_exists, placed, rest, stderr)) in enumerate(SESSIONS_ROWS.items(), 1):
        stubs = tmp / "sessions-run" / str(n)
        stubs.mkdir(parents=True)
        _stub(stubs / "hc", bash, STUB_HC)
        _stub(stubs / "claude", bash, "exit 0\n")
        _stub(stubs / "sleep", bash, "exit 0\n")
        (stubs / "python3").symlink_to(sys.executable)
        if app:
            tabs = [{"id": f"tab-{s}", "terminals": [{"terminal": f"terminal-{s}"}]} for s in placed]
            spaces = [{"id": STUB_SPACE, "name": SPACE if space_exists else "other", "tabs": tabs}]
            (stubs / "ls.json").write_text(json.dumps({"spaces": spaces}), encoding="utf-8")
            answer = f"printf '%s\\n' \"$(<{shlex.quote(str(stubs / 'ls.json'))})\"" if opens else "exit 1"
            _stub(stubs / "herdr-app", bash, f"""case "$1 ${{2:-}}" in
    "ls ") {answer} ;;
    "do space.new") printf '{{"space": "{STUB_SPACE}", "tab": "{STUB_PLACEHOLDER}"}}\\n' ;;
    "do tab.rename"|"do tab.close") exit 0 ;;
    *) exit 1 ;;
esac
""")
        path = _stub_path(stubs)
        hc = shutil.which("hc", path=path)
        expect(hc == str(stubs / "hc"), f"just sessions run, {case}: hc resolves to {hc}, not the stub, on {path}")
        found = shutil.which("herdr-app", path=path)
        expect(found == (str(stubs / "herdr-app") if app else None),
               f"just sessions run, {case}: herdr-app resolves to {found} on {path}")
        proc = subprocess.run([just, "sessions"], cwd=ROOT, capture_output=True, text=True,
                              env={"PATH": path, "HOME": str(stubs), "TMPDIR": str(stubs)})
        got = (proc.returncode, proc.stdout, proc.stderr)
        want = (0, "".join(f"{line}\n" for line in ALREADY + rest), "".join(f"{line}\n" for line in stderr))
        if got != want:
            bad.append(f"just sessions, {case}: gives exit code, stdout and stderr {got!r}, not {want!r}")
        hc_calls, app_calls = _calls(stubs / "calls.hc"), _calls(stubs / "calls.herdr-app")
        bad += [f"just sessions, {case}: called hc {c}" for c in hc_calls if c.split()[:1] == ["run"]]
        labels, dos = SESSIONS_CALLS[case]
        got_labels = [c for c in hc_calls if c.split()[:1] == ["label"]]
        if got_labels != labels:
            bad.append(f"just sessions, {case}: calls hc {got_labels}, not {labels}")
        got_dos = [c for c in app_calls if c.split()[:1] == ["do"]]
        if got_dos != dos:
            bad.append(f"just sessions, {case}: calls herdr-app {got_dos}, not {dos}")
    return bad


# The okf-layer-ticket workflow run with node outside the workflow runtime, its agents stubbed (okf-u00)
LAYER_TICKET = Path(".claude/workflows/okf-layer-ticket.js")
LAYER_HARNESS = r"""
const fs = require("fs");
const [script, input] = process.argv.slice(2);
const src = fs.readFileSync(script, "utf8");
const AsyncFunction = (async () => {}).constructor;
const run = new AsyncFunction("args", "agent", "parallel", "phase", src.slice("export ".length));
(async () => {
  const out = [];
  for (const c of JSON.parse(fs.readFileSync(input, "utf8"))) {
    const calls = [];
    const agent = async (prompt, opts) => {
      calls.push({ label: opts.label, prompt, schema: opts.schema ?? null });
      const reply = c.replies[opts.label];
      return reply === undefined ? null : JSON.parse(JSON.stringify(reply));
    };
    const parallel = (fns) => Promise.all(fns.map((f) => f()));
    let result, error = null;
    try { result = await run(c.args, agent, parallel, () => {}); } catch (e) { error = String(e && e.stack || e); }
    out.push({ result, error, calls });
  }
  process.stdout.write(JSON.stringify(out));
})();
"""
LT_ARGS = {"ticket": "okf-t", "bead": "okf-t.1", "ticketPath": "/t/ticket.md", "commonPath": "/t/common.md"}
LT_F0 = {"severity": "blocking", "file": "a.md", "summary": "F0-SUMMARY fails", "why_blocking_per_bar": "F0-WHY"}
LT_F1 = {"severity": "fix", "file": "b.md", "summary": "F1-SUMMARY fails", "why_blocking_per_bar": "F1-WHY"}
LT_LABELS = {
    "pre": "preflight:okf-t", "build": "build:okf-t", "c0": "review:okf-t:correctness:r0", "t0": "review:okf-t:tests:r0",
    "k0": "classify:okf-t:r0", "fix1": "fix:okf-t:r1", "c1": "review:okf-t:correctness:r1",
    "t1": "review:okf-t:tests:r1", "k1": "classify:okf-t:r1", "fix2": "fix:okf-t:r2",
    "c2": "review:okf-t:correctness:r2", "t2": "review:okf-t:tests:r2",
}
CRITERION, CLOSED = "a criterion not met", "a file outside the closed list"


def _lt_rule(index: int, outcome: str, bar_item: str) -> dict:
    return {"index": index, "outcome": outcome, "bar_item": bar_item, "reason": f"R{index}"}


def _lt_replies(rulings: list[dict] | None, **more) -> dict:
    """Pre-flight proceeds, the builder returns PR 7 on okf-x, the correctness reviewer finds F0 and F1 and the tests
    reviewer nothing, both at one head; every later review finds nothing."""
    L = LT_LABELS
    replies = {L["pre"]: {"proceed": True, "false_premises": [], "ambiguities": [], "owner_decisions": []},
               L["build"]: {"pr_number": 7, "branch": "okf-x", "criteria": [], "unclear": [], "stopped_reason": ""},
               L["c0"]: {"head_sha": "h0", "findings": [LT_F0, LT_F1]}, L["t0"]: {"head_sha": "h0", "findings": []},
               L["c1"]: {"head_sha": "h1", "findings": []}, L["t1"]: {"head_sha": "h1", "findings": []},
               L["c2"]: {"head_sha": "h2", "findings": []}, L["t2"]: {"head_sha": "h2", "findings": []}}
    if rulings is not None:
        replies[L["k0"]] = {"rulings": rulings}
    replies.update(more)
    return replies


def _lt_owner(f: dict, bar_item: str, reason: str, rnd: int) -> dict:
    return {**f, "bar_item": bar_item, "reason": reason, "round": rnd}


def _lt_history(rnd: int, findings: list, blocking: list, for_owner: list, failed: bool = False) -> dict:
    return {"round": rnd, "findings": findings, "blocking": blocking, "for_owner": for_owner, "classifier_failed": failed}


def _lt_cases() -> list[tuple[str, dict, dict, dict]]:
    """(name, args, replies, what the case expects): table A's rows, the fix entry, table B's replies and table C's
    builders. An expected key of the return is compared as a whole value; labels is the list of agents called;
    fix_has / fix_lacks and build_has / build_lacks are texts the fix or builder prompt holds or does not hold."""
    L, F0, F1 = LT_LABELS, LT_F0, LT_F1
    no_fix = [L["pre"], L["build"], L["c0"], L["t0"], L["k0"]]
    one_fix = no_fix + [L["fix1"], L["c1"], L["t1"]]
    after = _lt_history(1, [], [], [])
    lists_f0 = {"fix_has": ["- a.md: F0-SUMMARY fails"], "fix_lacks": ["F1-SUMMARY"]}
    quiet = {L["c0"]: {"head_sha": "h0", "findings": []}}
    cases = [
        ("A1", LT_ARGS, _lt_replies([_lt_rule(0, "not_blocking", "none"), _lt_rule(1, "not_blocking", "none")]),
         {"labels": no_fix, "rounds": 0, "open_blocking": [], "for_owner": [], "classifier_failed": False,
          "history": [_lt_history(0, [F0, F1], [], [])]}),
        ("A2", LT_ARGS, _lt_replies([_lt_rule(0, "blocking", CRITERION), _lt_rule(1, "not_blocking", "none")]),
         {"labels": one_fix, "rounds": 1, "open_blocking": [], "for_owner": [], "classifier_failed": False,
          "history": [_lt_history(0, [F0, F1], [{**F0, "bar_item": CRITERION}], []), after], **lists_f0}),
        ("A3", LT_ARGS, _lt_replies([_lt_rule(0, "owner", CLOSED), _lt_rule(1, "not_blocking", "none")]),
         {"labels": no_fix, "rounds": 0, "open_blocking": [], "for_owner": [_lt_owner(F0, CLOSED, "R0", 0)],
          "classifier_failed": False, "history": [_lt_history(0, [F0, F1], [], [_lt_owner(F0, CLOSED, "R0", 0)])]}),
        ("A4", LT_ARGS, _lt_replies([_lt_rule(0, "not_blocking", CLOSED), _lt_rule(1, "not_blocking", "none")]),
         {"labels": no_fix, "rounds": 0, "open_blocking": [], "for_owner": [_lt_owner(F0, CLOSED, "R0", 0)],
          "classifier_failed": False, "history": [_lt_history(0, [F0, F1], [], [_lt_owner(F0, CLOSED, "R0", 0)])]}),
        ("A5", LT_ARGS, _lt_replies([_lt_rule(0, "blocking", CRITERION), _lt_rule(1, "owner", CLOSED)]),
         {"labels": one_fix, "rounds": 1, "open_blocking": [], "for_owner": [_lt_owner(F1, CLOSED, "R1", 0)],
          "classifier_failed": False,
          "history": [_lt_history(0, [F0, F1], [{**F0, "bar_item": CRITERION}], [_lt_owner(F1, CLOSED, "R1", 0)]),
                      after], **lists_f0}),
        # Row 6: the classifier rules on F0 only, so the reviewers' labels decide: F0 (labelled blocking) is fixed, F1
        # (labelled fix) is not; history[0] holds the row's columns, the final return those after the fix round
        ("A6", LT_ARGS, _lt_replies([_lt_rule(0, "not_blocking", "none")]),
         {"labels": one_fix, "rounds": 1, "open_blocking": [], "for_owner": [], "classifier_failed": False,
          "history": [_lt_history(0, [F0, F1], [F0], [], True), after], **lists_f0}),
        ("A7", LT_ARGS, _lt_replies([_lt_rule(0, "blocking", "none"), _lt_rule(1, "not_blocking", "none")]),
         {"labels": one_fix, "rounds": 1, "open_blocking": [], "for_owner": [], "classifier_failed": False,
          "history": [_lt_history(0, [F0, F1], [{**F0, "bar_item": "none"}], []), after], **lists_f0}),
        # The fix entry starts from the findings given; round 1's review finds F0 and F1 and rules as row 5
        ("fix entry", {**LT_ARGS, "fix": {"pr": 7, "branch": "okf-x", "findings": [F0]}},
         _lt_replies(None, **{L["c1"]: {"head_sha": "h1", "findings": [F0, F1]},
                              L["k1"]: {"rulings": [_lt_rule(0, "blocking", CRITERION), _lt_rule(1, "owner", CLOSED)]}}),
         {"labels": [L["fix1"], L["c1"], L["t1"], L["k1"], L["fix2"], L["c2"], L["t2"]], "rounds": 2,
          "open_blocking": [], "for_owner": [_lt_owner(F1, CLOSED, "R1", 1)], "classifier_failed": False,
          "history": [_lt_history(1, [F0, F1], [{**F0, "bar_item": CRITERION}], [_lt_owner(F1, CLOSED, "R1", 1)]),
                      _lt_history(2, [], [], [])]}),
        ("C fix round", LT_ARGS, _lt_replies([_lt_rule(0, "blocking", CRITERION), _lt_rule(1, "not_blocking", "none")]),
         {"labels": one_fix, "fix_has": ["git switch --detach origin/okf-x", "git push origin HEAD:okf-x",
                                         "never create a local branch and never check one out"],
          "fix_lacks": ["git checkout okf-x"]}),
        ("C resumed builder", {**LT_ARGS, "continueBranch": "okf-x"}, _lt_replies([], **quiet),
         {"labels": no_fix[:4], "build_has": ["git switch --detach okf-x", "git push origin HEAD:refs/heads/okf-x"],
          "build_lacks": ["git checkout okf-x"]}),
        ("C fresh builder", LT_ARGS, _lt_replies([], **quiet),
         {"labels": no_fix[:4], "build_has": ["git fetch origin; git checkout -b okf-t-1 origin/main). Implement",
                                              "Commit, push, and open a DRAFT PR to main with gh (gh auth switch"],
          "build_lacks": ["--detach", "HEAD:"]}),
    ]
    rebase = {**LT_ARGS, "rebase": {"pr": 7, "reviewed_sha": "r0", "files": ["a.md"]}}
    on_main = ["knowledge/base/systems/index.md"]
    for name, reply, sha in (
            ("B1", {"head_sha": "h", "changed_files": ["a.md", *on_main], "only_conflicting": True, "findings": [],
                    "already_on_main": on_main}, "h"),
            ("B2", {"head_sha": "h", "changed_files": ["a.md", "c.md"], "only_conflicting": False,
                    "findings": ["c.md: a line altered"], "already_on_main": []}, None),
            ("B3", {"head_sha": "h", "changed_files": ["a.md", "x.md"], "only_conflicting": True,
                    "findings": ["x.md: a line added"], "already_on_main": []}, None),
            ("B4", None, None)):
        cases.append((name, rebase, {"rebase:okf-t": reply} if reply else {},
                      {"labels": ["rebase:okf-t"], "rebase": reply, "reviewed_sha": sha}))
    return cases


def _lt_run(script: Path, tmp: Path) -> tuple[list[str], list[dict]]:
    """Every case run on script with node: the names of the cases that differ from the tables, each with why, and the
    recorded calls of each case."""
    cases = _lt_cases()
    tmp.mkdir(parents=True, exist_ok=True)
    (tmp / "harness.js").write_text(LAYER_HARNESS, encoding="utf-8")
    (tmp / "cases.json").write_text(json.dumps([{"args": a, "replies": r} for _, a, r, _ in cases]), encoding="utf-8")
    out = json.loads(run("node", tmp / "harness.js", script, tmp / "cases.json"))
    failed, calls = [], []
    for (name, _, _, want), got in zip(cases, out):
        calls.append(got["calls"])
        if got["error"]:
            failed.append(f"{name}: the script threw {got['error'].splitlines()[0]}")
            continue
        result = got["result"] or {}
        bad = [f"{k} is {json.dumps(result[k])}" if k in result else f"no key {k}" for k, v in want.items()
               if k not in ("labels", "fix_has", "fix_lacks", "build_has", "build_lacks") and result.get(k, ...) != v]
        labels = [c["label"] for c in got["calls"]]
        if labels != want["labels"]:
            bad.append(f"labels {labels}")
        for role, label in (("fix", LT_LABELS["fix1"]), ("build", LT_LABELS["build"])):
            prompt = next((c["prompt"] for c in got["calls"] if c["label"] == label), "")
            bad += [f"{role} prompt lacks {t!r}" for t in want.get(f"{role}_has", []) if t not in prompt]
            bad += [f"{role} prompt holds {t!r}" for t in want.get(f"{role}_lacks", []) if t in prompt]
        if bad:
            failed.append(f"{name}: " + "; ".join(bad))
    return failed, calls


# What the rebase prompt says of already_on_main and of a finding, each of which the reviewer must be told
REBASE_WORDS = ("it is not a finding", "it does not make only_conflicting false",
                "any line added or altered outside the conflicting files is a finding")

# Bugs planted in the script, each of which the cases must catch: (what, text in the script, replacement, cases red)
LT_PLANTS = (
    ("a ruling with outcome owner treated as blocking", "if (r.outcome === 'blocking') return 'blocking'",
     "if (r.outcome === 'blocking' || r.outcome === 'owner') return 'blocking'", {"A3", "A5"}),
    ("the bar_item test removed",
     "if (r.outcome === 'not_blocking' && NONE.includes(String(r.bar_item ?? '').trim().toLowerCase()))",
     "if (r.outcome === 'not_blocking')", {"A4"}),
    ("git checkout of the branch restored in the fix prompt", "git switch --detach origin/${build.branch}",
     "git checkout ${build.branch}", {"C fix round"}),
)

# A JavaScript object literal: once its strings are removed, only braces, brackets, colons, commas, numbers,
# true/false/null and keys followed by a colon are left
META_RE = re.compile(r"export const meta = (\{.*?\n\})\n", re.S)
JS_STRING = re.compile(r"""'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*\"""")
NOT_LITERAL = re.compile(r"[^\s{}\[\]:,\w.+\-]|\b(?!(?:true|false|null)\b)[A-Za-z_$][\w$]*\b(?!\s*:)")


def _layer_ticket(tmp: Path) -> None:
    """okf-layer-ticket.js under node with stubbed agents: tables A, B and C of okf-u00 and three planted bugs."""
    src = text(LAYER_TICKET)
    m = META_RE.match(src)
    expect(m, f"{LAYER_TICKET} does not start with export const meta = {{...}}")
    left = NOT_LITERAL.findall(JS_STRING.sub("0", m.group(1)))
    expect(not left, f"{LAYER_TICKET}: meta is not a pure literal (holds {left[:5]})")
    failed, calls = _lt_run(ROOT / LAYER_TICKET, tmp / "layer-ticket")
    expect(not failed, f"{LAYER_TICKET} under stubbed agents differs from okf-u00's tables: " + " | ".join(failed))
    names = [c[0] for c in _lt_cases()]
    rebase = calls[names.index("B1")][0]
    required = (rebase["schema"] or {}).get("required", [])
    expect("already_on_main" in required, f"the REBASE schema does not require already_on_main: {required}")
    expect("already_on_main" in rebase["prompt"], "the rebase prompt does not name already_on_main")
    for words in REBASE_WORDS:
        expect(words in rebase["prompt"], f"the rebase prompt does not say {words!r}")
    classify = next(c["prompt"] for c in calls[names.index("A1")] if c["label"] == LT_LABELS["k0"])
    words = ("outcome blocking when", "owner when", "not_blocking otherwise", 'a not_blocking ruling quotes bar_item "none"')
    expect(all(w in classify for w in words), f"the classifier's prompt does not name each of {words}")
    print(f"{LAYER_TICKET} under node: meta a pure literal; {len(names)} stubbed runs match tables A, B and C;"
          " the REBASE schema requires already_on_main and the rebase prompt says how it is read;"
          " the classifier's prompt names the three outcomes and \"none\"")
    for what, old, new, red in LT_PLANTS:
        expect(src.count(old) == 1, f"{LAYER_TICKET} holds {old!r} {src.count(old)} times, not once, to plant {what}")
        planted = tmp / "layer-ticket" / "planted.js"
        planted.write_text(src.replace(old, new), encoding="utf-8")
        got = {f.split(":")[0] for f in _lt_run(planted, tmp / "layer-ticket")[0]}
        expect(red <= got, f"planted {what}: cases {sorted(red - got)} stay green")
        print(f"planted {what}: {', '.join(sorted(got))} red")


def obsidian_setup(tmp: Path) -> None:
    """this repo's committed Obsidian setup equals okf_obsidian.py's output for the bundle with its Domain Profile
    (ADR-0032 decision 5)"""
    viewer = tmp / "obsidian"
    shutil.copytree(ROOT / "knowledge", viewer, symlinks=True)
    shutil.rmtree(viewer / ".obsidian", ignore_errors=True)
    (viewer / "knowledge.base").unlink(missing_ok=True)
    uv(S / "okf_obsidian.py", viewer)
    for f in (".obsidian/app.json", ".obsidian/.gitignore", "knowledge.base"):
        expect((ROOT / "knowledge" / f).read_bytes() == (viewer / f).read_bytes(),
               f"knowledge/{f} differs from okf_obsidian.py's output: run just obsidian --force")
    print("knowledge/ viewer setup matches okf_obsidian.py")


def _viewer_file(name: str) -> bool:
    return name.endswith("okf_viewer.py") or "okf-standard/viewer/" in name


def viewer_files(root: Path) -> list[str]:
    """The Knowledge Viewer's files under root, inside its zips too: okf_viewer.py and okf-standard/viewer/."""
    import zipfile

    found = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and _viewer_file(p.relative_to(root).as_posix())]
    for z in root.rglob("*.zip"):
        with zipfile.ZipFile(z) as zf:
            found += [f"{z.relative_to(root).as_posix()}:{n}" for n in zf.namelist() if _viewer_file(n)]
    return sorted(found)


# The Graph view's data logic: one function in a script block of its own in the template, run here with node
GRAPH_MODEL_RE = re.compile(r'<script id="okf-graph-model">\n(.*?)</script>', re.S)
GRAPH_HARNESS = """
const input = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
process.stdout.write(JSON.stringify(input.states.map((s) => okfGraphModel(input.concepts, s))));
"""
# Bugs planted in the function, each of which the synthetic list must catch: (what, text in the function, replacement)
GRAPH_PLANTS = (
    ("an edge with an end not shown", "    if (!shown.has(source) || !shown.has(target)) return;\n", ""),
    ("an edge for each superseded_by entry without checking the reverse",
     '    for (const t of c.superseded_by || []) add(t, c.path, "supersedes");\n',
     '    for (const t of c.superseded_by || []) if (t !== c.path && shown.has(t) && shown.has(c.path)) '
     'edges.push({ source: t, target: c.path, kind: "supersedes" });\n'),
    ("a degree counting one end of an edge only", "    degree.set(e.target, degree.get(e.target) + 1);\n", ""),
    ("a node carrying a label", "n.degree = degree.get(n.id);", "Object.assign(n, { degree: degree.get(n.id), label: n.title });"),
    ("a node carrying hub as null", "n.degree = degree.get(n.id);", "Object.assign(n, { degree: degree.get(n.id), hub: null });"),
)
# Keys a node of the Graph view's data never carries: the view draws no short label and no hub
GRAPH_GONE_KEYS = ("label", "hub")
# Words the template never holds: the label and hub rules are gone from the page, not only from the function's output
GRAPH_GONE_WORDS = ("labelOf", "hubs")


def _utf16(s: str) -> bytes:
    """The order of JavaScript's default sort: UTF-16 code units."""
    return s.encode("utf-16-be")


def graph_expected(concepts: list[dict], state: dict) -> dict:
    """The Graph view's nodes, edges, legend and tags by the rules of okf-1lj.5, from concepts.json alone. The filters
    apply together; a type that is no text, or empty, is "Untyped"; a title that is no text is "" for the search.
    attrs: each node's degree (the edges at either end of it), sorted by id."""
    q = str(state.get("search") or "").strip().lower()
    hidden, tag = set(state.get("hidden") or []), state.get("tag")

    def type_of(c: dict) -> str:
        return c["type"] if isinstance(c.get("type"), str) and c["type"] != "" else "Untyped"

    admitted = [c for c in concepts if state.get("fragments") or c["layer"] != "fragments"]
    counts: dict[str, int] = {}
    for c in admitted:
        counts[type_of(c)] = counts.get(type_of(c), 0) + 1
    shown = [c["path"] for c in admitted if type_of(c) not in hidden
             and (not q or q in (c["title"] if isinstance(c.get("title"), str) else "").lower() or q in c["path"].lower())
             and (tag is None or tag in c.get("tags", []))]
    edges = set()
    for c in admitted:
        edges |= {(c["path"], t, "link") for t in c["links"]}
        edges |= {(c["path"], t, "supersedes") for t in c["supersedes"]}
        edges |= {(t, c["path"], "supersedes") for t in c["superseded_by"]}
    kept = sorted(e for e in edges if e[0] != e[1] and {e[0], e[1]} <= set(shown))
    degree = {p: sum((e[0] == p) + (e[1] == p) for e in kept) for p in shown}
    return {"nodes": sorted(shown), "edges": kept,
            "attrs": sorted(({"id": p, "degree": degree[p]} for p in shown), key=lambda a: a["id"]),
            "legend": [{"type": t, "count": counts[t], "hidden": t in hidden} for t in sorted(counts, key=_utf16)],
            "tags": sorted({t for c in admitted for t in c.get("tags", [])}, key=_utf16)}


def _graph_run(code: str, concepts: list[dict], states: list[dict], tmp: Path) -> list[dict]:
    """okfGraphModel run with node on each state, its nodes and edges as sorted lists (a duplicate kept), each node's
    degree as a whole value (a key it lacks is None), and the nodes carrying a key of GRAPH_GONE_KEYS, whatever its
    value, null included."""
    tmp.mkdir(parents=True, exist_ok=True)
    (tmp / "model.js").write_text(code + GRAPH_HARNESS, encoding="utf-8")
    (tmp / "input.json").write_text(json.dumps({"concepts": concepts, "states": states}), encoding="utf-8")
    out = json.loads(run("node", tmp / "model.js", tmp / "input.json"))
    return [{"nodes": sorted(n["id"] for n in r["nodes"]),
             "edges": sorted((e["source"], e["target"], e["kind"]) for e in r["edges"]),
             "attrs": sorted(({"id": n["id"], "degree": n.get("degree")} for n in r["nodes"]), key=lambda a: a["id"]),
             "gone": sorted((n["id"], k) for n in r["nodes"] for k in GRAPH_GONE_KEYS if k in n),
             "legend": r["legend"], "tags": r["tags"]} for r in out]


def graph_never(label: str, name: str, g: dict) -> None:
    """What the Graph view's data never holds: a node with a key label or hub, whatever its value."""
    if g["gone"]:
        raise Fail(f"{label}, {name}: a node carries a key the view no longer has: {g['gone'][:3]}")


def graph_words(page: str, where: str) -> None:
    """The template holds none of GRAPH_GONE_WORDS."""
    held = [w for w in GRAPH_GONE_WORDS if w in page]
    expect(not held, f"{where}: the template still holds {held}")


def _graph_compare(label: str, code: str, concepts: list[dict], states: list[tuple[str, dict]], tmp: Path) -> list[dict]:
    got = _graph_run(code, concepts, [s for _, s in states], tmp)
    for (name, state), g in zip(states, got):
        graph_never(label, name, g)
        want = graph_expected(concepts, state)
        for part in ("nodes", "edges", "attrs", "legend", "tags"):
            if g[part] != want[part]:
                extra = [x for x in g[part] if g[part].count(x) > want[part].count(x)][:3]
                missing = [x for x in want[part] if want[part].count(x) > g[part].count(x)][:3]
                raise Fail(f"{label}, {name}: the graph function's {part} differ from the rules "
                           f"({len(g[part])} against {len(want[part])}; extra {extra}, missing {missing})")
    return got


def _gc(path: str, type_, title, links=(), sup=(), sup_by=(), tags=(), status="draft") -> dict:
    layer = "root" if path.count("/") == 1 else path.split("/")[1]
    return {"path": path, "type": type_, "title": title, "status": status, "layer": layer, "links": list(links),
            "supersedes": list(sup), "superseded_by": list(sup_by), "tags": list(tags)}


# One concept list covering every row of okf-1lj.5's table, with the nodes and edges each state gives, written out
GRAPH_SYNTHETIC = [
    _gc("/project.md", "Project", "Project", links=["/base/a.md"], tags=["x"]),
    _gc("/base/a.md", "Term", "Alpha", links=["/base/b.md", "/base/a.md", "/base/missing.md", "/fragments/f.md",
                                              "/base/b.md"], tags=["x", "y"]),
    _gc("/base/b.md", "Term", "Beta", links=["/base/a.md"], tags=["y"]),
    _gc("/base/c.md", "Decision", "Platform package exporters", links=["/base/s.md", "/base/f.md"],
        sup=["/base/d.md", "/base/d.md", "/base/c.md", "/base/nowhere.md", "/base/s.md"]),
    _gc("/base/d.md", "Decision", "Delta", sup_by=["/base/c.md"], status="deprecated"),
    _gc("/base/e.md", "Decision", "Epsilon", sup_by=["/base/f.md"], status="deprecated"),
    _gc("/base/f.md", "Decision", "OKF standard: profile knowledge/3.0, the layers and the types",
        links=["/base/c.md", "/base/s.md"]),
    _gc("/base/g.md", "Term", "<b>Markup</b>", links=["/base/s.md"], tags=["<i>t</i>"]),
    _gc("/base/s.md", "Decision", "SDR-0015: Knowledge projections are declared in the profile",
        links=["/base/c.md", "/base/f.md", "/base/g.md"], sup=["/base/c.md", "/base/f.md"], sup_by=["/base/c.md"]),
    _gc("/base/terms/a.md", "Term", ""),
    _gc("/base/u.md", "Term", "\U0001F642" * 30),
    _gc("/base/terms/a-file-name-of-more-than-thirty-characters.md", "Term", ""),
    _gc("/base/v.md", "Term", "ABCDEFGHIJKLMNOPQRSTUVWXYZABCD-1: an identifier of 32 characters"),
    _gc("/base/w.md", "Term", "ADR-0017 no colon here"),
    _gc("/base/x.md", "Term", "adr-0018: lowercase"),
    _gc("/base/h.md", "Term", "Eta", links=["/base/i.md"], sup=["/base/i.md"]),
    _gc("/base/i.md", "Term", "Iota", sup_by=["/base/h.md"], status="deprecated"),
    _gc("/base/n.md", None, None, links=["/base/a.md"]),
    _gc("/base/Z.md", 7, 42),
    _gc("/fragments/f.md", "Knowledge Fragment", "Meeting", links=["/base/a.md"], sup=["/base/g.md"]),
]
_GBASE = ["/base/a.md", "/base/b.md", "/base/c.md", "/base/d.md", "/base/e.md", "/base/f.md", "/base/g.md", "/base/h.md",
          "/base/i.md", "/base/n.md", "/base/s.md", "/base/terms/a.md",
          "/base/terms/a-file-name-of-more-than-thirty-characters.md", "/base/u.md", "/base/v.md", "/base/w.md", "/base/x.md", "/base/Z.md", "/project.md"]
_GEDGES = [("/base/a.md", "/base/b.md", "link"), ("/base/b.md", "/base/a.md", "link"),
           ("/base/c.md", "/base/d.md", "supersedes"), ("/base/f.md", "/base/e.md", "supersedes"),
           ("/base/h.md", "/base/i.md", "link"), ("/base/h.md", "/base/i.md", "supersedes"),
           ("/base/n.md", "/base/a.md", "link"), ("/project.md", "/base/a.md", "link"),
           ("/base/c.md", "/base/s.md", "link"), ("/base/c.md", "/base/f.md", "link"), ("/base/c.md", "/base/s.md", "supersedes"),
           ("/base/f.md", "/base/c.md", "link"), ("/base/f.md", "/base/s.md", "link"),
           ("/base/s.md", "/base/c.md", "link"), ("/base/s.md", "/base/f.md", "link"), ("/base/s.md", "/base/g.md", "link"),
           ("/base/s.md", "/base/c.md", "supersedes"), ("/base/s.md", "/base/f.md", "supersedes"),
           ("/base/g.md", "/base/s.md", "link")]
_GDECISIONS = ("/base/c.md", "/base/d.md", "/base/e.md", "/base/f.md", "/base/s.md")
# Each node's degree in the defaults, written out: path: degree
GRAPH_ATTRS = {
    "/base/s.md": 9, "/base/c.md": 7, "/base/f.md": 6, "/base/terms/a.md": 0, "/base/g.md": 2, "/base/Z.md": 0,
    "/base/n.md": 1, "/base/u.md": 0, "/base/a.md": 4, "/base/b.md": 2,
    "/base/terms/a-file-name-of-more-than-thirty-characters.md": 0, "/base/v.md": 0, "/base/w.md": 0, "/base/x.md": 0,
    "/base/d.md": 1, "/base/e.md": 1, "/base/h.md": 2, "/base/i.md": 2, "/project.md": 1,
}
# (state name, state, nodes, edges): the table's rows by name
GRAPH_CASES = [
    ("defaults: no fragment, deprecated ones included; two link edges for A<->B; one supersedes edge for C supersedes D "
     "with D superseded_by C and the entry written twice; F to E from E's superseded_by alone; a link and a supersedes "
     "edge for H to I; no edge for a self-link, a self-supersedes or a target that is no concept",
     {}, _GBASE, _GEDGES),
    ("fragments on: every concept, the fragment's links and supersedes edge too", {"fragments": True},
     sorted(_GBASE + ["/fragments/f.md"]),
     sorted(_GEDGES + [("/base/a.md", "/fragments/f.md", "link"), ("/fragments/f.md", "/base/a.md", "link"),
                       ("/fragments/f.md", "/base/g.md", "supersedes")])),
    ("type Decision hidden: none of it, no edge with an end of it", {"hidden": ["Decision"]},
     [p for p in _GBASE if p not in _GDECISIONS],
     [e for e in _GEDGES if e[0] not in _GDECISIONS and e[1] not in _GDECISIONS]),
    ("type Untyped hidden: a type that is no text, or none, is Untyped", {"hidden": ["Untyped"]},
     [p for p in _GBASE if p not in ("/base/n.md", "/base/Z.md")], [e for e in _GEDGES if e[0] != "/base/n.md"]),
    ("search ' TA ': title, case ignored, trimmed", {"search": " TA "},
     ["/base/b.md", "/base/d.md", "/base/f.md", "/base/h.md", "/base/i.md"],
     [("/base/h.md", "/base/i.md", "link"), ("/base/h.md", "/base/i.md", "supersedes")]),
    ("search '/BASE/N': a null title matches on its path, case ignored", {"search": "/BASE/N"}, ["/base/n.md"], []),
    ("search '42': a title that is no text never matches", {"search": "42"}, [], []),
    ("search '/base/z': a path matches with case ignored", {"search": "/base/z"}, ["/base/Z.md"], []),
    ("tag y", {"tag": "y"}, ["/base/a.md", "/base/b.md"],
     [("/base/a.md", "/base/b.md", "link"), ("/base/b.md", "/base/a.md", "link")]),
    ("fragments on, Untyped hidden, search 'p' and tag x together", {"fragments": True, "hidden": ["Untyped"],
                                                                     "search": "p", "tag": "x"},
     ["/base/a.md", "/project.md"], [("/project.md", "/base/a.md", "link")]),
]


def graph_check(tmp: Path) -> None:
    """okfGraphModel, run with node, against the rules on the synthetic list (whose expected nodes and edges are written
    out) and on each bundle's concepts.json; then each planted bug turns the synthetic check red. The template holds
    none of GRAPH_GONE_WORDS, a copy holding either failing the check."""
    page = (ROOT / REF / "viewer" / "index.html").read_text(encoding="utf-8")
    graph_words(page, "the template")
    for w in GRAPH_GONE_WORDS:
        try:
            graph_words(page + f"<!-- {w} -->\n", f"a copy holding {w}")
        except Fail as e:
            print(f"planted {w} in a copy of the template: red ({e})")
        else:
            raise Fail(f"graph_words passes on a copy of the template holding {w}")
    code = GRAPH_MODEL_RE.findall(page)
    expect(len(code) == 1 and "function okfGraphModel(" in code[0],
           "the template holds no one <script id=\"okf-graph-model\"> block defining okfGraphModel")
    code = code[0]
    touched = [w for w in ("document", "window", "d3", "S.", "$(") if w in code]
    expect(not touched, f"the graph function reads the page or d3: it holds {touched}")
    states = [(name, state) for name, state, _, _ in GRAPH_CASES]
    for (name, state, nodes, edges) in GRAPH_CASES:
        want = graph_expected(GRAPH_SYNTHETIC, state)
        expect((want["nodes"], want["edges"]) == (sorted(nodes), sorted(edges)),
               f"synthetic, {name}: the rules give {want['nodes']} {want['edges']}")
    got = _graph_compare("synthetic", code, GRAPH_SYNTHETIC, states, tmp / "graph")
    expect(got[0]["legend"] == [{"type": "Decision", "count": 5, "hidden": False}, {"type": "Project", "count": 1, "hidden": False},
                                {"type": "Term", "count": 11, "hidden": False}, {"type": "Untyped", "count": 2, "hidden": False}]
           and got[0]["tags"] == ["<i>t</i>", "x", "y"] and got[2]["legend"][0]["hidden"] is True,
           f"synthetic: the legend or tags are {got[0]['legend']} {got[0]['tags']}")
    print(f"synthetic list: the graph function under node gives the table's nodes and edges in {len(states)} states")
    degrees = [{"id": p, "degree": d} for p, d in sorted(GRAPH_ATTRS.items())]
    expect(graph_expected(GRAPH_SYNTHETIC, {})["attrs"] == degrees, "synthetic, defaults: the rules do not give the "
           f"degrees written out: {graph_expected(GRAPH_SYNTHETIC, {})['attrs']}")
    expect(got[0]["attrs"] == degrees,
           f"synthetic, defaults: the graph function gives {got[0]['attrs']}, not the degrees written out")
    print(f"synthetic list: the graph function gives the degree written out for each of the {len(degrees)} nodes in the "
          f"defaults, and the rules' in every state; no node carries a key {' or '.join(GRAPH_GONE_KEYS)}")
    untagged = [dict(c, tags=[]) for c in GRAPH_SYNTHETIC]
    bare = _graph_compare("synthetic, no tag", code, untagged, states, tmp / "graph")
    expect(all(g["tags"] == [] for g in bare), f"synthetic, no tag: the tags are {[g['tags'] for g in bare]}, not []")
    print(f"synthetic list with no tag: the graph function gives tags [] in {len(states)} states")
    for what, old, new in GRAPH_PLANTS:
        expect(code.count(old) == 1, f"the graph function does not hold the text to plant {what} in: {old!r}")
        try:
            _graph_compare("synthetic", code.replace(old, new), GRAPH_SYNTHETIC, states, tmp / "graph")
        except Fail as e:
            print(f"planted {what}: red (…{str(e)[-150:]})")
        else:
            raise Fail(f"the synthetic check passes with {what} planted in the graph function")


def graph_bundle(bundle: Path, concepts: list[dict], tmp: Path) -> None:
    """okfGraphModel under node against the rules on one bundle's concepts.json: defaults, fragments on, its largest
    type hidden, a search text and a tag, each taken from the data, and all of them together."""
    code = GRAPH_MODEL_RE.findall((ROOT / REF / "viewer" / "index.html").read_text(encoding="utf-8"))[0]
    base = graph_expected(concepts, {})
    total = len(base["nodes"])
    biggest = max(base["legend"], key=lambda x: x["count"])["type"]
    segments = sorted({p.split("/")[2] for p in base["nodes"] if p.count("/") >= 3})
    search = next((s.upper() for s in segments if 0 < len(graph_expected(concepts, {"search": s})["nodes"]) < total), None)
    expect(search, f"{bundle}: no directory name filters the graph to fewer concepts")
    tag = base["tags"][0] if base["tags"] else "no-such-tag"
    states = [("defaults", {}), ("fragments on", {"fragments": True}), (f"{biggest} hidden", {"hidden": [biggest]}),
              (f"search {search!r}", {"search": search}), (f"tag {tag!r}", {"tag": tag}),
              ("all together", {"fragments": True, "hidden": [biggest], "search": search, "tag": tag})]
    got = _graph_compare(str(bundle), code, concepts, states, tmp / "graph")
    for (name, _), g in zip(states[2:4] + (states[4:5] if base["tags"] else []), got[2:5]):
        expect(0 < len(g["nodes"]) < total, f"{bundle}, {name}: {len(g['nodes'])} of {total} concepts shown")
    def n(k: int, one: str, many: str) -> str:
        return f"{k} {one if k == 1 else many}"

    counts = [f"{name}: {n(len(g['nodes']), 'concept', 'concepts')} · "
              f"{n(sum(e[2] == 'link' for e in g['edges']), 'link', 'links')} · "
              f"{n(sum(e[2] == 'supersedes' for e in g['edges']), 'supersedes edge', 'supersedes edges')}"
              for (name, _), g in zip(states, got)]
    print(f"{bundle}: the graph function under node matches the rules: " + "; ".join(counts))


GRAPH_RADIUS_RE = re.compile(r"^  const radius = (\(n\) => .*);$", re.M)
GRAPH_RADIUS_DEGREES = 2000
# The radius okf-1lj.19's first round drew: a fragment of degree 2 or more larger than a concept of degree 0
GRAPH_RADIUS_PLANT = "(n) => n.layer === \"fragments\" ? Math.min(11, 3.5 + 1.3 * Math.sqrt(n.degree)) : Math.min(16, 5 + 1.8 * Math.sqrt(n.degree))"


def graph_radius(page: str, tmp: Path) -> tuple[list[float], list[float]]:
    """The Graph view's node radius, the template's radius function run with node on degrees 0 to 2,000 for a fragment
    and for a concept: each grows with degree, within a fixed range, and the largest fragment is smaller than the
    smallest concept, so fragments stay the smaller whatever the degrees. Returns both lists of radii."""
    found = GRAPH_RADIUS_RE.findall(page)
    expect(len(found) == 1, "the template holds no one 'const radius = (n) => …;' line")
    script = tmp / "radius.js"
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text(f"const radius = {found[0]};\nconst ds = [...Array({GRAPH_RADIUS_DEGREES + 1}).keys()];\n"
                      'process.stdout.write(JSON.stringify(["fragments", "base"].map((layer) => '
                      "ds.map((degree) => radius({ layer, degree })))));\n", encoding="utf-8")
    frag, concept = json.loads(run("node", script))
    for name, r in (("fragment", frag), ("concept", concept)):
        expect(all(a <= b for a, b in zip(r, r[1:])) and r[0] < r[-1], f"a {name}'s radius does not grow with degree: {r[:5]}…")
    expect(max(frag) < min(concept), f"a fragment is drawn larger than a concept: fragments reach {max(frag)} px, "
           f"concepts start at {min(concept)} px (fragment of degree {frag.index(max(frag))})")
    return frag, concept


VIEWER_DOCTYPE, VIEWER_CHARSET = "<!DOCTYPE html>", '<meta charset="utf-8">'
VIEWER_VIEWS = ("round", "all", "fragments", "deprecated", "open", "graph")
VIEWER_ID_RE = re.compile(r"""\bid=\\?["'`]([^"'`\\]*)|\.attr\(\s*["'`]id["'`]\s*,\s*["'`]([^"'`]*)|\.id\s*=\s*["'`]([^"'`]*)"""
                          r"""|\bsetAttribute\(\s*["'`]id["'`]\s*,\s*["'`]([^"'`]*)|\bid=(?![\\"'`=])([^\s"'`\\<>=/]+)""")


def viewer_ids(template: Path) -> list[str]:
    """No element of the page has an id equal to a view's hash name, so opening index.html#graph (or any view) is no
    anchor and the page does not scroll by itself; the router still names the six views. Returns the template's ids."""
    page = template.read_text(encoding="utf-8")
    ids = sorted({next(x for x in m if x) for m in VIEWER_ID_RE.findall(page) if any(m)})
    clash = [i for i in ids if i in VIEWER_VIEWS]
    expect(not clash, f"{template}: an element's id equals a view's hash name: {clash}")
    expect("[" + ", ".join(f'"{v}"' for v in VIEWER_VIEWS) + "].includes(h)" in page,
           f"{template}: route() does not name the six views {VIEWER_VIEWS}")
    return ids


VIEWER_LINKS_INPUT = '<label><input type="checkbox" id="g-links" ${S.graph.links ? "checked" : ""}> Show links</label>'
VIEWER_LINKS_STATE = "graph: { links: true, "
VIEWER_FRAGMENTS_INPUT = '<label><input type="checkbox" id="g-frag" ${S.graph.fragments ? "checked" : ""}> Show fragments</label>'
VIEWER_LINKS_AFTER_RE = re.compile(re.escape(VIEWER_FRAGMENTS_INPUT) + r"\s*" + re.escape(VIEWER_LINKS_INPUT))


def viewer_links(template: Path) -> None:
    """The Graph view's controls hold one checkbox with id g-links, labelled 'Show links', checked from the state
    S.graph.links, which the page starts at true: the switch is on by default and on again after a reload. It comes
    right after the 'Show fragments' checkbox, nothing but white space between them."""
    page = template.read_text(encoding="utf-8")
    expect(page.count('id="g-links"') == 1, f"{template}: the page does not hold exactly one element with id g-links")
    expect(VIEWER_LINKS_INPUT in page, f"{template}: g-links is not a checkbox labelled 'Show links', checked from "
           f"S.graph.links: {VIEWER_LINKS_INPUT}")
    expect(VIEWER_LINKS_AFTER_RE.search(page), f"{template}: 'Show links' does not come right after 'Show fragments'")
    expect(page.count(VIEWER_LINKS_STATE) == 1, f"{template}: S.graph does not start with links: true "
           f"({VIEWER_LINKS_STATE!r}), so 'Show links' is not checked by default")


def viewer_head(template: Path) -> None:
    """The template's first line is <!DOCTYPE html> (standards mode) and <meta charset="utf-8"> lies within its first
    1,024 bytes, where a browser looks for the charset, so a page served as a plain file reads as UTF-8."""
    raw = template.read_bytes()
    expect(raw.split(b"\n", 1)[0].rstrip(b"\r") == VIEWER_DOCTYPE.encode(),
           f"{template}: the first line is not {VIEWER_DOCTYPE}")
    expect(VIEWER_CHARSET.encode() in raw[:1024], f"{template}: {VIEWER_CHARSET} is not within the first 1,024 bytes")


def viewer(tmp: Path) -> None:
    """okf_viewer.py builds the page of this repository's knowledge/ and of the example bundle, its template byte for byte,
    one concept per file lint reads, the Conflict Log among them, each bundle named by its project's title, supersedes and superseded_by lists of text
    as the frontmatter holds them, each entry a concept of the bundle, and owner text, a list of text or null; the Claude plugin ships the script and the template, the Microsoft 365 package and the Copilot pack leave both out,
    and the check finds either one planted back (ADR-0042 decision 6); okf-review runs a round with it inside one
    review page item, the one VIEWER_RE both exporters replace, and that item tells the agent to commit and build again
    on (dirty), the check failing on a copy without that sentence; just viewer rewrites dist/viewer/ on a second run;
    each concept carries tags, a list of text; the page's Graph view takes its nodes, edges, legend and tags from one
    function of the template, run with node (the step fails when node is not on PATH) on a synthetic list covering each
    rule, on that list with no tag (its tags []) and on both bundles' concepts.json, against the rules computed here,
    and each of two planted bugs turns it red; each node's degree, computed here by the same rules, equals the
    function's as a whole value in every state, the synthetic list giving the degrees written out, a degree counting one
    end of an edge only turning it red; no node carries a key label or hub, whatever its value, a planted label and a
    planted hub of null each turning it red, and the template holds neither labelOf nor hubs, a copy holding either
    failing the check; neither okf-review's
    SKILL.md nor okf_viewer.py holds '~~'; the template's first line is <!DOCTYPE html> and <meta charset="utf-8"> lies
    within its first 1,024 bytes, a copy without either failing the check; the Graph view's node radius grows with degree
    and every fragment is drawn smaller than every concept, at any degree, a planted radius of up to 11 px failing the
    check; no element's id equals a view's hash name, whether written id="…", id=… unquoted, .attr("id", …), .id = … or
    setAttribute("id", …), a copy with each of id="graph", id=graph and setAttribute("id", "graph") failing the check;
    the Graph view holds one checkbox g-links labelled 'Show links', checked by default, right after 'Show fragments', a
    copy without it, starting unchecked or placed before 'Show fragments' failing the check"""
    import zipfile

    expect(shutil.which("node"), "node is not on PATH: the viewer step runs the Knowledge Viewer's graph function "
           "(okfGraphModel in okf-standard/viewer/index.html) with node; install node and run it again")
    sys.path.insert(0, str(ROOT / S))
    from okf_common import scan_bundle

    graph_check(tmp)

    head = run("git", "rev-parse", "HEAD").strip()
    template = ROOT / REF / "viewer" / "index.html"
    viewer_head(template)
    page = template.read_text(encoding="utf-8")
    for name, line in (("doctype", VIEWER_DOCTYPE), ("charset", VIEWER_CHARSET)):
        expect(page.count(line + "\n") == 1, f"the template does not hold {line!r} once")
        planted_head = tmp / "viewer-head" / f"without-{name}.html"
        planted_head.parent.mkdir(parents=True, exist_ok=True)
        planted_head.write_text(page.replace(line + "\n", "", 1), encoding="utf-8")
        try:
            viewer_head(planted_head)
        except Fail:
            pass
        else:
            raise Fail(f"viewer_head passes on a copy of the template without {line}")
    print(f"the template opens with {VIEWER_DOCTYPE} and {VIEWER_CHARSET}; the check fails on a copy without either")
    frag, concept = graph_radius(page, tmp / "viewer-radius")
    expect(GRAPH_RADIUS_RE.findall(page)[0] != GRAPH_RADIUS_PLANT, "the template still draws the planted radius")
    try:
        graph_radius(GRAPH_RADIUS_RE.sub(lambda m: "  const radius = " + GRAPH_RADIUS_PLANT + ";", page), tmp / "viewer-radius")
    except Fail as e:
        print(f"planted a fragment radius up to 11 px: red (…{str(e)[-110:]})")
    else:
        raise Fail("graph_radius passes with a fragment radius up to 11 px planted")
    print(f"node radius under node, degrees 0 to {GRAPH_RADIUS_DEGREES}: fragments {min(frag)}–{max(frag)} px, concepts "
          f"{min(concept)}–{max(concept)} px, each growing with degree, every fragment smaller than every concept")
    ids = viewer_ids(template)
    expect('id="g-pane"' in page, 'the template does not hold id="g-pane", the Graph view\'s pane')
    for name, written, planted_text in (
            ("id-graph", 'id="graph"', page.replace('id="g-pane"', 'id="graph"', 1)),
            ("id-graph-unquoted", "id=graph", page.replace('id="g-pane"', "id=graph", 1)),
            ("set-attribute-graph", 'setAttribute("id", "graph")',
             page.replace("  const $ = (id) =>", '  document.body.setAttribute("id", "graph");\n  const $ = (id) =>', 1))):
        expect(planted_text != page, f"the template holds no text to plant {written} in")
        planted_id = tmp / "viewer-head" / f"{name}.html"
        planted_id.write_text(planted_text, encoding="utf-8")
        try:
            viewer_ids(planted_id)
        except Fail as e:
            print(f"planted {written}: red (…{str(e)[-60:]})")
        else:
            raise Fail(f"viewer_ids passes on a copy of the template holding {written}")
    print(f"no id of the template's {len(ids)} equals a view's hash name; the check fails on a copy with each of "
          "id=\"graph\", id=graph and setAttribute(\"id\", \"graph\")")
    viewer_links(template)
    misplaced = page.replace("\n        " + VIEWER_LINKS_INPUT, "", 1).replace(
        "\n        " + VIEWER_FRAGMENTS_INPUT, "\n        " + VIEWER_LINKS_INPUT + "\n        " + VIEWER_FRAGMENTS_INPUT, 1)
    for name, planted_text in (("without-g-links", page.replace(VIEWER_LINKS_INPUT, "", 1)),
                               ("g-links-off", page.replace(VIEWER_LINKS_STATE, "graph: { links: false, ", 1)),
                               ("g-links-before-fragments", misplaced)):
        expect(planted_text != page, f"the template holds no text to plant {name} in")
        planted_links = tmp / "viewer-head" / f"{name}.html"
        planted_links.write_text(planted_text, encoding="utf-8")
        try:
            viewer_links(planted_links)
        except Fail as e:
            print(f"planted {name}: red (…{str(e)[-90:]})")
        else:
            raise Fail(f"viewer_links passes on a copy of the template {name.replace('-', ' ')}")
    print("the Graph view holds one checkbox g-links, labelled 'Show links', checked by default and right after 'Show "
          "fragments'; the check fails on a copy without it, on a copy where it starts unchecked and on a copy where it "
          "comes before 'Show fragments'")
    for bundle, name, conflict_logs in ((Path("knowledge"), "OKF Builder", ["/conflict-log.md"]),
                                        (EX, "Demo Payments", [])):
        out = tmp / "viewer" / bundle.as_posix().replace("/", "-")
        uv(S / "okf_viewer.py", bundle, "--out", out)
        expect((out / "index.html").read_bytes() == template.read_bytes(), "the built index.html differs from the template")
        data = json.loads((out / "concepts.json").read_text(encoding="utf-8"))
        built = [c["path"] for c in data["concepts"]]
        sc = scan_bundle(ROOT / bundle)
        docs = sorted("/" + d.rel for d in sc.docs
                      if d.path.name not in ("index.md", "log.md") and isinstance(d.frontmatter, dict) and d.has_fm_block)
        expect(built == docs, f"{bundle}: concepts.json lists {len(built)} concepts, lint reads {len(docs)}")
        logs = [c["path"] for c in data["concepts"] if c["type"] == "Conflict Log"]
        expect(logs == conflict_logs, f"{bundle}: concepts.json holds the Conflict Logs {logs}, not {conflict_logs}")
        expect(data["bundle"] == name, f"{bundle}: concepts.json names the bundle {data['bundle']!r}, not {name!r}")
        fms = {"/" + d.rel: d.frontmatter for d in sc.docs if "/" + d.rel in docs}
        for key in ("supersedes", "superseded_by"):
            bad = [c["path"] for c in data["concepts"]
                   if not isinstance(c[key], list) or not all(isinstance(x, str) for x in c[key])]
            expect(not bad, f"{bundle}: concepts.json holds a {key} that is not a list of text: {bad}")
            written = {p: [x for x in (v if isinstance(v, list) else [v]) if x is not None and str(x).strip()]
                       for p, fm in fms.items() for v in [fm.get(key)]}
            built_key = {c["path"]: c[key] for c in data["concepts"]}
            expect(built_key == written, f"{bundle}: concepts.json's {key} differs from the frontmatter")
            dead = sorted({x for v in built_key.values() for x in v} - set(built))
            expect(not dead, f"{bundle}: {key} names no concept of the bundle: {dead}")
            print(f"{bundle}: {key} {sum(map(len, built_key.values()))} entries, each a concept of the bundle")
        bad_tags = [c["path"] for c in data["concepts"]
                    if not isinstance(c.get("tags"), list) or not all(isinstance(x, str) for x in c["tags"])]
        expect(not bad_tags, f"{bundle}: concepts.json holds tags that are not a list of text: {bad_tags}")
        graph_bundle(bundle, data["concepts"], tmp)
        owners = [c["owner"] for c in data["concepts"]]
        expect(all(o is None or isinstance(o, str) or (isinstance(o, list) and all(isinstance(x, str) for x in o))
                   for o in owners), f"{bundle}: concepts.json holds an owner that is neither text nor a list of text")
        dirty = bool(run("git", "status", "--porcelain", "--", bundle).strip())
        expect((data["commit"], data["dirty"]) == (head, dirty),
               f"{bundle}: concepts.json names {data['commit']} dirty {data['dirty']}, git {head} dirty {dirty}")
        print(f"{bundle}: {data['bundle']}, {len(built)} concepts, Conflict Logs {logs}, commit {head[:7]}"
              f"{' (dirty)' if dirty else ''}")

    run("just", "plugin")
    with zipfile.ZipFile(ROOT / "okf-builder.plugin") as zf:
        names = set(zf.namelist())
    for want in ("skills/okf-standard/scripts/okf_viewer.py", "skills/okf-standard/viewer/index.html"):
        expect(want in names, f"okf-builder.plugin does not hold {want}")
    run("python3", "build/export_m365.py")
    run("python3", "build/export_copilot.py", "--zip")
    for pkg in (ROOT / "dist" / "m365", ROOT / "dist" / "copilot", ROOT / "dist" / "okf-copilot-pack.zip"):
        if pkg.is_file():
            with zipfile.ZipFile(pkg) as zf:
                leaks = [n for n in zf.namelist() if _viewer_file(n)]
        else:
            leaks = viewer_files(pkg)
        expect(not leaks, f"the Knowledge Viewer reaches {pkg.relative_to(ROOT)}: {leaks}")
    planted = tmp / "planted"
    shutil.copytree(ROOT / "dist" / "copilot", planted)
    (planted / ".github" / "skills" / "okf-standard" / "viewer").mkdir()
    (planted / ".github" / "skills" / "okf-standard" / "viewer" / "index.html").write_text("x", encoding="utf-8")
    (planted / "okf_viewer.py").write_text("x", encoding="utf-8")
    expect(viewer_files(planted) == [".github/skills/okf-standard/viewer/index.html", "okf_viewer.py"],
           f"the packaging check misses a planted viewer file: {viewer_files(planted)}")
    print("okf-builder.plugin ships okf_viewer.py and viewer/index.html; dist/m365 and the Copilot pack hold neither")

    sys.path.insert(0, str(ROOT / "build"))
    import export_copilot
    import export_m365

    defined = [f for f in ("export_m365.py", "export_copilot.py") if "\nVIEWER_RE = " in text(Path("build") / f)]
    expect(defined == ["export_m365.py"] and export_copilot.VIEWER_RE is export_m365.VIEWER_RE,
           f"VIEWER_RE is defined in {defined}, not once in export_m365.py and imported by export_copilot.py")
    review = text(PLUGIN / "skills" / "okf-review" / "SKILL.md")
    items = export_m365.VIEWER_RE.findall(review)
    expect(len(items) == 1, f"okf-review holds {len(items)} review page items, not one")
    for cmd in ('okf_viewer.py" <bundle> --out ', 'okf_viewer.py" <bundle> --answers '):
        expect(cmd in items[0], f"okf-review's review page item does not run {cmd!r}")
    expect("okf_viewer" not in export_m365.VIEWER_RE.sub("", review), "okf-review names okf_viewer outside its item")
    print("okf-review step 11 builds and checks the page with okf_viewer.py, inside its one review page item, "
          "the one VIEWER_RE both exporters replace")
    review_dirty(PLUGIN / "skills" / "okf-review" / "SKILL.md")
    planted_review = tmp / "okf-review-no-dirty" / "SKILL.md"
    planted_review.parent.mkdir(parents=True)
    expect(REVIEW_DIRTY in review, f"okf-review does not hold {REVIEW_DIRTY!r}")
    planted_review.write_text(review.replace(" " + REVIEW_DIRTY, ""), encoding="utf-8")
    try:
        review_dirty(planted_review)
    except Fail:
        pass
    else:
        raise Fail("review_dirty passes on a copy of okf-review without the (dirty) sentence")
    print("okf-review's review page item says to commit and build again on (dirty); the check fails on a copy without it")
    for f in (PLUGIN / "skills" / "okf-review" / "SKILL.md", S / "okf_viewer.py"):
        expect("~~" not in text(f), f"{f} holds '~~'")
    print("okf-review's SKILL.md and okf_viewer.py hold no '~~'")

    concepts = ROOT / "dist" / "viewer" / "concepts.json"
    run("just", "viewer")
    second = run("just", "viewer")
    expect(f"rewritten {concepts}" in second.splitlines(), f"a second just viewer did not rewrite {concepts}:\n{second}")
    print("just viewer run twice rewrites dist/viewer/concepts.json the second time")


def dogfood(tmp: Path) -> None:
    """dogfood state of examples/knowledge: only its 3 known warnings; every fragment is a Knowledge Fragment
    with a distillation_status, aliases resolved; the mapped question Runbook.owner has exactly one gap; its two
    projections, lag-alert-summary and onboarding-brief, give their three PROJ_REF_DRAFT warnings whole and nothing
    else, exit 0 and 1 with --strict; req-0001's handoff has no findings, and its ref into the domain bundle warns
    PROJ_DRIFT once ADR-0001 is edited on a copy; its two Request instances, req-0001 open and req-0002 closed,
    with the traces of the closing in the parent; the audit finds nothing, and an edit planted after closed_at is
    its one EDITED_AFTER_CLOSE; req-0002 reopened on a copy and closed again by okf_close.py gives the example
    byte for byte; okf-review names EDITED_AFTER_CLOSE"""
    report = json.loads(uv(S / "okf_lint.py", EX, "--json"))
    codes = sorted(f["code"] for f in report["findings"])
    expect(codes == ["BROKEN_LINK", "STALE", "VERIFIED_STALE"], codes)
    print("lint codes", codes)
    instances = [{"path": "requests/req-0001/", "kind": "Request", "state": "open", "concepts": 1, "errors": 0,
                  "warnings": 0},
                 {"path": "requests/req-0002/", "kind": "Request", "state": "closed", "concepts": 5, "errors": 0,
                  "warnings": 0}]
    expect(report["instances"] == instances, report["instances"])
    print("instances", [(i["path"], i["state"]) for i in report["instances"]])

    sys.path.insert(0, str(ROOT / S))
    import okf_common as c
    import okf_profile as p

    questions = [x for x in json.loads(uv(S / "okf_lint.py", EX, "--profiles", "--json"))["questions"]
                 if x.get("field") == "Runbook.owner"]
    expect(len(questions) == 1, "no question mapped to Runbook.owner in --profiles")
    bundle = ROOT / EX
    profile = p.load_profile(bundle)
    docs = [(d.rel, p.resolve_aliases(profile, d.frontmatter))
            for d in (c.load_doc(bundle, f) for f in sorted(bundle.glob("[bf]*/**/*.md"))) if d.frontmatter]
    fragments = [(rel, fm) for rel, fm in docs
                 if rel.startswith("fragments/") and not rel.endswith(("index.md", "log.md"))]
    bad = [rel for rel, fm in fragments
           if not p.is_a(profile, str(fm.get("type")), "Knowledge Fragment") or "distillation_status" not in fm]
    expect(not bad, "not read as a Knowledge Fragment with a distillation_status: " + ", ".join(bad))
    expect(_EX_CLOSING in [rel for rel, _ in fragments], f"{_EX_CLOSING} not read as a fragment")
    runbooks = [(rel, fm) for rel, fm in docs if p.is_a(profile, str(fm.get("type")), "Runbook")]
    gap = [rel for rel, fm in runbooks if fm.get("owner") in (None, "", [], {})]
    expect(gap == ["base/runbooks/consumer-lag-alert.md"], gap)
    print(len(fragments), "fragments read as Knowledge Fragments;", questions[0]["question"], "->",
          len(runbooks), "runbooks, gap", gap)

    report = json.loads(uv(S / "okf_projection.py", EX, "--json"))
    slugs = [x["slug"] for x in report["projections"]]
    expect(slugs == EX_PROJECTIONS, slugs)
    expect(report["findings"] == EX_DRAFT_REFS, report["findings"])
    left = {k: report[k] for k in ("not_checked", "to_recompute", "frozen") if report[k]}
    expect(not left, left)
    uv(S / "okf_projection.py", EX, "--strict", ok=(1,))
    print("projections", slugs, f"with their {len(EX_DRAFT_REFS)} PROJ_REF_DRAFT warnings and nothing else, exit 0 "
          "and 1 with --strict")
    _parent_ref_drift(tmp)

    _closing_traces(bundle)
    _closed_edits(tmp)
    _close_round_trip(tmp)
    expect("EDITED_AFTER_CLOSE" in text(PLUGIN / "skills" / "okf-review" / "SKILL.md"),
           "okf-review does not name EDITED_AFTER_CLOSE")
    print("okf-review names EDITED_AFTER_CLOSE")


_EX_OPEN = "requests/req-0001"
# The example bundle's projections and their findings, whole (SDR-0032 decision 9)
EX_PROJECTIONS = ["lag-alert-summary", "onboarding-brief"]
EX_DRAFT_REFS = [{"code": "PROJ_REF_DRAFT", "level": "WARN", "slug": slug, "message": f"refs[{i}] {ref} has status: draft"}
                 for slug, i, ref in (("lag-alert-summary", 1, "/base/runbooks/consumer-lag-alert.md"),
                                      ("onboarding-brief", 1, "/base/runbooks/consumer-lag-alert.md"),
                                      ("onboarding-brief", 2, "/base/runbooks/payments-dead-letter-replay.md"))]
_EX_ADR = "base/decisions/architecture/ADR-0001-adopt-kafka.md"


def _parent_ref_drift(tmp: Path) -> None:
    """req-0001's handoff cites ADR-0001 of the domain bundle with bundle: ../.. (SDR-0031): no finding on the
    example, and PROJ_DRIFT naming the ref on a copy whose ADR-0001 gained a byte."""
    out = uv(S / "okf_projection.py", EX / _EX_OPEN)
    expect(out.splitlines() == ["1 projections · 0 errors · 0 warnings"], out)
    copy = tmp / "parent-ref-drift" / "knowledge"
    shutil.copytree(ROOT / EX, copy)
    with (copy / _EX_ADR).open("ab") as f:
        f.write(b"\n")
    out = uv(S / "okf_projection.py", copy / _EX_OPEN)
    lines = out.splitlines()
    expect(len(lines) == 2 and lines[0].startswith(f"WARN PROJ_DRIFT handoff: refs[0] ../..:/{_EX_ADR} changed since its "
                                                   "hash was recorded")
           and lines[1] == "1 projections · 0 errors · 1 warnings", out)
    print(f"{_EX_OPEN}'s handoff: no finding; ADR-0001 edited on a copy:", lines[0].split(" (")[0])


_EX_REQ = "requests/req-0002"
_EX_CLOSING = "fragments/2026-11-10-closing-req-0002.md"
_EX_QUESTION = f"{_EX_REQ}/base/questions/export-cadence.md"
_EX_CLOSE = ("--apply", "--fragment", "/" + _EX_CLOSING, "--by", "human:ana", "--actor", "okf-builder/example",
             "--carry", "base/questions/export-cadence.md=base/questions/dispute-export-cadence.md",
             "--at", "2026-11-10T10:05:00+00:00")
# the instance question's generated before okf_close.py carried it, which the round trip restores
_EX_QUESTION_GENERATED = "generated: { by: okf-builder/example, at: 2026-11-09T11:00:00Z }"


def _ledger(path: Path) -> list[tuple[str, list[str]]]:
    """The (Kind, Concept links) of each row of a fragment's # Distillation ledger."""
    body = path.read_text(encoding="utf-8").split("# Distillation", 1)[1]
    rows = [[c.strip() for c in line.strip().strip("|").split("|")] for line in body.splitlines()
            if line.startswith("|")][2:]
    return [(r[1], re.findall(r"\]\((/[^)\s]+)\)", r[3])) for r in rows]


def _closing_traces(bundle: Path) -> None:
    """SDR-0024's traces of req-0002's closing, which lint cannot see: the ledger links each instance concept, each
    promoted parent concept cites its instance concept, and each carried question lands on an open parent question
    asked in it."""
    inst = bundle / _EX_REQ
    ledger = _ledger(bundle / _EX_CLOSING)
    linked = {link for _, links in ledger for link in links if link.startswith(f"/{_EX_REQ}/")}
    concepts = {"/" + p.relative_to(bundle).as_posix() for p in (inst / "base").rglob("*.md") if p.name != "index.md"}
    expect(linked == concepts, f"the closing ledger links {sorted(linked)}, the instance holds {sorted(concepts)}")
    for kind, links in ledger:
        if kind != "promote":
            continue
        mine = [x for x in links if x.startswith(f"/{_EX_REQ}/")]
        parents = [x for x in links if not x.startswith(f"/{_EX_REQ}/")]
        expect(len(mine) == 1 and len(parents) == 1, f"promote row links {links}")
        target = bundle / parents[0].lstrip("/")
        expect(target.is_file(), f"promote row's parent concept {parents[0]} does not exist")
        cites = [s.get("resource") for s in _frontmatter(target).get("sources") or [] if isinstance(s, dict)]
        expect(mine[0] in cites, f"{parents[0]} does not cite {mine[0]} in its sources: {cites}")
    carried = [p for p in sorted((inst / "base").rglob("*.md"))
               if p.name != "index.md" and _frontmatter(p).get("question_status") == "carried"]
    expect(carried, "no carried question in the instance")
    for q in carried:
        to = _frontmatter(q).get("carried_to")
        target = (inst / str(to)).resolve() if to else None
        expect(target is not None and target.is_file(), f"{q.relative_to(bundle)}: carried_to {to} does not resolve")
        tfm = _frontmatter(target)
        from_parent = "/" + q.relative_to(bundle).as_posix()
        expect(tfm.get("type") == "Open Question" and tfm.get("question_status") == "open"
               and tfm.get("asked_in") == from_parent,
               f"{to}: not an open Open Question asked in {from_parent}: {tfm.get('question_status')}, "
               f"{tfm.get('asked_in')}")
    print("closing traces:", len(ledger), "ledger rows link the instance's", len(concepts), "concepts;",
          len(carried), "carried question lands on an open parent question")


def _closed_edits(tmp: Path) -> None:
    """The audit finds nothing on the example; an edit after closed_at, planted on a copy, is its one finding."""
    findings = json.loads(uv(S / "okf_audit.py", EX, "--json"))["findings"]
    expect(findings == [], findings)
    copy = tmp / "dogfood-edited" / "knowledge"
    shutil.copytree(ROOT / EX, copy)
    term = copy / _EX_REQ / "base" / "domain" / "req-0002-export-columns.md"
    old = term.read_text(encoding="utf-8")
    new = old.replace("at: 2026-11-09T11:00:00Z }", "at: 2026-11-10T16:00:00Z }")
    expect(new != old, f"{term.name}: generated.at not found")
    term.write_text(new, encoding="utf-8")
    findings = json.loads(uv(S / "okf_audit.py", copy, "--json"))["findings"]
    expected = [{"code": "EDITED_AFTER_CLOSE", "level": "WARN",
                 "path": "requests/req-0002/base/domain/req-0002-export-columns.md", "instance": "requests/req-0002/",
                 "message": "edited after its instance closed: generated.at 2026-11-10T16:00:00+00:00 is later than "
                            "closed_at 2026-11-10T10:05:00+00:00; a closed instance is frozen: restore the concept as "
                            "it was when it closed, or carry the change into the parent"}]
    expect(findings == expected, json.dumps(findings, indent=2))
    print("audit: no finding on the example; the planted edit after closed_at is its one EDITED_AFTER_CLOSE")


def _close_round_trip(tmp: Path) -> None:
    """req-0002 reopened on a copy and closed again with okf_close.py gives the committed example byte for byte; the
    committed instance is ALREADY_CLOSED."""
    for inst in ("requests/req-0001", _EX_REQ):
        summary = last_line(uv(S / "okf_index.py", EX / inst, "--check", ok=(0, 1)))
        expect(summary == "0 index.md out of date", f"{inst}: {summary}")
    copy = tmp / "dogfood-reopened" / "knowledge"
    shutil.copytree(ROOT / EX, copy)
    reopen = {f"{_EX_REQ}/index.md": [(r"^state: closed\n(closed_at: .*\n)?", "state: open\n")],
              _EX_QUESTION: [(r"^question_status: carried\n(carried_to: .*\n)?", "question_status: open\n"),
                             (r"^generated: .*$", _EX_QUESTION_GENERATED)],
              "requests/index.md": [(r"_\(state: closed\)_$", "_(state: open)_")]}
    for rel, subs in reopen.items():
        path = copy / rel
        new = path.read_text(encoding="utf-8")
        for pattern, repl in subs:
            new, n = re.subn(pattern, repl, new, count=1, flags=re.M)
            expect(n == 1, f"{rel}: {pattern} not found")
        path.write_text(new, encoding="utf-8")
    out = uv(S / "okf_close.py", copy / _EX_REQ, *_EX_CLOSE)
    expect(out.rstrip().endswith("then run okf_lint.py on the parent"), f"okf_close.py --apply failed:\n{out}")
    run("diff", "-r", copy, ROOT / EX)
    report = json.loads(uv(S / "okf_close.py", EX / _EX_REQ, "--json", ok=(1,)))
    blockers = [{"code": "ALREADY_CLOSED", "path": "index.md",
                 "message": "it is already closed (closed_at 2026-11-10 10:05:00+00:00)"}]
    expect(report["blockers"] == blockers, report["blockers"])
    print("req-0002 reopened and closed again by okf_close.py is the example byte for byte; it is ALREADY_CLOSED")


_CLOSE_APPLY = ("--apply", "--fragment", "/fragments/2026-11-09-closing-req-0042.md",
                "--carry", "base/questions/who-approves-partial-refunds.md=/base/questions/who-approves-partial-refunds.md",
                "--carry", "C-001=C-002", "--by", "human:test", "--actor", "okf-builder/test", "--at", "2026-11-09T17:00:00Z")
_CLOSE_PLANTS = {  # defect: (file of the copy, old text, new text, failures as (check, subject))
    "a: stays row deleted": ("fragments/2026-11-09-closing-req-0042.md",
                             "| Refund retry | stays | applied | [req-0042: Refund retry]"
                             "(/requests/req-0042/base/runbooks/refund-retry.md) |\n", "",
                             [(2, "/fragments/2026-11-09-closing-req-0042.md")]),
    "b: promoted source removed": ("base/domain/refund-window.md",
                                   "  - { id: req-0042, resource: /requests/req-0042/base/domain/refund-window.md, "
                                   'title: "req-0042: Refund window" }\n', "",
                                   [(3, "/fragments/2026-11-09-closing-req-0042.md")]),
    "c: asked_in changed": ("base/questions/who-approves-partial-refunds.md", "asked_in: /requests/req-0042/",
                            "asked_in: /requests/req-0041/", [(4, "/base/questions/who-approves-partial-refunds.md")]),
    "d: question carry omitted": (None, None, None, [(4, "/base/questions/who-approves-partial-refunds.md")]),
    "e: C-002 not linking the instance": ("conflict-log.md",
                                          "[req-0042's conflict log](/requests/req-0042/conflict-log.md)",
                                          "req-0042's conflict log", [(4, "C-001")]),
    "f: closing fragment in conflict": ("fragments/2026-11-09-closing-req-0042.md", "distillation_status: distilled",
                                        "distillation_status: conflict",
                                        [(2, "/fragments/2026-11-09-closing-req-0042.md")]),
    "pending fragment in the instance": ("requests/req-0042/fragments/2026-11-05-scoping-call.md",
                                         "distillation_status: conflict", "distillation_status: pending",
                                         [(1, "fragments/2026-11-05-scoping-call.md")]),
}


def _tree_hash(root: Path) -> dict:
    import hashlib

    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def _frontmatter(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8").split("---\n")[1])


def closing(tmp: Path) -> None:
    """closing of the fixture's open Request with okf_close.py: its report exact; each planted defect or a pending
    fragment fails --apply with its failures and no file changed; --apply then closes it, lint --strict finding
    nothing, the question and the conflict row carried; every concept a promote row links in the parent is a draft
    with no verified; the fixture's index.md files are what okf_index.py would write"""
    for bundle in (CLOSING, CLOSING / "requests" / "req-0042"):
        summary = last_line(uv(S / "okf_index.py", bundle, "--check", ok=(0, 1)))
        expect(summary == "0 index.md out of date", f"{bundle}: {summary}")
        print(bundle, summary)
    close = S / "okf_close.py"
    k = tmp / "closing" / "knowledge"
    shutil.copytree(ROOT / CLOSING, k)
    inst = k / "requests" / "req-0042"
    q = "base/questions/who-approves-partial-refunds.md"
    report = json.loads(uv(close, inst, "--json"))
    expected = {"instance": str(inst), "parent": "../..", "kind": "Request", "state": "open", "blockers": [],
                "concepts": [
                    {"path": "/base/domain/dual-approval.md", "type": "Term", "title": "Dual approval",
                     "from_parent": "/requests/req-0042/base/domain/dual-approval.md", "parent_same_path": None},
                    {"path": "/base/domain/refund-window.md", "type": "Term", "title": "Refund window",
                     "from_parent": "/requests/req-0042/base/domain/refund-window.md",
                     "parent_same_path": "/base/domain/refund-window.md"},
                    {"path": "/" + q, "type": "Open Question", "title": "Who approves partial refunds?",
                     "from_parent": "/requests/req-0042/" + q, "parent_same_path": "/" + q},
                    {"path": "/base/runbooks/refund-retry.md", "type": "Runbook", "title": "Refund retry",
                     "from_parent": "/requests/req-0042/base/runbooks/refund-retry.md", "parent_same_path": None}],
                "questions": [{"path": "/" + q, "owner": "human:maria"}],
                "conflicts": [{"id": "C-001", "state": "open",
                               "description": "Ana says the refund API returns 200 for a refund still pending; Maria "
                                              "says finance reads every 200 as paid"}]}
    expect(report == expected, json.dumps(report, indent=2))
    print("report:", len(report["concepts"]), "concepts, 1 question, 1 conflict, no blocker")

    for name, (rel, old, new, failures) in _CLOSE_PLANTS.items():
        copy = tmp / "closing-planted" / name.split(":")[0].replace(" ", "-") / "knowledge"
        shutil.copytree(ROOT / CLOSING, copy)
        args = list(_CLOSE_APPLY)
        if rel is None:
            del args[3:5]
        else:
            body = (copy / rel).read_text(encoding="utf-8")
            expect(old in body, f"{name}: {old!r} not in {rel}")
            (copy / rel).write_text(body.replace(old, new), encoding="utf-8")
        before = _tree_hash(copy)
        out = uv(close, copy / "requests" / "req-0042", *args, ok=(1,))
        got = [(int(m.group(1)), m.group(2)) for m in re.finditer(r"^FAIL check (\d+): (\S+):", out, re.M)]
        expect(got == failures, f"{name}: failures {got}, expected {failures}\n{out}")
        expect(_tree_hash(copy) == before, f"{name}: --apply changed files after a failed check")
        print(f"planted {name}: exit 1, {got}, no file changed")

    uv(close, inst, *_CLOSE_APPLY)
    found = json.loads(uv(S / "okf_lint.py", k, "--strict", "--json"))
    expect(found["findings"] == [], found["findings"])
    instances = [(i["path"], i["kind"], i["state"]) for i in found["instances"]]
    expect(instances == [("requests/req-0042/", "Request", "closed")], instances)
    fm = _frontmatter(inst / "index.md")
    closed_at = fm.get("closed_at")
    fm["closed_at"] = closed_at.isoformat().replace("+00:00", "Z") if hasattr(closed_at, "isoformat") else closed_at
    want = {"okf_version": "0.2", "okf_profile": "knowledge/3.0", "kind": "Request", "state": "closed",
            "closed_at": "2026-11-09T17:00:00Z", "parent": "../.."}
    expect(fm == want, fm)
    qfm = _frontmatter(inst / q)
    expect(qfm["question_status"] == "carried" and qfm["carried_to"] == "../../" + q, qfm)
    row = next(line for line in (inst / "conflict-log.md").read_text(encoding="utf-8").splitlines()
               if line.startswith("| C-001 "))
    expect([c.strip() for c in row.strip("|").split("|")][4:] == ["carried up to C-002 (`../../conflict-log.md`)",
                                                                 "carried", "human:test"], row)
    print("applied: lint --strict finds nothing;", instances, "; question and C-001 carried")

    ledger = (k / "fragments" / "2026-11-09-closing-req-0042.md").read_text(encoding="utf-8")
    promoted = sorted({m.group(1) for line in ledger.splitlines() if re.match(r"^\|[^|]*\|\s*promote\s*\|", line)
                       for m in re.finditer(r"\]\((/[^)\s]+)\)", line) if not m.group(1).startswith("/requests/")})
    expect(promoted, "no promote row links a parent concept")
    bad = [p for p in promoted if _frontmatter(k / p.lstrip("/")).get("status") != "draft"
           or "verified" in _frontmatter(k / p.lstrip("/"))]
    expect(not bad, f"promoted concepts not a draft without verified: {bad}")
    print("promoted concepts are drafts with no verified:", ", ".join(promoted))


HARNESS_PIN = "skillevaluator==1.0.1"


def _harness_report(plugin: Path, status: dict[tuple[str, str], str] | None = None, leave_out: str = "") -> dict:
    """A harness-check JSON in skillevaluator 1.0.1's shape: keys are absolute paths, the plugin's with ' (plugin)'."""
    harnesses = ("claude-code", "codex", "copilot-cli", "hermes", "openclaw", "opencode")
    keys = {f"{plugin.name} (plugin)": f"{plugin} (plugin)"}
    keys.update({p.parent.name: str(p.parent) for p in sorted(plugin.glob("skills/*/SKILL.md"))})
    status = status or {}
    return {"harness_compatibility": {
        key: [{"harness": h, "status": status.get((name, h), "loads"),
               "findings": [{"id": "CC-PLANTED", "effect": "not_loaded", "message": "Planted by the test."}]
               if status.get((name, h), "loads") != "loads" else []}
              for h in harnesses]
        for name, key in keys.items() if name != leave_out}}


def harness(tmp: Path) -> None:
    """just harness runs build/check_harness.py, and its reader of skillevaluator's JSON, offline on JSON written here
    (the real uvx is never called): every target loads in claude-code and copilot-cli passes, with the count of the
    plugin and the skills on disk and one line per target not loading in another harness; okf-ask not_loaded in
    claude-code fails naming both and the finding; degraded fails as not_loaded does, in copilot-cli as in
    claude-code, each failure the whole line expected; a JSON without okf-review, or without a copilot-cli entry for
    one target, fails naming what is missing; the script is run against a stub uvx, which must be the uvx on the
    run's PATH, for the pin (skillevaluator==1.0.1, exactly) and for a uvx that fails: exit 0 with a JSON where all
    load passes, exit 3 with the same JSON or exit 0 with no JSON fails with the command and its output; the recipe
    passes each argument whole, run against a stub uvx that must be the uvx on the run's PATH: a path with a space or a
    double quote stays one argument, two arguments stay two, and no argument checks plugin/okf-builder"""
    dry = subprocess.run(["just", "--dry-run", "harness"], cwd=ROOT, capture_output=True, text=True)
    expect(dry.returncode == 0, f"just --dry-run harness exited {dry.returncode}\n{dry.stderr.strip()}")
    expect("build/check_harness.py" in dry.stderr, f"just harness does not run build/check_harness.py: {dry.stderr.strip()}")
    sys.path.insert(0, str(ROOT / "build"))
    import check_harness

    plugin = ROOT / PLUGIN
    n = 1 + len(list(plugin.glob("skills/*/SKILL.md")))
    passed = f"harness: {n} targets load in claude-code and copilot-cli"
    def written(report: dict, name: str) -> dict:
        path = tmp / f"harness-{name}.json"
        path.write_text(json.dumps(report), encoding="utf-8")
        return json.loads(path.read_text(encoding="utf-8"))

    lines, code = check_harness.verdict(written(_harness_report(plugin, {("okf-builder (plugin)", "hermes"): "not_loaded"}),
                                                "pass"), plugin)
    expect((lines, code) == (["harness: okf-builder (plugin) is not_loaded in hermes", passed], 0),
           f"a report where every target loads in claude-code and copilot-cli gives {code}: {lines}")
    print(passed)
    cases = {"okf-ask not_loaded in claude-code": (_harness_report(plugin, {("okf-ask", "claude-code"): "not_loaded"}),
                                                   ["okf-ask", "not_loaded in claude-code", "CC-PLANTED: Planted by the test."]),
             "okf-review left out": (_harness_report(plugin, leave_out="okf-review"), ["okf-review is missing"])}
    no_copilot = _harness_report(plugin)
    key = str(plugin / "skills" / "okf-index")
    no_copilot["harness_compatibility"][key] = [e for e in no_copilot["harness_compatibility"][key]
                                                if e["harness"] != "copilot-cli"]
    cases["okf-index without copilot-cli"] = (no_copilot, ["okf-index has no copilot-cli entry"])
    for i, (label, (report, words)) in enumerate(cases.items()):
        lines, code = check_harness.verdict(written(report, str(i)), plugin)
        expect(code == 1 and len(lines) == 1 and all(w in lines[0] for w in words),
               f"{label}: exit {code}, {lines}, not one line naming {words}")
        print(f"{label}: {lines[0]}")
    bad = []
    for target, h, status in (("okf-ask", "claude-code", "degraded"), ("okf-lint", "copilot-cli", "degraded"),
                              ("okf-builder (plugin)", "copilot-cli", "not_loaded")):
        label = f"{target} {status} in {h}"
        got = check_harness.verdict(written(_harness_report(plugin, {(target, h): status}), label), plugin)
        want = ([f"harness: {target} is {status} in {h} (CC-PLANTED: Planted by the test.)"], 1)
        if got != want:
            bad.append(f"{label}: gives {got!r}, not {want!r}")
        else:
            print(f"{label}: {got[0][0]}")
    bad += _harness_runs(tmp, plugin, passed)
    bad += _recipe_runs(tmp)
    expect(not bad, "\n".join(bad))


def _arg_stub(path: Path, bash: str, body: str) -> None:
    """A bash script that records each argument it receives on a line of its own in calls.<name> beside it, using
    only bash's builtins, so that an argument holding a space stays one argument"""
    calls = path.parent / f"calls.{path.name}"
    path.write_text(f"#!{bash}\nprintf '%s\\n' \"$@\" >> {shlex.quote(str(calls))}\n{body}", encoding="utf-8")
    path.chmod(0o755)


HARNESS_RUNS = {"uvx exits 0 with a JSON where all load": (True, 0), "uvx exits 3 with the same JSON": (True, 3),
                "uvx exits 0 and writes no JSON": (False, 0)}


def _harness_runs(tmp: Path, plugin: Path, passed: str) -> list[str]:
    """Runs build/check_harness.py once per row of HARNESS_RUNS against a stub uvx under tmp, with PATH and TMPDIR
    only, both the stub's directory. Before each run, uvx must resolve to the stub on that PATH, or the check fails
    without running the script: the real uvx is never called."""
    bash = shutil.which("bash")
    expect(bash, "harness: bash is not on PATH")
    report = json.dumps(_harness_report(plugin))
    bad = []
    for n, (row, (writes, exit_code)) in enumerate(HARNESS_RUNS.items(), 1):
        stubs = tmp / "harness-uvx" / str(n)
        stubs.mkdir(parents=True)
        write = f"printf '%s\\n' {shlex.quote(report)} > \"$out\"\n" if writes else ""
        _arg_stub(stubs / "uvx", bash, f"""out=
while [ $# -gt 0 ]; do
    if [ "$1" = --json ]; then out=$2; fi
    shift
done
{write}printf 'stub uvx: said this\\n'
exit {exit_code}
""")
        path = str(stubs)
        uvx = shutil.which("uvx", path=path)
        expect(uvx == str(stubs / "uvx"), f"harness, {row}: uvx resolves to {uvx}, not the stub, on {path}")
        proc = subprocess.run([sys.executable, str(ROOT / "build" / "check_harness.py"), str(plugin)], cwd=ROOT,
                              capture_output=True, text=True, env={"PATH": path, "TMPDIR": path})
        calls = _calls(stubs / "calls.uvx")
        out = Path(calls[-1]) if calls else None
        want_args = ["--python", "3.13", HARNESS_PIN, "harness-check", str(plugin), "--json", str(out)]
        if out is None or calls != want_args or out.name != "harness.json":
            bad.append(f"harness, {row}: uvx was called with {calls!r}, not {want_args!r}")
        elif out.is_relative_to(ROOT) or not out.is_relative_to(stubs) or out.parent.exists():
            bad.append(f"harness, {row}: {out} is not under {stubs}, outside the checkout, or its directory is left")
        cmd = "harness: uvx " + " ".join(calls)
        if writes and not exit_code:
            want = (0, f"{passed}\n", "")
        else:
            want = (1, f"{cmd} exited {exit_code}{'' if writes else ', no JSON written'}\nstub uvx: said this\n", "")
        got = (proc.returncode, proc.stdout, proc.stderr)
        if got != want:
            bad.append(f"harness, {row}: gives exit code, stdout and stderr {got!r}, not {want!r}")
        elif not any(b.startswith(f"harness, {row}:") for b in bad):
            print(f"{row}: exit {proc.returncode}, {proc.stdout.splitlines()[0]}")
    return bad


RECIPE_RUNS = {"a space": ["no plugin here"], "a double quote": ['no "plugin"'], "two arguments": ["a b", "extra"],
               "no argument": []}


def _recipe_runs(tmp: Path) -> list[str]:
    """Runs the real recipe, just harness, once per row of RECIPE_RUNS, each folder made empty under tmp, against one
    stub uvx under tmp that records its arguments and exits 1. The run's PATH is the stub's directory, then the
    caller's PATH; uvx must resolve to the stub on it before any row, or the check fails without running the recipe:
    the real uvx is never called."""
    just, bash = shutil.which("just"), shutil.which("bash")
    expect(just and bash, "just harness: just or bash is not on PATH")
    base = (tmp / "harness-recipe").resolve()
    stubs = base / "stub"
    stubs.mkdir(parents=True)
    _arg_stub(stubs / "uvx", bash, "exit 1\n")
    path = os.pathsep.join([str(stubs), os.environ.get("PATH", "")])
    uvx = shutil.which("uvx", path=path)
    expect(uvx == str(stubs / "uvx"), f"just harness: uvx resolves to {uvx}, not the stub, on {path}")
    env = {**os.environ, "PATH": path}
    plugin = (ROOT / PLUGIN).resolve()
    bad = []
    for row, given in RECIPE_RUNS.items():
        (stubs / "calls.uvx").unlink(missing_ok=True)
        args = [str(base / given[0]), *given[1:]] if given else []
        if args:
            Path(args[0]).mkdir()
        proc = subprocess.run([just, "harness", *args], cwd=ROOT, capture_output=True, text=True, env=env)
        calls = _calls(stubs / "calls.uvx")
        if args:
            want_calls = []
            want = (1, f"harness: no skills/ under {args[0]}\n")
        else:
            out = calls[-1] if calls else ""
            want_calls = ["--python", "3.13", HARNESS_PIN, "harness-check", str(plugin), "--json", out]
            want = (1, f"harness: uvx {' '.join(want_calls)} exited 1, no JSON written\n\n")
            if Path(out).is_relative_to(ROOT):
                bad.append(f"just harness, {row}: uvx was told to write its JSON at {out}, in the checkout")
        got = (proc.returncode, proc.stdout)
        if got != want or calls != want_calls:
            bad.append(f"just harness, {row}: gives exit code and stdout {got!r} and calls of uvx {calls!r}, "
                       f"not {want!r} and {want_calls!r}")
        elif not any(b.startswith(f"just harness, {row}:") for b in bad):
            print(f"just harness, {row}: exit {proc.returncode}, {proc.stdout.splitlines()[0]}")
    return bad


PR_MESSAGE = Path("build/pr_message")
PR_MESSAGE_WORKFLOW = Path(".github/workflows/pr-message.yml")
PARSER = "@conventional-commits/parser"
PARSER_PIN = "0.4.1"
PARSER_INTEGRITY = ("sha512-H2ZmUVt6q+KBccXfMBhbBF14NlANeqHTXL4qCL6QGbMzrc4HDXyzWuxPxPNbz71f/5UkR5DrycP5VO9u7crahg==")
PINNED_USES = re.compile(r"^[^@\s]+@[0-9a-f]{40}$")


def pr_message_problems(package: str, lock: str, workflow: str) -> list[str]:
    """What is wrong with the pr-message wiring, read from the three files' text; empty when nothing is."""
    bad = []
    if json.loads(package).get("dependencies", {}).get(PARSER) != PARSER_PIN:
        bad.append(f"package.json does not pin {PARSER} at exactly {PARSER_PIN}")
    locked = json.loads(lock).get("packages", {}).get(f"node_modules/{PARSER}", {})
    if locked.get("version") != PARSER_PIN:
        bad.append(f"package-lock.json holds {PARSER} {locked.get('version')}, not {PARSER_PIN}")
    if locked.get("integrity") != PARSER_INTEGRITY:
        bad.append(f"package-lock.json's integrity for {PARSER} is {locked.get('integrity')}, not {PARSER_INTEGRITY}")
    wf = yaml.safe_load(workflow)
    on = wf.get("on", wf.get(True)) or {}
    if "edited" not in ((on.get("pull_request") or {}).get("types") or []):
        bad.append("pr-message.yml does not run on the pull_request type edited, so a body edit is not checked")
    jobs = list((wf.get("jobs") or {}).values())
    steps = [s for job in jobs for s in job.get("steps", [])]
    bad += [f"pr-message.yml: uses {s['uses']} is not pinned to a 40-character SHA"
            for s in jobs + steps if "uses" in s and not PINNED_USES.match(s["uses"])]
    bad += [f"pr-message.yml: a run value holds github.event.pull_request: {s['run'].strip()!r}"
            for s in steps if "github.event.pull_request" in str(s.get("run", ""))]
    runs = [str(s.get("run", "")) for s in steps]
    found = lambda pred: next((i for i, r in enumerate(runs) if pred(r)), None)
    npm = found(lambda r: "npm ci --ignore-scripts" in r)
    self_test = found(lambda r: "check.mjs --self-test" in r)
    check = found(lambda r: "check.mjs" in r and "--self-test" not in r)
    if npm is None:
        bad.append("pr-message.yml does not install with npm ci --ignore-scripts from the lock")
    if check is None:
        bad.append("pr-message.yml does not run node check.mjs on the pull request")
    elif self_test is None or self_test > check:
        bad.append("pr-message.yml does not run node check.mjs --self-test before the check")
    else:
        env = steps[check].get("env") or {}
        bad += [f"pr-message.yml: the check's env does not pass {k} from github.event.pull_request.{f}"
                for k, f in (("PR_TITLE", "title"), ("PR_BODY", "body"), ("PR_NUMBER", "number"), ("PR_HEAD_REF", "head.ref"))
                if env.get(k) != f"${{{{ github.event.pull_request.{f} }}}}"]
    return bad


def pr_message(tmp: Path) -> None:
    """the pr-message workflow's wiring, read offline as text (no node, no network): package.json pins
    @conventional-commits/parser at exactly 0.4.1 and package-lock.json locks that version with release-please-action
    45996ed's integrity; pr-message.yml runs on edited, pins every uses, of a step or a job, to a SHA, installs with npm ci
    --ignore-scripts, runs check.mjs --self-test before the check, and passes the title, body, number and head ref only
    through env, never in a run value; each of seven planted bugs turns it red"""
    texts = {name: (ROOT / path).read_text(encoding="utf-8") for name, path in
             (("package", PR_MESSAGE / "package.json"), ("lock", PR_MESSAGE / "package-lock.json"),
              ("workflow", PR_MESSAGE_WORKFLOW))}
    bad = pr_message_problems(**texts)
    expect(not bad, "; ".join(bad))
    print(f"pr-message: {PARSER} {PARSER_PIN} pinned and locked, {PR_MESSAGE_WORKFLOW} wired")
    run_line = "      - run: node check.mjs --self-test\n"
    planted = {
        "lock version changed": ("lock", '"version": "0.4.1"', '"version": "0.4.0"', "package-lock.json holds"),
        "a uses at a tag": ("workflow", "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
                            "actions/checkout@v7", "is not pinned to a 40-character SHA"),
        "the body in a run block": ("workflow", "        run: node check.mjs\n",
                                    "        run: |\n          echo checking\n"
                                    "          echo \"${{ github.event.pull_request.body }}\" | node check.mjs --stdin\n",
                                    "a run value holds github.event.pull_request"),
        "a job's uses at a tag": ("workflow", "    runs-on: ubuntu-latest\n",
                                  "    runs-on: ubuntu-latest\n  reusable:\n    uses: octo/repo/.github/workflows/w.yml@v1\n",
                                  "uses octo/repo/.github/workflows/w.yml@v1 is not pinned"),
        "edited removed": ("workflow", "opened, edited, synchronize", "opened, synchronize", "type edited"),
        "the self-test line removed": ("workflow", run_line, "", "--self-test before the check"),
        "PR_HEAD_REF removed": ("workflow", "          PR_HEAD_REF: ${{ github.event.pull_request.head.ref }}\n", "",
                                "does not pass PR_HEAD_REF"),
    }
    for label, (name, old, new, words) in planted.items():
        expect(texts[name].count(old) == 1, f"planted bug {label}: {old!r} is not once in the {name}")
        found = pr_message_problems(**{**texts, name: texts[name].replace(old, new)})
        expect(any(words in f for f in found), f"planted bug {label}: not caught, problems {found}")
        print(f"planted {label}: {next(f for f in found if words in f)}")


STEPS = {"unit": unit, "init-0.2": init_02, "writing-guide": writing_guide, "decision-template": decision_template, "init-0.1": init_01, "google-fixtures": google_fixtures,
         "migration": migration, "profile-migration": profile_migration, "m365": m365, "copilot": copilot,
         "builtin-profile": builtin_profile, "copies": copies, "m365-agent": m365_agent, "live-capture": live_capture, "tickets": tickets,
         "metric-routing": metric_routing, "projection-text": projection_text, "fragment-destination": fragment_destination, "decision-port": decision_port,
         "person-id": person_id, "knowledge-impact": knowledge_impact,
         "bundles": bundles, "index": index,
         "workflows": workflows, "obsidian-setup": obsidian_setup, "viewer": viewer, "dogfood": dogfood,
         "closing": closing, "harness": harness, "pr-message": pr_message}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("steps", nargs="*", metavar="STEP", help="steps to run (default: all, in order)")
    parser.add_argument("--list", action="store_true", help="list the steps and exit")
    args = parser.parse_args(argv)
    if args.list:
        for name, step in STEPS.items():
            print(f"{name:18} {' '.join(step.__doc__.split())}")
        return 0
    unknown = [s for s in args.steps if s not in STEPS]
    if unknown:
        parser.error(f"unknown step {', '.join(unknown)}; --list names them")
    chosen = args.steps or list(STEPS)
    tmp = Path(tempfile.mkdtemp(prefix="okf-checks-"))
    try:
        for name in chosen:
            print(f"[{name}] {' '.join(STEPS[name].__doc__.split())}")
            try:
                STEPS[name](tmp)
            except Fail as e:
                print(f"FAIL [{name}] {e}")
                return 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"OK: {len(chosen)} steps")
    return 0


if __name__ == "__main__":
    sys.exit(main())
