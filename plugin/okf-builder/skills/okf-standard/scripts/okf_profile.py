#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.9"
# dependencies = ["pyyaml"]
# ///
"""okf_profile.py — Load and compose the Domain Profile of a knowledge/3.0 bundle (standard §4.1, SDR-0019).

Usage:
    uv run okf_profile.py [path/to/bundle] [--json]      # the structural findings and the sources in force
    uv run okf_lint.py <bundle> --profiles [<path>]      # what is in force at a path, and which source declared it
    uv run okf_profile.py --check-builtin <OKF-STANDARD.md>   # the built-in profile against the §4 type table

Layers merge from general to specific: the built-in Domain Profile
(<skills>/okf-standard/profiles/knowledge-3.0.md, or the copy an exported
package inlines in BUILTIN_TEXT), each profile `extends` names
in order (depth first), the bundle's own base/profile.md, then `families`, then
`by_type`. References are read locally only: a bundle path (`/base/...`) from
the bundle's working tree, `<repo-path>@<commit>` with `git show` from the
repository that holds the bundle. A URL is never read. Validator commands are
never run here.

Structural findings: PROFILE_INVALID, PROFILE_DUPLICATE_ID, PROFILE_REDEFINED,
PROFILE_UNREADABLE, PROFILE_MISPLACED. Concepts are not validated here.
"""
from __future__ import annotations

import argparse
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))
from okf_common import (PROFILE_30, SPEC_KEYS, Doc, declared_profile, find_bundle, parse_yaml,  # noqa: E402
                        split_frontmatter)

FIELD_TYPES = ("string", "integer", "boolean", "date", "datetime", "date_or_datetime", "actor", "list", "enum", "path",
               "map")
KEY_TYPES = ("string", "integer", "boolean", "date", "datetime", "date_or_datetime", "actor", "enum", "path")
LEVELS = ("error", "warn")
RANK = {"warn": 0, "error": 1}
PROFILE_KEYS = ("extends", "types", "kinds", "families", "forbidden", "fixed", "by_type", "rules", "validator",
                "questions", "aliases")
TYPE_KEYS = {"extends", "description", "fields", "directory", "prefix", "note"}
_BOOL_WORDS = {True: "YES, ON or TRUE", False: "NO, OFF or FALSE"}
DECISION = "Decision"  # the type every decision type extends; only such a type declares a prefix (standard §4.1)
PREFIX_RE = re.compile(r"^[A-Z]{2,5}$")
KIND_KEYS = {"extends", "description", "directory", "states", "holds", "note"}
OPERATIONAL = "Operational Bundle"  # the abstract kind every operational kind extends (standard §2.2, SDR-0024)
DOMAIN_BUNDLE = "Domain Bundle"     # the kind a bundle without `kind` is; never declared under kinds
BASE_STATES = ("open", "closed")    # the states of every operational kind; closed is the only terminal one
KIND_DIR_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*/$")
RESERVED_KIND_DIRS = ("fragments/", "base/", "projections/")
FIELD_KEYS = {"type", "of", "values", "keys", "required", "level", "code", "note"}
MAP_KEY_KEYS = {"type", "values", "required", "note"}  # a key of a map field: one level deep, its breaches the field's
FAMILY_KEYS = {"types", "required", "fixed", "forbidden", "fields", "description", "note"}
BY_TYPE_KEYS = {"required", "fixed", "forbidden", "values", "fields"}
DOMAIN_PROFILE = "Domain Profile"
OWN_REL = "base/profile.md"
BUILTIN = "built-in"  # the source label of the built-in layer
BUILTIN_LABEL = "<skills>/okf-standard/profiles/knowledge-3.0.md"
# scripts/ sits beside profiles/ in okf-standard. A copy without profiles/ reads BUILTIN_TEXT, the copy of that
# file an exported package inlines here (build/export_m365.py), and without either falls back to the names of §4
BUILTIN_PATH = Path(__file__).resolve().parent.parent / "profiles" / "knowledge-3.0.md"
BUILTIN_TEXT: str | None = None
STANDARD_TYPE_NAMES = ("Project", "Architecture View", DECISION, "Architecture Decision", "Term", "Glossary", "System",
                       "API", "Dataset", "Table", "Metric", "Attested Computation", "Runbook", "Playbook", "Policy",
                       "Reference", "Knowledge Fragment", "Open Question", "Conflict Log", DOMAIN_PROFILE, "Log")
URL_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*://")
COMMIT_RE = re.compile(r"^[0-9a-fA-F]{4,40}$")
FAMILY_RE = re.compile(r"^/base/(?:[^/\s]+/)+$")
IGNORED_20_NOTICE = ("Domain Profile {rel} ignored: profile knowledge/2.0 reads no Domain Profile; "
                     "run okf_migrate.py --profile knowledge/3.0")


# --------------------------------------------------------------------------
# Schema (§4.1 Keys): PROFILE_INVALID
# --------------------------------------------------------------------------
def _is_map(v: Any) -> bool:
    return isinstance(v, dict)


def _str_list(v: Any) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) and x.strip() for x in v)


def _level_ok(entry: dict, where: str, errs: list[str]) -> None:
    if "level" in entry and entry["level"] not in LEVELS:
        errs.append(f"{where}: level '{entry['level']}' is not error|warn")
    if "code" in entry and not (isinstance(entry["code"], str) and entry["code"].strip()):
        errs.append(f"{where}: code must be a non-empty string")


def _check_field(fid: str, d: Any, where: str, errs: list[str]) -> None:
    w = f"{where}.{fid}"
    if not _is_map(d):
        errs.append(f"{w}: a field is a map with 'type'")
        return
    extra = sorted(set(d) - FIELD_KEYS)
    if extra:
        errs.append(f"{w}: unknown key(s) {', '.join(extra)}")
    ft = d.get("type")
    if ft not in FIELD_TYPES:
        errs.append(f"{w}: field type '{ft}' is not one of {', '.join(FIELD_TYPES)}")
    if ft == "list" and d.get("of") not in tuple(t for t in FIELD_TYPES if t != "list"):
        errs.append(f"{w}: a list needs 'of', the field type of each item")
    if ft != "list" and "of" in d:
        errs.append(f"{w}: 'of' applies to a list only")
    if ft == "map" or (ft == "list" and d.get("of") == "map"):
        _check_map_keys(d.get("keys"), w, errs)
    elif "keys" in d:
        errs.append(f"{w}: 'keys' applies to a map, or a list of map, only")
    if ft == "enum" and not (isinstance(d.get("values"), list) and d["values"]):
        errs.append(f"{w}: an enum needs a non-empty 'values'")
    if ft != "enum" and "values" in d:
        errs.append(f"{w}: 'values' applies to an enum only")
    req = d.get("required", False)
    if not (isinstance(req, bool) or _is_map(req)):
        errs.append(f"{w}: required is true, false or {{ level, code }}")
    if _is_map(req):
        extra = sorted(set(req) - {"level", "code"})
        if extra:
            errs.append(f"{w}.required: unknown key(s) {', '.join(extra)}")
        _level_ok(req, f"{w}.required", errs)
    _level_ok(d, w, errs)


def _check_map_keys(keys: Any, w: str, errs: list[str]) -> None:
    """The keys of a map field: each one a field definition of a scalar type with its own required (true or false);
    one level deep, so a key is never a map or a list, and its level and code are the field's."""
    if not (_is_map(keys) and keys):
        errs.append(f"{w}: a map needs 'keys', a map key → {{ type, required }}")
        return
    for k, kd in keys.items():
        kw = f"{w}.keys.{k}"
        if not _is_map(kd):
            errs.append(f"{kw}: a key is a map with 'type'")
            continue
        why = []  # one message per key: a key declared as a map or a list breaks its type and its keys at once
        if kd.get("type") not in KEY_TYPES:
            why.append(f"key type '{kd.get('type')}' is not one of {', '.join(KEY_TYPES)} (one level deep: a key is "
                       "never a map or a list)")
        extra = sorted(set(kd) - MAP_KEY_KEYS)
        if extra:
            why.append(f"unknown key(s) {', '.join(extra)} (a key takes type, values, required and note; its level "
                       "and code are the field's)")
        if kd.get("type") == "enum" and not (isinstance(kd.get("values"), list) and kd["values"]):
            why.append("an enum needs a non-empty 'values'")
        if kd.get("type") != "enum" and "values" in kd:
            why.append("'values' applies to an enum only")
        if not isinstance(kd.get("required", False), bool):
            why.append("required is true or false")
        if why:
            errs.append(f"{kw}: {'; '.join(why)}")


def _check_required(v: Any, where: str, errs: list[str]) -> None:
    if v is None or _str_list(v):
        return
    if not _is_map(v):
        errs.append(f"{where}.required: a list of keys, or a map key → true | false | {{ level, code }}")
        return
    for k, r in v.items():
        if isinstance(r, bool):
            continue
        if not _is_map(r) or set(r) - {"level", "code"}:
            errs.append(f"{where}.required.{k}: true, false or {{ level, code }}")
            continue
        _level_ok(r, f"{where}.required.{k}", errs)


def _check_keyed(v: Any, where: str, need: str | None, errs: list[str]) -> None:
    """forbidden ({ reason, level, code }) or fixed ({ value, level, code })."""
    if v is None:
        return
    if not _is_map(v):
        errs.append(f"{where}: a map key → {{ {'value' if need else 'reason'}, level }}")
        return
    allowed = {"value", "level", "code", "reason", "note"} if need else {"reason", "level", "code", "note"}
    for k, e in v.items():
        if not _is_map(e):
            errs.append(f"{where}.{k}: a map {{ {'value' if need else 'reason'}, level }}")
            continue
        extra = sorted(set(e) - allowed)
        if extra:
            errs.append(f"{where}.{k}: unknown key(s) {', '.join(extra)}")
        if need and need not in e:
            errs.append(f"{where}.{k}: a fixed key needs its 'value'")
        _level_ok(e, f"{where}.{k}", errs)


def _check_fields_map(v: Any, where: str, errs: list[str]) -> None:
    if v is None:
        return
    if not _is_map(v):
        errs.append(f"{where}: a map field id → definition")
        return
    for fid, d in v.items():
        _check_field(str(fid), d, where, errs)


def validate_schema(fm: dict) -> list[str]:
    """Messages for every breach of the §4.1 schema in a Domain Profile's frontmatter."""
    errs: list[str] = []
    ext = fm.get("extends")
    if ext is not None and not _str_list(ext):
        errs.append("extends: a list of references (/base/... or <path>@<commit>)")
    types = fm.get("types")
    if types is not None:
        if not _is_map(types):
            errs.append("types: a map type id → definition")
        else:
            for tid, t in types.items():
                if t is None:
                    continue
                if not _is_map(t):
                    errs.append(f"types.{tid}: a map {{ extends, description, fields }}")
                    continue
                extra = sorted(set(t) - TYPE_KEYS)
                if extra:
                    errs.append(f"types.{tid}: unknown key(s) {', '.join(extra)}")
                if "extends" in t and not (isinstance(t["extends"], str) and t["extends"].strip()):
                    errs.append(f"types.{tid}.extends: the id of one type")
                if "prefix" in t and isinstance(t["prefix"], bool):
                    errs.append(f"types.{tid}.prefix: YAML reads {_BOOL_WORDS[t['prefix']]} as a boolean; write the "
                                "prefix in quotes (prefix: \"NO\")")
                elif "prefix" in t and not (isinstance(t["prefix"], str) and PREFIX_RE.fullmatch(t["prefix"])):
                    errs.append(f"types.{tid}.prefix: 2 to 5 capital letters (SDR)")
                _check_fields_map(t.get("fields"), f"types.{tid}.fields", errs)
    kinds = fm.get("kinds")
    if kinds is not None:
        if not _is_map(kinds):
            errs.append("kinds: a map kind id → definition")
        else:
            for kid, k in kinds.items():
                w = f"kinds.{kid}"
                if kid == DOMAIN_BUNDLE:
                    errs.append(f"{w}: '{DOMAIN_BUNDLE}' is the kind of a bundle without kind, never declared")
                    continue
                if k is None:
                    continue
                if not _is_map(k):
                    errs.append(f"{w}: a map {{ extends, description, directory, states, holds }}")
                    continue
                extra = sorted(set(k) - KIND_KEYS)
                if extra:
                    errs.append(f"{w}: unknown key(s) {', '.join(extra)}")
                if "extends" in k and not (isinstance(k["extends"], str) and k["extends"].strip()):
                    errs.append(f"{w}.extends: the id of one kind")
                if "directory" in k:
                    d = k["directory"]
                    if not (isinstance(d, str) and KIND_DIR_RE.match(d)):
                        errs.append(f"{w}.directory: one kebab-case directory name ending in / (requests/)")
                    elif d in RESERVED_KIND_DIRS:
                        errs.append(f"{w}.directory: {d} is a layer of the bundle")
                if "states" in k:
                    st = k["states"]
                    if not (_str_list(st) and st):
                        errs.append(f"{w}.states: a non-empty list of state names")
                    elif set(st) & set(BASE_STATES):
                        errs.append(f"{w}.states: open and closed are every kind's; list only the states between them")
                if "holds" in k and not _str_list(k["holds"]):
                    errs.append(f"{w}.holds: a list of kind ids")
    fams = fm.get("families")
    if fams is not None:
        if not _is_map(fams):
            errs.append("families: a map /base/<dir>/ → schema")
        else:
            for d, f in fams.items():
                w = f"families.{d}"
                if not FAMILY_RE.match(str(d)):
                    errs.append(f"{w}: a family is a directory under base/, written /base/<dir>/")
                if f is None:
                    continue
                if not _is_map(f):
                    errs.append(f"{w}: a map {{ types, required, fixed, forbidden }}")
                    continue
                extra = sorted(set(f) - FAMILY_KEYS)
                if extra:
                    errs.append(f"{w}: unknown key(s) {', '.join(extra)}")
                if "types" in f and not _str_list(f["types"]):
                    errs.append(f"{w}.types: a list of type ids")
                _check_required(f.get("required"), w, errs)
                _check_keyed(f.get("fixed"), f"{w}.fixed", "value", errs)
                _check_keyed(f.get("forbidden"), f"{w}.forbidden", None, errs)
                _check_fields_map(f.get("fields"), f"{w}.fields", errs)
    _check_keyed(fm.get("forbidden"), "forbidden", None, errs)
    _check_keyed(fm.get("fixed"), "fixed", "value", errs)
    bt = fm.get("by_type")
    if bt is not None:
        if not _is_map(bt):
            errs.append("by_type: a map type id → { required, fixed, forbidden, values }")
        else:
            for tid, e in bt.items():
                w = f"by_type.{tid}"
                if e is None:
                    continue
                if not _is_map(e):
                    errs.append(f"{w}: a map {{ required, fixed, forbidden, values }}")
                    continue
                extra = sorted(set(e) - BY_TYPE_KEYS)
                if extra:
                    errs.append(f"{w}: unknown key(s) {', '.join(extra)}")
                _check_required(e.get("required"), w, errs)
                _check_keyed(e.get("fixed"), f"{w}.fixed", "value", errs)
                _check_keyed(e.get("forbidden"), f"{w}.forbidden", None, errs)
                _check_fields_map(e.get("fields"), f"{w}.fields", errs)
                vals = e.get("values")
                if vals is not None and not (_is_map(vals) and all(isinstance(x, list) and x for x in vals.values())):
                    errs.append(f"{w}.values: a map field → non-empty list of values to add")
    rules = fm.get("rules")
    if rules is not None:
        if not isinstance(rules, list):
            errs.append("rules: a list of { name, when, require, level }")
        else:
            for n, r in enumerate(rules):
                w = f"rules[{n}]"
                if not _is_map(r):
                    errs.append(f"{w}: a map {{ name, when, require, level }}")
                    continue
                if not (isinstance(r.get("name"), str) and r["name"].strip()):
                    errs.append(f"{w}: a rule needs a 'name'")
                if not (_is_map(r.get("when")) and r["when"]):
                    errs.append(f"{w}: a rule needs 'when', a map field → value")
                if not (_str_list(r.get("require")) and r["require"]):
                    errs.append(f"{w}: a rule needs 'require', a list of fields")
                extra = sorted(set(r) - {"name", "when", "require", "level", "code", "note"})
                if extra:
                    errs.append(f"{w}: unknown key(s) {', '.join(extra)}")
                _level_ok(r, w, errs)
    vals = fm.get("validator")
    if vals is not None:
        if not isinstance(vals, list):
            errs.append("validator: a list of { name, types, families, command }")
        else:
            for n, v in enumerate(vals):
                w = f"validator[{n}]"
                if not _is_map(v) or not (isinstance(v.get("name"), str) and v["name"].strip()):
                    errs.append(f"{w}: a validator needs a 'name'")
                    continue
                if not (isinstance(v.get("command"), str) and v["command"].strip()):
                    errs.append(f"{w}: a validator needs a 'command'")
                for k in ("types", "families"):
                    if k in v and not _str_list(v[k]):
                        errs.append(f"{w}.{k}: a list")
    qs = fm.get("questions")
    if qs is not None:
        if not isinstance(qs, list):
            errs.append("questions: a list of { question, field | concept }")
        else:
            for n, q in enumerate(qs):
                w = f"questions[{n}]"
                if not _is_map(q) or not isinstance(q.get("question"), str):
                    errs.append(f"{w}: a question needs 'question'")
                    continue
                if ("field" in q) == ("concept" in q):
                    errs.append(f"{w}: exactly one of 'field' (Type.field) or 'concept' (/base/...)")
                elif "field" in q and not re.match(r"^[^.]+\.[^.]+$", str(q["field"])):
                    errs.append(f"{w}.field: written Type.field")
                elif "concept" in q and not str(q["concept"]).startswith("/"):
                    errs.append(f"{w}.concept: a bundle path starting with /")
    al = fm.get("aliases")
    if al is not None:
        if not _is_map(al) or set(al) - {"types", "fields", "values"}:
            errs.append("aliases: a map with types, fields and values")
        else:
            for k in ("types", "fields"):
                m = al.get(k)
                if m is not None and not (_is_map(m) and all(isinstance(x, str) and x for x in m.values())):
                    errs.append(f"aliases.{k}: a map local name → declared name")
            vv = al.get("values")
            if vv is not None and not (isinstance(vv, list) and all(
                    _is_map(x) and _is_map(x.get("from")) and x["from"] and _is_map(x.get("to")) and x["to"]
                    for x in vv)):
                errs.append("aliases.values: a list of { from: { field: value }, to: { field: value } }")
    return errs


# --------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------
@dataclass
class Layer:
    source: str  # how findings and --profiles name it
    data: dict


@dataclass
class Resolved:
    """The Domain Profile of a bundle, composed from its layers."""
    sources: list[str] = field(default_factory=list)
    types: dict = field(default_factory=dict)        # id → { extends, description, directory, prefix, fields, source }
    kinds: dict = field(default_factory=dict)        # id → { extends, description, directory, states, holds, source }
    forbidden: dict = field(default_factory=dict)    # key → { reason, level, code, source }
    fixed: dict = field(default_factory=dict)        # key → { value, level, code, source }
    families: dict = field(default_factory=dict)     # /base/dir/ → { types, required, fixed, forbidden, source }
    by_type: dict = field(default_factory=dict)      # type → { required, fixed, forbidden, values }
    rules: list = field(default_factory=list)
    validators: list = field(default_factory=list)
    questions: list = field(default_factory=list)
    aliases: dict = field(default_factory=lambda: {"types": {}, "fields": {}, "values": []})
    findings: list = field(default_factory=list)
    has_own: bool = False                            # base/profile.md is in force (3.0, not deprecated)
    builtin_file: bool = False                       # the built-in layer came from its file or its inlined copy
    extended: set = field(default_factory=set)       # bundle rels of the working-tree profiles extends reaches
    layers: list = field(default_factory=list)       # the Layers merged, general to specific (an instance reuses them)

    def add(self, code: str, path: str, msg: str) -> None:
        self.findings.append({"level": "ERROR", "code": code, "path": path, "message": msg})


def _fm_of(text: str) -> tuple[dict | None, str | None]:
    raw, _ = split_frontmatter(text)
    if raw is None:
        return None, "no YAML frontmatter block"
    try:
        return parse_yaml(raw), None
    except Exception as e:  # noqa: BLE001
        return None, f"frontmatter cannot be parsed: {e}"


class _Reader:
    """Follows `extends` depth first; layers come out general to specific."""

    def __init__(self, bundle: Path, r: Resolved) -> None:
        self.bundle, self.r = bundle, r
        self.layers: list[Layer] = []
        self.visited: set = set()
        self._top: str | None | bool = False  # False: not asked yet

    # git, only for <path>@<commit>; never a network operation: --no-lazy-fetch stops a partial
    # clone from fetching a missing object from its promisor remote. Git older than 2.44 rejects
    # the option and every call fails, so an old git can never fall back to fetching.
    def _git(self, *args: str) -> subprocess.CompletedProcess | None:
        try:
            return subprocess.run(["git", "--no-lazy-fetch", "-C", str(self.bundle), *args], capture_output=True,
                                  text=True, env={**os.environ, "GIT_NO_LAZY_FETCH": "1"})
        except OSError:
            return None

    def toplevel(self) -> str | None:
        if self._top is False:
            p = self._git("rev-parse", "--show-toplevel")
            self._top = p.stdout.strip() if p is not None and p.returncode == 0 else None
        return self._top

    def git_read(self, path: str, commit: str, where: str, ref: str) -> tuple[tuple | None, str | None]:
        p = self._git("version")
        if p is None or p.returncode != 0:
            self.r.add("PROFILE_UNREADABLE", where, f"extends '{ref}': reading a pinned profile needs git 2.44 or "
                       "later (git --no-lazy-fetch), so that lint never fetches over the network")
            return None, None
        top = self.toplevel()
        if top is None:
            self.r.add("PROFILE_UNREADABLE", where, f"extends '{ref}': the bundle is not inside a git repository")
            return None, None
        p = self._git("rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}")
        if p is None or p.returncode != 0:
            self.r.add("PROFILE_UNREADABLE", where, f"extends '{ref}': git cannot resolve commit {commit}")
            return None, None
        sha = p.stdout.strip()
        p = self._git("show", f"{sha}:{path}")
        if p is None or p.returncode != 0:
            listed = self._git("ls-tree", "--full-tree", "--name-only", sha, "--", path)
            if listed is not None and listed.returncode == 0 and listed.stdout.strip():
                self.r.add("PROFILE_UNREADABLE", where, f"extends '{ref}': {path} at commit {commit} is not in the "
                           "local object store (partial clone?); lint does not fetch it")
                return None, None
            self.r.add("PROFILE_UNREADABLE", where, f"extends '{ref}': {path} does not exist at commit {commit}")
            return None, None
        return ("git", path, sha), p.stdout

    def resolve(self, ref: str, where: str, commit: str | None) -> tuple[tuple | None, str | None, str | None, str | None]:
        """(node key, label, text, commit context) of a reference, or Nones after reporting why."""
        none = (None, None, None, None)
        if URL_RE.match(ref):
            self.r.add("PROFILE_UNREADABLE", where,
                       f"extends '{ref}': URLs are not read (lint reads references locally; URL support is not implemented)")
            return none
        if ref.startswith("/"):
            rel = posixpath.normpath(ref.lstrip("/"))
            if rel.startswith(".."):
                self.r.add("PROFILE_UNREADABLE", where, f"extends '{ref}': the path leaves the bundle")
                return none
            if commit is None:
                p = self.bundle / rel
                if not p.is_file():
                    self.r.add("PROFILE_UNREADABLE", where, f"extends '{ref}': {rel} does not exist in the bundle")
                    return none
                return ("wt", rel), rel, p.read_text(encoding="utf-8"), None
            # a bundle path inside a pinned profile stays at that profile's commit
            top = self.toplevel()
            in_repo = Path(self.bundle).resolve().relative_to(Path(top).resolve()).as_posix() if top else ""
            path = posixpath.join(in_repo, rel) if in_repo not in ("", ".") else rel
            key, text = self.git_read(path, commit, where, ref)
            return (key, f"{path}@{commit}", text, commit) if key else none
        if "@" in ref:
            path, c = ref.rsplit("@", 1)
            path = posixpath.normpath(path)
            if not COMMIT_RE.match(c) or not path or path.startswith(("..", "/")):
                self.r.add("PROFILE_INVALID", where,
                           f"extends '{ref}': a pinned reference is <repo-relative path>@<commit hash>")
                return none
            key, text = self.git_read(path, c, where, ref)
            return (key, ref, text, c) if key else none
        self.r.add("PROFILE_INVALID", where,
                   f"extends '{ref}': neither a bundle path (/base/...) nor <repo-relative path>@<commit>")
        return none

    def visit(self, key: tuple, label: str, fm: dict, commit: str | None, stack: list[tuple[tuple, str]]) -> None:
        self.visited.add(key)
        if key[0] == "wt":
            self.r.extended.add(key[1])
        if fm.get("type") != DOMAIN_PROFILE:
            self.r.add("PROFILE_INVALID", label, f"a profile in extends must have type: {DOMAIN_PROFILE}")
            return
        errs = validate_schema(fm)
        for e in errs:
            self.r.add("PROFILE_INVALID", label, e)
        if errs:
            return
        here = [*stack, (key, label)]
        for ref in fm.get("extends") or []:
            k, lab, text, c = self.resolve(ref, label, commit)
            if k is None:
                continue
            on_stack = [s for s, _ in here]
            if k in on_stack:
                cycle = [lb for _, lb in here[on_stack.index(k):]] + [lab]
                self.r.add("PROFILE_INVALID", label, f"extends cycle: {' → '.join(cycle)}")
                continue
            if k in self.visited:
                continue
            sub, err = _fm_of(text)
            if sub is None:
                self.visited.add(k)
                self.r.add("PROFILE_INVALID", lab, err)
                continue
            self.visit(k, lab, sub, c, here)
        self.layers.append(Layer(label, fm))


def builtin_text(builtin: Path | None = None) -> str | None:
    """The built-in Domain Profile: the given file; by default its file, else the inlined copy."""
    path = BUILTIN_PATH if builtin is None else builtin
    if path.is_file():
        return path.read_text(encoding="utf-8")
    return BUILTIN_TEXT if builtin is None else None


def load_profile(bundle: Path, read_own: bool | None = None, builtin: Path | None = None,
                 domain: Resolved | None = None) -> Resolved:
    """Compose the Domain Profile of a bundle. read_own defaults to: the bundle is knowledge/3.0.
    domain: for an operational bundle (standard §2.2), the Domain Profile of the domain bundle at the top of its tree;
    its layers come first, in place of the built-in layer, and the bundle's own base/profile.md may not declare kinds."""
    r = Resolved()
    if read_own is None:
        read_own = declared_profile(bundle) == PROFILE_30
    text = None if domain is not None else builtin_text(builtin)
    layers: list[Layer] = list(domain.layers) if domain is not None else []
    if domain is not None:
        r.builtin_file, r.has_own = domain.builtin_file, domain.has_own
    elif text is not None:
        fm, err = _fm_of(text)
        errs = [err] if fm is None else validate_schema(fm)
        for e in errs:
            r.add("PROFILE_INVALID", BUILTIN_LABEL, e)
        if not errs:
            layers.append(Layer(BUILTIN, fm))
            r.builtin_file = True
    if domain is None and not r.builtin_file:
        names = {n: {} for n in STANDARD_TYPE_NAMES} | {"Architecture Decision": {"extends": DECISION}}
        layers.append(Layer(BUILTIN, {"types": names, "kinds": {OPERATIONAL: {}}}))
    own = bundle / OWN_REL
    if read_own and own.is_file():
        fm, err = _fm_of(own.read_text(encoding="utf-8"))
        if fm is None:
            r.add("PROFILE_INVALID", OWN_REL, err)
        elif fm.get("type") != DOMAIN_PROFILE:
            r.add("PROFILE_INVALID", OWN_REL, f"base/profile.md must have type: {DOMAIN_PROFILE}")
        elif fm.get("status") != "deprecated":  # a deprecated profile: the bundle dropped it
            r.has_own = True
            reader = _Reader(bundle, r)
            reader.visit(("wt", OWN_REL), OWN_REL, fm, None, [])
            r.extended.discard(OWN_REL)
            if domain is not None:
                for lay in reader.layers:
                    if lay.data.get("kinds"):
                        r.add("PROFILE_INVALID", lay.source, "kinds: only a domain bundle declares kinds; an "
                              "operational bundle follows the kinds of its domain bundle (standard §2.2)")
                        lay.data = {k: v for k, v in lay.data.items() if k != "kinds"}
            layers += reader.layers
    r.layers = layers
    _merge(r, layers)
    if domain is not None:  # the domain bundle reports what its own layers break; an instance reports only its own
        r.findings = [f for f in r.findings if f not in domain.findings]
    return r


# --------------------------------------------------------------------------
# Composition (§4.1 Composition): PROFILE_DUPLICATE_ID, PROFILE_REDEFINED
# --------------------------------------------------------------------------
def _req_map(v: Any) -> dict:
    """required as a list or a map → { key: {level, code} | {optional: True} }."""
    if v is None:
        return {}
    if isinstance(v, list):
        return {k: {"level": "error"} for k in v}
    out = {}
    for k, e in v.items():
        if e is False:
            out[k] = {"optional": True}
        elif e is True:
            out[k] = {"level": "error"}
        else:
            out[k] = {"level": e.get("level", "error"), **({"code": e["code"]} if "code" in e else {})}
    return out


def _lvl(e: dict) -> str:
    return e.get("level", "error")


def _raise_into(dst: dict, src: dict) -> None:
    """Combine requirements, fixed or forbidden keys: the highest level wins; on a tie the first one stays.
    A raised entry without a code keeps the code it raises, so lint reports it under the same code."""
    for k, e in src.items():
        if k not in dst or RANK[_lvl(e)] > RANK[_lvl(dst[k])]:
            kept = {"code": dst[k]["code"]} if k in dst and "code" in dst[k] and "code" not in e else {}
            dst[k] = {**kept, **e}


def ancestors(r: Resolved, t: str) -> list[str]:
    """The types t extends, nearest first; stops at an unknown type or a cycle."""
    out, seen = [], {t}
    cur = (r.types.get(t) or {}).get("extends")
    while cur and cur in r.types and cur not in seen:
        out.append(cur)
        seen.add(cur)
        cur = r.types[cur].get("extends")
    return out


def is_a(r: Resolved, t: str, base: str) -> bool:
    """t is base or a type that extends it."""
    return t == base or base in ancestors(r, t)


def prefix_in_force(r: Resolved, t: str) -> str | None:
    """The prefix of the file names of type t: its own, else that of the nearest type it extends that declares one.
    None for a type that is not a Decision, whatever it declares."""
    if not is_a(r, t, DECISION):
        return None
    for x in (t, *ancestors(r, t)):
        p = (r.types.get(x) or {}).get("prefix")
        if p:
            return p
    return None


def directory_in_force(r: Resolved, t: str) -> str | None:
    """The directory of the concepts of type t: the one it declares, else that of the nearest type it extends that
    declares one. None when neither t nor a type it extends declares one."""
    for x in (t, *ancestors(r, t)):
        d = (r.types.get(x) or {}).get("directory")
        if d:
            return d
    return None


def _check_prefixes(r: Resolved) -> None:
    """Only a type that is a Decision declares a prefix, and no two types declare the same one (PROFILE_INVALID)."""
    declared: dict = {}
    for tid, t in r.types.items():
        p = t.get("prefix")
        if not p:
            continue
        if not is_a(r, tid, DECISION):
            r.add("PROFILE_INVALID", t["source"], f"type '{tid}' declares a prefix but is not a Decision")
        elif p in declared:
            r.add("PROFILE_INVALID", t["source"], f"types '{declared[p]}' and '{tid}' share the prefix {p}")
        else:
            declared[p] = tid


def _subtypes(r: Resolved, t: str) -> list[str]:
    return [x for x in r.types if x != t and t in ancestors(r, x)]


def type_in_force(r: Resolved, t: str) -> dict:
    """Fields, requirements, fixed and forbidden keys in force for type t, its ancestors' included."""
    chain = [*reversed(ancestors(r, t)), t]
    fields: dict = {}
    required: dict = {}
    for x in chain:
        for fid, d in ((r.types.get(x) or {}).get("fields") or {}).items():
            fields[fid] = {**d, "declared_by": x}
            if "values" in d:
                fields[fid]["values"] = [{"value": v, "source": d["source"]} for v in d["values"]]
            req = d.get("required")
            if req:
                req = req if isinstance(req, dict) else {}
                required[fid] = {"level": req.get("level", d.get("level", "error")),
                                 **({"code": req["code"]} if "code" in req else {}), "source": d["source"]}
    fixed = {k: dict(v) for k, v in r.fixed.items()}
    forbidden = {k: dict(v) for k, v in r.forbidden.items()}
    for x in chain:
        bt = r.by_type.get(x) or {}
        _raise_into(required, bt.get("required", {}))
        _raise_into(fixed, bt.get("fixed", {}))
        _raise_into(forbidden, bt.get("forbidden", {}))
        for fid, vals in bt.get("values", {}).items():
            if fid in fields and "values" in fields[fid]:
                have = {v["value"] for v in fields[fid]["values"]}
                fields[fid]["values"] += [v for v in vals if v["value"] not in have]
    return {"fields": fields, "required": required, "fixed": fixed, "forbidden": forbidden}


def _check_lowering(r: Resolved, where: str, src: str, entry: dict, req_in: dict, fixed_in: dict,
                    forb_in: dict, fields_in: dict) -> None:
    """PROFILE_REDEFINED for a by_type or family entry that changes or lowers what is in force."""
    for k, e in _req_map(entry.get("required")).items():
        cur = req_in.get(k)
        if cur and e.get("optional"):
            r.add("PROFILE_REDEFINED", src, f"{where}: makes '{k}' optional, required by {cur['source']}")
        elif cur and RANK[_lvl(e)] < RANK[_lvl(cur)]:
            r.add("PROFILE_REDEFINED", src, f"{where}: lowers '{k}' from {_lvl(cur)} (by {cur['source']}) to {_lvl(e)}")
    for k, e in (entry.get("fixed") or {}).items():
        cur = fixed_in.get(k)
        if cur and cur.get("value") != e.get("value"):
            r.add("PROFILE_REDEFINED", src,
                  f"{where}: fixes '{k}' to {e.get('value')!r}, fixed to {cur.get('value')!r} by {cur['source']}")
        elif cur and RANK[_lvl(e)] < RANK[_lvl(cur)]:
            r.add("PROFILE_REDEFINED", src, f"{where}: lowers fixed '{k}' from {_lvl(cur)} (by {cur['source']})")
    for k, e in (entry.get("forbidden") or {}).items():
        cur = forb_in.get(k)
        if cur and RANK[_lvl(e)] < RANK[_lvl(cur)]:
            r.add("PROFILE_REDEFINED", src, f"{where}: lowers forbidden '{k}' from {_lvl(cur)} (by {cur['source']})")
    for fid, new in (entry.get("fields") or {}).items():
        if fid in fields_in:
            r.add("PROFILE_REDEFINED", src, f"{where}: declares field '{fid}' again, declared by {fields_in[fid]['source']}"
                                            f"{_field_change(fields_in[fid], new or {})} (a field changes only through a "
                                            "local type, and never its type, values or level)")
        else:
            r.add("PROFILE_INVALID", src, f"{where}: adds field '{fid}'; a field is added only by a local type that extends")


def _field_change(old: dict, new: dict) -> str:
    """What a re-declared field changes: its type, the values it drops, its level."""
    parts = []
    if new.get("type") and new["type"] != old.get("type"):
        parts.append(f"changes its type from {old.get('type')} to {new['type']}")
    if "values" in new:
        gone = [str(v["value"]) for v in old.get("values") or [] if v["value"] not in (new["values"] or [])]
        if gone:
            parts.append(f"removes value(s) {', '.join(gone)}")
    if "keys" in new and new["keys"] != old.get("keys"):
        parts.append("changes its keys")
    if new.get("level") in RANK and RANK[new["level"]] < RANK[old.get("level", "error")]:
        parts.append(f"lowers its level from {old.get('level', 'error')} to {new['level']}")
    return (": " + "; ".join(parts)) if parts else ""


def _resolved_side(r: Resolved, side: dict) -> tuple[dict, str | None]:
    """The `from` or `to` of a value alias read through the field and type aliases of every layer (SDR-0027): a
    local field name as the declared field, a local type name under the type key as the declared type; and what is
    wrong when two of its keys name one field with different values."""
    out: dict = {}
    written: dict = {}
    for k, v in side.items():
        key = r.aliases["fields"][k]["to"] if k in r.aliases["fields"] else k
        if key == "type":
            v = canonical_type(r, v)
        if key in out and not _same(out[key], v):
            return out, f"'{written[key]}: {side[written[key]]}' and '{k}: {side[k]}' both name {key}, with different values"
        out[key], written[key] = v, k
    return out, None


def _add_value_aliases(r: Resolved, value_aliases: list[tuple[dict, str]]) -> None:
    """Add the value aliases of every layer, once the field and type aliases of all are known, with `from` and `to`
    resolved (_resolved_side). A side that names one field twice with different values is PROFILE_INVALID; two
    aliases whose resolved `from` is equal are PROFILE_DUPLICATE_ID."""
    seen: dict = {}
    for v, src in value_aliases:
        written = json.dumps(v["from"], sort_keys=True, default=str, ensure_ascii=False)
        (frm, bad_from), (to, bad_to) = _resolved_side(r, v["from"]), _resolved_side(r, v["to"])
        if bad_from or bad_to:
            r.add("PROFILE_INVALID", src, f"value alias {written}: its {'from' if bad_from else 'to'} names "
                  f"{bad_from or bad_to}, so it can never hold")
            continue
        k = json.dumps(frm, sort_keys=True, default=str, ensure_ascii=False)
        if k in seen:
            r.add("PROFILE_DUPLICATE_ID", src, f"value alias {written} declared by {seen[k]} and by {src}"
                  + (f", read as {k}" if k != written else ""))
            continue
        seen[k] = src
        r.aliases["values"].append({**v, "from": frm, "to": to, "source": src})


def _stamp(m: dict | None, src: str) -> dict:
    return {k: {**(v or {}), "source": src} for k, v in (m or {}).items()}


def _merge(r: Resolved, layers: list[Layer]) -> None:
    r.sources = [lay.source for lay in layers]
    # 1. own declarations, layer by layer: types, forbidden, fixed, rules, validators, questions, aliases
    value_aliases: list[tuple[dict, str]] = []
    for lay in layers:
        d, src = lay.data, lay.source
        for tid, t in (d.get("types") or {}).items():
            t = t or {}
            if tid in r.types:
                r.add("PROFILE_DUPLICATE_ID", src, f"type '{tid}' declared by {r.types[tid]['source']} and by {src}")
                continue
            r.types[tid] = {**{k: v for k, v in t.items() if k != "fields"},
                            "fields": _stamp(t.get("fields"), src), "source": src}
        for kid, k in (d.get("kinds") or {}).items():
            k = k or {}
            if kid in r.kinds:
                r.add("PROFILE_DUPLICATE_ID", src, f"kind '{kid}' declared by {r.kinds[kid]['source']} and by {src}")
                continue
            if kid in r.types:
                r.add("PROFILE_DUPLICATE_ID", src, f"kind '{kid}' is named like a type declared by {r.types[kid]['source']}")
                continue
            r.kinds[kid] = {**k, "source": src}
        for key, store in (("forbidden", r.forbidden), ("fixed", r.fixed)):
            for k, e in (d.get(key) or {}).items():
                cur = store.get(k)
                if cur and key == "fixed" and cur.get("value") != e.get("value"):
                    r.add("PROFILE_REDEFINED", src, f"fixes '{k}' to {e.get('value')!r}, fixed to {cur.get('value')!r} by {cur['source']}")
                    continue
                if cur and RANK[_lvl(e)] < RANK[_lvl(cur)]:
                    r.add("PROFILE_REDEFINED", src, f"lowers {key} '{k}' from {_lvl(cur)} (by {cur['source']}) to {_lvl(e)}")
                    continue
                store[k] = {**e, "source": src}
        names = {x["name"]: x["source"] for x in r.rules}
        for rule in d.get("rules") or []:
            if rule["name"] in names:
                r.add("PROFILE_DUPLICATE_ID", src, f"rule '{rule['name']}' declared by {names[rule['name']]} and by {src}")
                continue
            names[rule["name"]] = src
            r.rules.append({**rule, "source": src})
        r.validators += [{**v, "source": src} for v in d.get("validator") or []]
        r.questions += [{**q, "source": src} for q in d.get("questions") or []]
        al = d.get("aliases") or {}
        for kind in ("types", "fields"):
            for name, target in (al.get(kind) or {}).items():
                cur = r.aliases[kind].get(name)
                if cur:
                    r.add("PROFILE_DUPLICATE_ID", src, f"alias '{name}' declared by {cur['source']} and by {src}")
                    continue
                r.aliases[kind][name] = {"to": target, "source": src}
        value_aliases += [(v, src) for v in al.get("values") or []]
    _add_value_aliases(r, value_aliases)
    # the types each one extends; a local type re-declaring an inherited field
    for tid, t in r.types.items():
        ext = t.get("extends")
        if ext and ext not in r.types:
            r.add("PROFILE_INVALID", t["source"], f"type '{tid}' extends '{ext}', which no layer declares")
            continue
        if ext and (ext == tid or tid in ancestors(r, ext)):
            loop = [tid, ext, *ancestors(r, ext)]
            r.add("PROFILE_INVALID", t["source"], f"type '{tid}' extends itself: {' → '.join(loop[:loop.index(tid, 1) + 1])}")
            continue
        inherited = type_in_force(r, ext)["fields"] if ext else {}
        for fid in t["fields"]:
            if fid in inherited:
                r.add("PROFILE_REDEFINED", t["source"],
                      f"type '{tid}' declares field '{fid}' again, inherited from '{inherited[fid]['declared_by']}' "
                      f"({inherited[fid]['source']})")
    _check_prefixes(r)
    _check_kinds(r)
    all_fields = {f: t["source"] for t in r.types.values() for f in t["fields"]}
    for name, a in r.aliases["types"].items():
        if name in r.types:
            r.add("PROFILE_DUPLICATE_ID", a["source"], f"alias '{name}' is named like a type declared by {r.types[name]['source']}")
        if name in r.kinds:
            r.add("PROFILE_DUPLICATE_ID", a["source"], f"alias '{name}' is named like a kind declared by {r.kinds[name]['source']}")
        if a["to"] not in r.types and a["to"] not in r.kinds:
            r.add("PROFILE_INVALID", a["source"], f"alias '{name}' stands for '{a['to']}', which no layer declares")
    for name, a in r.aliases["fields"].items():
        if name in all_fields:
            r.add("PROFILE_DUPLICATE_ID", a["source"], f"alias '{name}' is named like a field declared by {all_fields[name]}")
    # a type alias in a rule's when.type or a validator's types stands for the declared type
    for rule in r.rules:
        if isinstance(rule.get("when"), dict) and "type" in rule["when"]:
            rule["when"] = {**rule["when"], "type": canonical_type(r, rule["when"]["type"])}
    for v in r.validators:
        if v.get("types"):
            v["types"] = [canonical_type(r, t) for t in v["types"]]
    # a question mapped to Type.field with local names stands for the declared type and field
    for q in r.questions:
        if isinstance(q.get("field"), str) and "." in q["field"]:
            t, f = q["field"].split(".", 1)
            f = r.aliases["fields"][f]["to"] if f in r.aliases["fields"] else f
            declared = f"{canonical_type(r, t)}.{f}"
            if declared != q["field"]:
                q["field_as_written"], q["field"] = q["field"], declared
    # 2. families, then 3. by_type: §4.1 merges each layer's families before its by_type, so a by_type entry is
    # narrower than the families of its own and earlier layers, and a family narrower than the by_type of earlier
    # layers. What is in force combines levels by the highest either way; the order decides what a loosening is.
    order = {lay.source: i for i, lay in enumerate(layers)}
    bts = [(order[lay.source], lay.source, canonical_type(r, tid), tid, e or {})
           for lay in layers for tid, e in (lay.data.get("by_type") or {}).items()]
    _merge_families(r, layers, order, bts)
    _merge_by_type(r, order, bts)


def kind_ancestors(r: Resolved, k: str) -> list[str]:
    """The kinds k extends, nearest first; stops at an undeclared kind or a loop."""
    out, cur = [], r.kinds.get(k, {}).get("extends")
    while cur and cur in r.kinds and cur not in out and cur != k:
        out.append(cur)
        cur = r.kinds[cur].get("extends")
    return out


def canonical_kind(r: Resolved | None, k) -> str | None:
    """The declared id of a kind written by its id or a type alias that stands for it; None when no kind matches."""
    if r is None or not isinstance(k, str):
        return None
    if k in r.kinds:
        return k
    a = r.aliases["types"].get(k)
    return a["to"] if a and a["to"] in r.kinds else None


def kind_in_force(r: Resolved, k: str) -> dict:
    """What a kind puts in force: its directory (its own; a kind without one is abstract), its states (open, the
    states it and the kinds it extends add, in order, closed) and the kinds it holds (its own and inherited)."""
    chain = [*reversed(kind_ancestors(r, k)), k]
    added, holds = [], []
    for c in chain:
        for st in r.kinds[c].get("states") or []:
            if st not in added:
                added.append(st)
        for h in r.kinds[c].get("holds") or []:
            if h not in holds:
                holds.append(h)
    return {"kind": k, "directory": r.kinds[k].get("directory"), "description": r.kinds[k].get("description"),
            "extends": r.kinds[k].get("extends"), "states": [BASE_STATES[0], *added, BASE_STATES[1]], "holds": holds,
            "source": r.kinds[k]["source"]}


def operational_kinds(r: Resolved) -> list[str]:
    """The kinds that may have instances: those with a directory, in declaration order."""
    return [k for k in r.kinds if r.kinds[k].get("directory")]


def _check_kinds(r: Resolved) -> None:
    """Each kind extends a declared kind, without a loop, ends at Operational Bundle, holds declared kinds, and no two
    kinds share a directory (PROFILE_INVALID)."""
    dirs: dict = {}
    for kid, k in r.kinds.items():
        ext = k.get("extends")
        if kid == OPERATIONAL:
            continue
        if not ext:
            r.add("PROFILE_INVALID", k["source"], f"kind '{kid}' must extend '{OPERATIONAL}' or another kind")
            continue
        if ext not in r.kinds:
            r.add("PROFILE_INVALID", k["source"], f"kind '{kid}' extends '{ext}', which no layer declares")
            continue
        if ext == kid or kid in kind_ancestors(r, ext):
            r.add("PROFILE_INVALID", k["source"], f"kind '{kid}' extends itself")
            continue
        for h in k.get("holds") or []:
            ch = canonical_kind(r, h)
            if ch is None:
                r.add("PROFILE_INVALID", k["source"], f"kind '{kid}' holds '{h}', which no layer declares as a kind")
            elif not r.kinds[ch].get("directory"):
                r.add("PROFILE_INVALID", k["source"], f"kind '{kid}' holds '{h}', an abstract kind (no directory), "
                      "which has no instances")
        d = k.get("directory")
        if d:
            if d in dirs:
                r.add("PROFILE_INVALID", k["source"], f"kinds '{dirs[d]}' and '{kid}' share the directory {d}")
            else:
                dirs[d] = kid


def _reach(r: Resolved, t: str) -> list[str]:
    """t, the types it extends and the local types that extend it: the types a by_type entry for t shares concepts with."""
    return [t, *ancestors(r, t), *_subtypes(r, t)]


def _covers(r: Resolved, fam_types: list | None, t: str) -> bool:
    """A family covers t when it names no type, t or a type t extends."""
    return not fam_types or any(x in fam_types for x in (t, *ancestors(r, t)))


def _named(m: dict, name: str) -> dict:
    """Requirements, fixed or forbidden keys whose source names the entry that declared them, for a finding."""
    return {k: {**e, "source": f"{name} ({e['source']})"} for k, e in m.items()}


def _merge_families(r: Resolved, layers: list[Layer], order: dict, bts: list) -> None:
    """Families, enclosing before nested (then layer order). A family is narrower than the types it covers (all of
    them when it names none), an enclosing family and the by_type entries of earlier layers, so it never loosens
    what they require; a by_type entry of its own or a later layer comes after it."""
    fams: list[tuple[str, str, dict]] = []
    declared: dict = {}
    for lay in layers:
        for dr, f in (lay.data.get("families") or {}).items():
            if dr in declared:
                r.add("PROFILE_DUPLICATE_ID", lay.source, f"family '{dr}' declared by {declared[dr]} and by {lay.source}")
                continue
            declared[dr] = lay.source
            f = dict(f or {})
            if f.get("types"):  # a type alias in a family's types stands for the declared type
                f["types"] = [canonical_type(r, t) for t in f["types"]]
            fams.append((lay.source, dr, f))
    fams.sort(key=lambda x: x[1].count("/"))
    for src, dr, f in fams:
        req_in: dict = {}
        fixed_in, forb_in = {k: dict(v) for k, v in r.fixed.items()}, {k: dict(v) for k, v in r.forbidden.items()}
        for x in r.families.values():
            if dr.startswith(x["dir"]):
                _raise_into(req_in, x["required"])
                _raise_into(fixed_in, x["fixed"])
                _raise_into(forb_in, x["forbidden"])
        covered = [t for t in r.types if _covers(r, f.get("types"), t)]
        fields_in: dict = {}
        for t in covered:
            ti = type_in_force(r, t)  # by_type is not merged yet: the types and their fields only
            fields_in.update({k: v for k, v in ti["fields"].items() if k not in fields_in})
            _raise_into(req_in, ti["required"])
            _raise_into(fixed_in, ti["fixed"])
            _raise_into(forb_in, ti["forbidden"])
        reach = {a for t in covered for a in (t, *ancestors(r, t))}
        for li, bsrc, tid, written, e in bts:
            if li < order[src] and tid in reach:
                name = f"by_type.{written}"
                _raise_into(req_in, _named({k: {**q, "source": bsrc} for k, q in _req_map(e.get("required")).items()
                                            if not q.get("optional")}, name))
                _raise_into(fixed_in, _named(_stamp(e.get("fixed"), bsrc), name))
                _raise_into(forb_in, _named(_stamp(e.get("forbidden"), bsrc), name))
        _check_lowering(r, f"family {dr}", src, f, req_in, fixed_in, forb_in, fields_in)
        r.families[dr] = {"dir": dr, "types": f.get("types"),
                          "required": {k: {**e, "source": src} for k, e in _req_map(f.get("required")).items()
                                       if not e.get("optional")},
                          "fixed": _stamp(f.get("fixed"), src), "forbidden": _stamp(f.get("forbidden"), src),
                          "source": src}


def _join(r: Resolved, src: str, tid: str, parts: list[tuple[str, dict]]) -> dict:
    """The by_type entries one layer writes for one type, under its declared name and under aliases of it, as one
    entry. They are one declaration, so they agree: a key one part sets at another level than another part, makes
    optional where another requires it, or fixes to another value, is PROFILE_REDEFINED, whichever part is lower."""
    out: dict = {"required": {}, "fixed": {}, "forbidden": {}, "values": {}}
    seen: dict = {}
    for written, e in parts:
        for kind, m in (("required", _req_map(e.get("required"))), ("fixed", e.get("fixed") or {}),
                        ("forbidden", e.get("forbidden") or {})):
            for k, q in m.items():
                q = q or {}
                prev = seen.get((kind, k))
                if prev is None:
                    seen[(kind, k)] = (written, q)
                    out[kind][k] = (False if q.get("optional") else {x: v for x, v in q.items() if x in ("level", "code")}) \
                        if kind == "required" else q
                elif (prev[1].get("optional"), _lvl(prev[1]), prev[1].get("value")) != \
                        (q.get("optional"), _lvl(q), q.get("value")):
                    r.add("PROFILE_REDEFINED", src, f"by_type.{prev[0]} and by_type.{written} name the same type "
                                                    f"'{tid}' and disagree on {kind} '{k}'")
        for fid, vs in (e.get("values") or {}).items():
            have = out["values"].setdefault(fid, [])
            have += [v for v in vs or [] if v not in have]
        if e.get("fields"):
            out.setdefault("fields", {}).update({k: v for k, v in e["fields"].items() if k not in out.get("fields", {})})
    return out


def _merge_by_type(r: Resolved, order: dict, bts: list) -> None:
    """by_type, a type before its subtypes (then layer order), so the order of declaration does not matter. A key
    that is an alias stands for the declared type, and the entries one layer writes for one type are joined into
    one. An entry never loosens what the types, a supertype's or an earlier layer's by_type, or a family of its own
    or an earlier layer that covers the type or a local type that extends it, requires."""
    groups: dict = {}
    for li, src, tid, written, e in bts:
        groups.setdefault((li, src, tid), []).append((written, e))
    entries = []
    for (li, src, tid), parts in groups.items():
        parts.sort(key=lambda p: p[0] != tid)  # the declared name first, then its aliases
        e = parts[0][1] if len(parts) == 1 else _join(r, src, tid, parts)
        entries.append((li, src, tid, " / ".join(w for w, _ in parts), e))
    entries.sort(key=lambda x: (len(ancestors(r, x[2])), x[0]))
    for li, src, tid, written, e in entries:
        cur = type_in_force(r, tid)
        where = f"by_type.{written}"
        req_in, fixed_in, forb_in = cur["required"], cur["fixed"], cur["forbidden"]
        reach = _reach(r, tid)
        for x in r.families.values():
            if order[x["source"]] <= li and any(_covers(r, x["types"], t) for t in reach):
                name = f"family {x['dir']}"
                _raise_into(req_in, _named(x["required"], name))
                _raise_into(fixed_in, _named(x["fixed"], name))
                _raise_into(forb_in, _named(x["forbidden"], name))
        _check_lowering(r, where, src, e, req_in, fixed_in, forb_in, cur["fields"])
        for fid in (e.get("values") or {}):
            fd = cur["fields"].get(fid)
            if fd is None:
                r.add("PROFILE_INVALID", src, f"{where}.values: '{tid}' has no field '{fid}'")
            elif fd.get("type") != "enum":
                r.add("PROFILE_REDEFINED", src,
                      f"{where}.values: '{fid}' is a {fd.get('type')} ({fd['source']}); values turn it into an enum")
        slot = r.by_type.setdefault(tid, {"required": {}, "fixed": {}, "forbidden": {}, "values": {}})
        _raise_into(slot["required"], {k: {**q, "source": src} for k, q in _req_map(e.get("required")).items()
                                       if not q.get("optional")})
        _raise_into(slot["fixed"], _stamp(e.get("fixed"), src))
        _raise_into(slot["forbidden"], _stamp(e.get("forbidden"), src))
        for fid, vals in (e.get("values") or {}).items():
            fd = cur["fields"].get(fid)
            if fd is not None and fd.get("type") == "enum":
                slot["values"].setdefault(fid, [])
                slot["values"][fid] += [{"value": v, "source": src} for v in vals]


# --------------------------------------------------------------------------
# Placement (§4.1 Where a Domain Profile applies): PROFILE_MISPLACED and the 2.0 notice
# --------------------------------------------------------------------------
def misplaced(docs: list[Doc], r: Resolved) -> list[dict]:
    """In a 3.0 bundle: a concept of type Domain Profile other than base/profile.md and the profiles extends reads."""
    out = []
    for d in docs:
        if d.is_reserved or not d.frontmatter or d.frontmatter.get("type") != DOMAIN_PROFILE:
            continue
        if d.rel == OWN_REL or d.rel in r.extended:
            continue
        out.append({"level": "ERROR", "code": "PROFILE_MISPLACED", "path": d.rel,
                    "message": f"a {DOMAIN_PROFILE} lives only at base/profile.md and in the profiles it reaches "
                               "through extends by bundle paths"})
    return out


def ignored_in_20(docs: list[Doc]) -> list[str]:
    """In a 2.0 bundle: the profile.md files and Domain Profile concepts that are ignored."""
    return [d.rel for d in docs if not d.is_reserved and
            (d.path.name == "profile.md" or (d.frontmatter or {}).get("type") == DOMAIN_PROFILE)]


# --------------------------------------------------------------------------
# What is in force at a path (okf_lint --profiles)
# --------------------------------------------------------------------------
def bundle_path(bundle: Path, arg: str | None) -> str:
    """A bundle path (/base/x/) from a bundle path or a filesystem path inside the bundle."""
    if not arg or arg == "/":
        return "/"
    p = Path(arg)
    cand = p if p.is_absolute() else Path.cwd() / p
    try:
        rel = cand.resolve().relative_to(bundle.resolve()).as_posix()
    except ValueError:  # not a filesystem path inside the bundle: a bundle path
        rel = arg.strip("/")
    if rel in ("", "."):
        return "/"
    return "/" + rel + ("" if rel.endswith(".md") else "/")


def families_at(r: Resolved, path: str) -> list[dict]:
    """The families that cover a bundle path (/base/x/ or /base/x/c.md), enclosing first."""
    d = path if path.endswith("/") else posixpath.dirname(path) + "/"
    return sorted((f for f in r.families.values() if d.startswith(f["dir"])), key=lambda f: f["dir"].count("/"))


def concept_force(r: Resolved, t: str, path: str) -> dict:
    """What is in force for a concept of type t at a bundle path (§7 rule 15): type_in_force for its type,
    raised by every family that covers its directory, enclosing first; "families" lists those families.
    A type no layer declares gets only the fixed and forbidden keys (§4.1 What lint checks)."""
    fams = families_at(r, path)
    fi = type_in_force(r, t)
    if t not in r.types:
        fi["fields"], fi["required"] = {}, {}
    for f in fams:
        keys = ("required", "fixed", "forbidden") if t in r.types else ("fixed", "forbidden")
        for key in keys:
            _raise_into(fi[key], f[key])
    fi["families"] = fams
    return fi


def canonical_type(r: Resolved | None, t: Any) -> Any:
    """The type a local type name stands for (aliases.types), or t itself."""
    if r is not None and isinstance(t, str) and t in r.aliases["types"]:
        return r.aliases["types"][t]["to"]
    return t


def _same(a: Any, b: Any) -> bool:
    return a == b or str(a) == str(b)


def resolve_aliases(r: Resolved, fm: dict) -> dict:
    """The frontmatter as the profile reads it (§4.1 What lint checks), in this order: a local field name becomes
    the declared field, then a local type name becomes the type it stands for, then a value alias whose `from`
    holds in full is replaced by its `to`. So a type written under a local name of the type key is resolved too,
    and a value alias, its `from` and `to` resolved at load (SDR-0027), is matched against the declared names. The
    alias removes each key of its `from` but the type, which it removes only when its `to` gives one. A key the
    concept also carries under its declared name keeps the concept's own value."""
    out = dict(fm)
    for name, a in r.aliases["fields"].items():
        if name in out:
            out.setdefault(a["to"], out.pop(name))
    if "type" in out:
        out["type"] = canonical_type(r, out["type"])
    for va in r.aliases["values"]:
        if all(k in out and _same(out[k], v) for k, v in va["from"].items()):
            for k in va["from"]:
                if k != "type" or "type" in va["to"]:
                    out.pop(k)
            for k, v in va["to"].items():
                out.setdefault(k, v)
    return out


def concept_type(r: Resolved | None, fm: Any) -> Any:
    """The type of a concept as the profile reads it: the `type` of its frontmatter with every alias resolved
    (resolve_aliases), so a type written under a local name of the type key, under a local type name or given by a
    value alias is the declared one. With no profile, the type as written; None when the frontmatter is no mapping
    or has no type. It never walks `extends`: a type that extends another stays itself."""
    if not isinstance(fm, dict):
        return None
    return (resolve_aliases(r, fm) if r is not None else fm).get("type")


def alias_keys(r: Resolved) -> set:
    """The local names aliases give to keys: field aliases and the keys of each value alias's `from`."""
    return set(r.aliases["fields"]) | {k for va in r.aliases["values"] for k in va["from"]}


def in_force(r: Resolved, path: str = "/") -> dict:
    """Types allowed at a bundle path, each one's fields and requirements, rules, aliases and questions, with sources.
    Questions are not scoped to a path: every question of every layer is in force, in merge order."""
    fams = families_at(r, path)
    allowed = list(r.types)
    for f in fams:
        if f["types"]:
            ok = set()
            for t in f["types"]:
                ok |= {t, *_subtypes(r, t)}
            allowed = [t for t in allowed if t in ok]
    types = {}
    for t in allowed:
        fi = type_in_force(r, t)
        for f in fams:
            for key in ("required", "fixed", "forbidden"):
                _raise_into(fi[key], f[key])
        types[t] = {"source": r.types[t]["source"], "extends": r.types[t].get("extends"),
                    "prefix": prefix_in_force(r, t), "directory": directory_in_force(r, t), **fi}
    return {"path": path, "sources": r.sources, "families": [{"dir": f["dir"], "types": f["types"], "source": f["source"]}
                                                             for f in fams],
            "types_allowed": allowed, "types": types,
            "kinds": {k: kind_in_force(r, k) for k in r.kinds if k == OPERATIONAL or k in _well_formed_kinds(r)},
            "rules": r.rules, "aliases": r.aliases, "validators": r.validators, "questions": r.questions,
            "findings": r.findings}


def _well_formed_kinds(r: Resolved) -> list[str]:
    return [k for k in r.kinds if k == OPERATIONAL or OPERATIONAL in kind_ancestors(r, k)]


def format_in_force(info: dict) -> str:
    lines = [f"Domain Profile in force at {info['path']}", f"sources: {', '.join(info['sources'])}"]
    for f in info["families"]:
        lines.append(f"family {f['dir']}: types {', '.join(f['types']) if f['types'] else 'any'}  [{f['source']}]")
    lines.append(f"types allowed: {', '.join(info['types_allowed'])}")
    for t, ti in info["types"].items():
        ext = f" extends {ti['extends']}" if ti.get("extends") else ""
        lines.append(f"type {t}{ext}  [{ti['source']}]")
        for fid, fd in ti["fields"].items():
            kind = fd.get("type", "?") + (f" of {fd['of']}" if fd.get("of") else "")
            if isinstance(fd.get("keys"), dict):
                kind += " {" + ", ".join(f"{k}: {(kd or {}).get('type', '?')}" + (" (required)" if (kd or {}).get("required")
                                                                                   else "")
                                         for k, kd in fd["keys"].items()) + "}"
            if fd.get("values"):
                kind += " [" + ", ".join(f"{v['value']}" + ("" if v["source"] == fd["source"] else f" ({v['source']})")
                                         for v in fd["values"]) + "]"
            lines.append(f"  field {fid}: {kind}, level {fd.get('level', 'error')}  [{fd['source']}]")
        for k, e in ti["required"].items():
            code = f", code {e['code']}" if e.get("code") else ""
            lines.append(f"  required {k} ({_lvl(e)}{code})  [{e['source']}]")
        for k, e in ti["fixed"].items():
            lines.append(f"  fixed {k} = {e.get('value')!r} ({_lvl(e)})  [{e['source']}]")
        for k, e in ti["forbidden"].items():
            lines.append(f"  forbidden {k} ({_lvl(e)})  [{e['source']}]")
    for k, ki in (info.get("kinds") or {}).items():
        ext = f" extends {ki['extends']}" if ki.get("extends") else ""
        where = f" in {ki['directory']}" if ki.get("directory") else " (abstract)"
        held = f", holds {', '.join(ki['holds'])}" if ki["holds"] else ""
        lines.append(f"kind {k}{ext}{where}: states {' → '.join(ki['states'])}{held}  [{ki['source']}]")
    for rule in info["rules"]:
        lines.append(f"rule {rule['name']}: when {rule['when']} require {rule['require']} ({_lvl(rule)})  [{rule['source']}]")
    for kind in ("types", "fields"):
        for name, a in info["aliases"][kind].items():
            lines.append(f"alias ({kind[:-1]}) {name} → {a['to']}  [{a['source']}]")
    for a in info["aliases"]["values"]:
        lines.append(f"alias (value) {a['from']} → {a['to']}  [{a['source']}]")
    for q in info["questions"]:
        target = f"field {q['field']}" if "field" in q else f"concept {q['concept']}"
        if q.get("field_as_written"):
            target += f" (written {q['field_as_written']})"
        lines.append(f"question {q['question']} → {target}  [{q['source']}]")
    for v in info["validators"]:
        lines.append(f"validator {v['name']}: {v['command']} (not run here)  [{v['source']}]")
    for f in info["findings"]:
        lines.append(f"{f['level']:5} {f['code']:22} {f['path']}: {f['message']}")
    for n in info.get("notices") or []:
        lines.append(f"NOTICE {n}")
    return "\n".join(lines)


# --------------------------------------------------------------------------
# The built-in profile against the standard's §4 table (build/checks.py builtin-profile)
# --------------------------------------------------------------------------
def _section_4_rows(standard_text: str) -> list[list[str]]:
    m = re.search(r"^## 4\. .*?$(.*?)^### 4\.1 ", standard_text, re.M | re.S)
    rows, body = [], False
    for line in (m.group(1) if m else "").splitlines():
        if line.startswith("|---"):
            body = True
        elif body and line.startswith("| `"):
            rows.append([c.strip() for c in line.strip().strip("|").split("|")])
    return rows


def _extra_fields(description: str) -> list[str]:
    """The field names after 'Extra fields:' or 'Requires', outside parentheses, up to the next 'Body:'."""
    flat, depth = "", 0
    for ch in description:
        depth += ch == "("
        if depth == 0:
            flat += ch
        depth -= ch == ")" and depth > 0
    out = []
    for m in re.finditer(r"(?:Extra fields:|Requires)(.*?)(?:Body:|$)", flat):
        out += re.findall(r"`([a-z][a-z0-9_]*)`", m.group(1))
    return out


def standard_types(standard_text: str) -> dict:
    """type → { directory, fields, prefix } from the §4 table: shared rows split, root as /, a file or — as no
    directory, the prefix from 'Prefix `XXX`.' or None."""
    out = {}
    for row in _section_4_rows(standard_text):
        names = re.findall(r"`([^`]+)`", row[0])
        cell = row[1]
        path = re.fullmatch(r"`([^`]+/)`(?:\s*\(.*\))?", cell)
        directory = "/" if cell.startswith("root") else ("/" + path.group(1) if path else None)
        prefix = re.search(r"\bPrefix `([A-Z]{2,5})`", row[2])
        for n in names:
            out[n] = {"directory": directory, "fields": sorted(_extra_fields(row[2])),
                      "prefix": prefix.group(1) if prefix else None}
    return out


def check_builtin(standard: Path, builtin: Path | None = None) -> list[str]:
    """Every §4 type has an entry in the built-in profile, with its usual directory, extra fields and prefix, and no
    other."""
    text = builtin_text(builtin)
    fm, err = _fm_of(text) if text is not None else (None, "the built-in profile cannot be read")
    if fm is None:
        return [err]
    want = standard_types(standard.read_text(encoding="utf-8"))
    have = fm.get("types") or {}
    problems = [f"§4 type '{t}' has no entry in the built-in profile" for t in want if t not in have]
    problems += [f"built-in type '{t}' is not in the §4 table" for t in have if t not in want]
    for t in (x for x in want if x in have):
        d = have[t] or {}
        if d.get("directory") != want[t]["directory"]:
            problems.append(f"{t}: directory {d.get('directory')!r}, §4 says {want[t]['directory']!r}")
        if d.get("prefix") != want[t]["prefix"]:
            problems.append(f"{t}: prefix {d.get('prefix')!r}, §4 says {want[t]['prefix']!r}")
        fields = sorted((d.get("fields") or {}))
        if fields != want[t]["fields"]:
            problems.append(f"{t}: fields {', '.join(fields) or '-'}, §4 names {', '.join(want[t]['fields']) or '-'}")
    if not want:
        problems.append(f"{standard}: no §4 type table found")
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bundle", nargs="?", help="path to the bundle (default: search upwards for knowledge/)")
    ap.add_argument("--json", action="store_true", help="JSON output")
    ap.add_argument("--check-builtin", metavar="STANDARD",
                    help="check the built-in Domain Profile against the §4 type table of STANDARD (OKF-STANDARD.md)")
    args = ap.parse_args(argv)
    if args.check_builtin:
        problems = check_builtin(Path(args.check_builtin))
        for p in problems:
            print(f"ERROR {p}")
        if not problems:
            print(f"built-in Domain Profile matches §4 of {args.check_builtin}: "
                  f"{len(standard_types(Path(args.check_builtin).read_text(encoding='utf-8')))} types")
        return 1 if problems else 0
    bundle = Path(args.bundle).resolve() if args.bundle else find_bundle()
    if bundle is None or not bundle.is_dir():
        print("ERROR: bundle not found (knowledge/index.md). Pass its path.", file=sys.stderr)
        return 2
    r = load_profile(bundle)
    info = in_force(r)
    print(json.dumps(info, ensure_ascii=False, indent=2, default=str) if args.json else format_in_force(info))
    return 1 if r.findings else 0


# --------------------------------------------------------------------------
# Tests (uv run --with pytest okf_profile.py --test): one per row of ticket D2
# --------------------------------------------------------------------------
_STAND_IN = """---
type: Domain Profile
title: Built-in Domain Profile (test stand-in)
description: The standard's types, as the test needs them.
types:
  Knowledge Fragment:
    directory: fragments/
    fields:
      occurred_at: { type: date_or_datetime, level: warn, code: BAD_ISO, required: { level: warn, code: FRAGMENT_NO_FIELD } }
      origin: { type: string, required: { level: warn, code: FRAGMENT_NO_FIELD } }
      participants: { type: list, of: actor, level: warn, code: BAD_ACTOR, required: { level: warn, code: FRAGMENT_NO_FIELD } }
      distillation_status: { type: enum, values: [pending, distilled, conflict], code: BAD_DISTILLATION_STATUS, required: { level: warn, code: FRAGMENT_NO_FIELD } }
  Open Question:
    fields:
      owner: { type: actor, level: warn, code: BAD_ACTOR, required: { level: warn, code: QUESTION_NO_FIELD } }
      question_status: { type: enum, values: [open, answered, dropped], code: BAD_QUESTION_STATUS }
  System:
    fields:
      owner: { type: actor, required: true }
  Policy: {}
  Term: {}
  Architecture Decision: {}
  Domain Profile: {}
---

# Why

Test stand-in for the built-in Domain Profile.
"""
_GEN = "generated: { by: okf-builder/test, at: 2026-11-02T12:00:00Z }\n"


def _builtin(tmp_path: Path) -> Path:
    p = tmp_path / "builtin" / "knowledge-3.0.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(_STAND_IN, encoding="utf-8")
    return p


def _bundle(tmp_path: Path, profile: str | None = None, profile_name: str = PROFILE_30, extra: dict | None = None) -> Path:
    """A clean bundle: root index, log, project, base/ with its index, and base/profile.md when given."""
    k = tmp_path / "knowledge"
    (k / "base").mkdir(parents=True)
    base_entries = "* [Profile](profile.md) - The taxonomy.\n" if profile is not None else "_(empty)_\n"
    (k / "index.md").write_text(f'---\nokf_version: "0.2"\nokf_profile: "{profile_name}"\n---\n\n# Project\n\n'
                                "* [P](project.md) - P.\n\n# Subdirectories\n\n* [base](base/index.md) - Base.\n",
                                encoding="utf-8")
    (k / "log.md").write_text("# Bundle history\n\n## 2026-11-02\n* **Creation**: test.\n", encoding="utf-8")
    (k / "project.md").write_text("---\ntype: Project\ntitle: P\ndescription: P.\n" + _GEN + "---\n\nText.\n",
                                  encoding="utf-8")
    (k / "base" / "index.md").write_text("# base\n\n" + base_entries, encoding="utf-8")
    if profile is not None:
        (k / OWN_REL).write_text(_profile_doc(profile), encoding="utf-8")
    for rel, text in (extra or {}).items():
        (k / rel).parent.mkdir(parents=True, exist_ok=True)
        (k / rel).write_text(text, encoding="utf-8")
    return k


def _profile_doc(keys: str, title: str = "Domain Profile") -> str:
    return (f"---\ntype: Domain Profile\ntitle: {title}\ndescription: The taxonomy.\nstatus: draft\n" + keys.rstrip("\n")
            + "\n" + _GEN + "---\n\n# What this bundle holds\n\nText.\n")


def _codes(r: Resolved) -> list[str]:
    return sorted(f["code"] for f in r.findings)


def _one(r: Resolved, code: str) -> dict:
    found = [f for f in r.findings if f["code"] == code]
    assert len(found) == 1 and len(r.findings) == 1, r.findings
    return found[0]


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com",
                           "-c", "commit.gpgsign=false", *args], capture_output=True, text=True, check=True).stdout.strip()


def test_builtin_layer_from_file_or_names_of_section_4(tmp_path):
    r = load_profile(_bundle(tmp_path), builtin=_builtin(tmp_path))
    assert r.builtin_file and r.sources == ["built-in"] and r.findings == []
    assert type_in_force(r, "Knowledge Fragment")["fields"]["distillation_status"]["code"] == "BAD_DISTILLATION_STATUS"
    r = load_profile(_bundle(tmp_path / "b"), builtin=tmp_path / "missing.md")
    assert not r.builtin_file and r.findings == [] and set(STANDARD_TYPE_NAMES) == set(r.types)


def _standard() -> Path:
    return Path(__file__).resolve().parent.parent / "references" / "OKF-STANDARD.md"


def test_the_shipped_builtin_profile_loads_and_matches_section_4():
    import pytest

    if not BUILTIN_PATH.is_file() or not _standard().is_file():
        pytest.skip("okf-standard's profiles/ or references/ not beside this script")
    r = load_profile(Path("/nonexistent"), read_own=False)
    assert r.builtin_file and r.findings == [] and set(r.types) == set(STANDARD_TYPE_NAMES)
    assert check_builtin(_standard()) == []
    fragment = type_in_force(r, "Knowledge Fragment")
    assert {k: (e["level"], e["code"]) for k, e in fragment["required"].items()} == {
        k: ("warn", "FRAGMENT_NO_FIELD") for k in ("occurred_at", "origin", "participants", "distillation_status")}
    assert [x["code"] for x in r.rules] == ["QUESTION_NO_ANSWER", "QUESTION_NO_CARRIED_TO"]


def _on_the_shipped_builtin(tmp_path: Path, own: str | None = None) -> Resolved:
    import pytest

    if builtin_text() is None:
        pytest.skip("no built-in profile beside this script nor inlined in it")
    return load_profile(_bundle(tmp_path, own))


def _invalid(r: Resolved) -> list[str]:
    assert _codes(r) == ["PROFILE_INVALID"] * len(r.findings), r.findings
    return [f["message"] for f in r.findings]


def _decision_type(r: Resolved, t: str) -> tuple:
    return (r.types[t].get("extends"), sorted(r.types[t]["fields"]), sorted(type_in_force(r, t)["fields"]),
            r.types[t].get("directory"), prefix_in_force(r, t))


_SDR = ("types:\n  Standard Decision: { extends: Decision, description: d, directory: /base/decisions/standard/, "
        "prefix: SDR }\n")


def test_the_shipped_builtin_profile_declares_decision_and_the_architecture_decision_that_extends_it(tmp_path):
    r = _on_the_shipped_builtin(tmp_path)
    shared = ["decision_id", "decision_status", "formerly", "superseded_by", "supersedes"]
    assert r.findings == []
    assert _decision_type(r, "Decision") == (None, shared, shared, "/base/decisions/", "DEC")
    assert _decision_type(r, "Architecture Decision") == ("Decision", ["adr_id"], ["adr_id", *shared],
                                                          "/base/decisions/architecture/", "ADR")


def test_a_local_decision_type_declares_its_prefix(tmp_path):
    r = _on_the_shipped_builtin(tmp_path, _SDR)
    assert r.findings == []
    assert r.types["Standard Decision"]["prefix"] == "SDR" and prefix_in_force(r, "Standard Decision") == "SDR"


def test_a_decision_type_without_a_prefix_takes_the_one_of_the_type_it_extends(tmp_path):
    r = _on_the_shipped_builtin(tmp_path, _SDR.replace(", prefix: SDR", ""))
    assert r.findings == []
    assert "prefix" not in r.types["Standard Decision"] and prefix_in_force(r, "Standard Decision") == "DEC"


def test_a_type_that_extends_architecture_decision_takes_the_adr_prefix(tmp_path):
    r = _on_the_shipped_builtin(tmp_path, "types:\n  Product ADR: { extends: Architecture Decision, description: d }\n")
    assert r.findings == []
    assert prefix_in_force(r, "Product ADR") == "ADR" and prefix_in_force(r, "Term") is None


_PRODUCT_ADR = "  Product ADR: { extends: Architecture Decision, description: d }\n"


def test_a_type_that_declares_a_directory_has_it_in_force(tmp_path):
    r = _on_the_shipped_builtin(tmp_path, _SDR)
    assert r.findings == []
    assert {t: directory_in_force(r, t) for t in ("Decision", "Architecture Decision", "Standard Decision", "Term")} == {
        "Decision": "/base/decisions/", "Architecture Decision": "/base/decisions/architecture/",
        "Standard Decision": "/base/decisions/standard/", "Term": "/base/domain/"}


def test_a_type_without_a_directory_takes_the_one_of_the_nearest_type_it_extends_that_declares_one(tmp_path):
    own = ("types:\n" + _PRODUCT_ADR + "  Product Rule: { extends: Product ADR, description: d }\n"
           "  Team Decision: { extends: Decision, description: d, prefix: TD }\n"
           "  Client Meeting: { extends: Knowledge Fragment, description: d }\n")
    r = _on_the_shipped_builtin(tmp_path, own)
    assert r.findings == []
    assert {t: (r.types[t].get("directory"), directory_in_force(r, t)) for t in r.types if t not in STANDARD_TYPE_NAMES} == {
        "Product ADR": (None, "/base/decisions/architecture/"), "Product Rule": (None, "/base/decisions/architecture/"),
        "Team Decision": (None, "/base/decisions/"), "Client Meeting": (None, "/fragments/")}


def test_a_type_with_no_directory_in_the_types_it_extends_has_none_in_force(tmp_path):
    own = "types:\n  Note: { description: d }\n  Side Note: { extends: Note, description: d }\n"
    r = _on_the_shipped_builtin(tmp_path, own)
    assert r.findings == []
    assert {t: directory_in_force(r, t) for t in ("Log", "Domain Profile", "Note", "Side Note", "No Such Type")} == {
        "Log": None, "Domain Profile": None, "Note": None, "Side Note": None, "No Such Type": None}


def test_a_prefix_that_is_not_2_to_5_capital_letters_is_invalid(tmp_path):
    bad = ("sdr", "S", "SDRXYZ", "12")  # 12 is read as a YAML integer
    found = {b: _invalid(_on_the_shipped_builtin(tmp_path / b, _SDR.replace("prefix: SDR", f"prefix: {b}"))) for b in bad}
    assert found == {b: ["types.Standard Decision.prefix: 2 to 5 capital letters (SDR)"] for b in bad}


def test_a_prefix_yaml_reads_as_a_boolean_is_named_as_one(tmp_path):
    found = {b: _invalid(_on_the_shipped_builtin(tmp_path / b, _SDR.replace("prefix: SDR", f"prefix: {b}")))
             for b in ("NO", "ON", "YES", "OFF")}
    assert found == {"NO": [_BOOL_PREFIX.format("NO, OFF or FALSE")], "OFF": [_BOOL_PREFIX.format("NO, OFF or FALSE")],
                     "ON": [_BOOL_PREFIX.format("YES, ON or TRUE")], "YES": [_BOOL_PREFIX.format("YES, ON or TRUE")]}
    assert _on_the_shipped_builtin(tmp_path / "q", _SDR.replace("prefix: SDR", 'prefix: "NO"')).findings == []


_BOOL_PREFIX = 'types.Standard Decision.prefix: YAML reads {} as a boolean; write the prefix in quotes (prefix: "NO")'


def test_two_types_that_share_a_prefix_are_named_in_the_order_they_are_declared(tmp_path):
    own = ("types:\n  Zeta: { extends: Decision, description: d, prefix: ZZ }\n"
           "  Alpha: { extends: Decision, description: d, prefix: ZZ }\n")
    assert _invalid(_on_the_shipped_builtin(tmp_path, own)) == ["types 'Zeta' and 'Alpha' share the prefix ZZ"]


def test_a_local_type_named_decision_or_redeclaring_a_decision_field_breaks_a_profile_that_passed(tmp_path):
    """The two breaking cases of okf-056.1: Decision is now a built-in type, and its fields are inherited."""
    named = _on_the_shipped_builtin(tmp_path / "named", "types:\n  Decision: { description: Our decisions }\n")
    assert _codes(named) == ["PROFILE_DUPLICATE_ID"]
    for field in ("decision_id", "formerly"):
        own = (f"types:\n  Product ADR:\n    extends: Architecture Decision\n    description: d\n"
               f"    fields: {{ {field}: {{ type: string }} }}\n")
        r = _on_the_shipped_builtin(tmp_path / field, own)
        assert _codes(r) == ["PROFILE_REDEFINED"] and field in r.findings[0]["message"], r.findings


def test_two_types_that_declare_the_same_prefix_are_invalid_naming_both(tmp_path):
    own = {"SDR": ("types:\n  A: { extends: Decision, description: d, prefix: SDR }\n"
                   "  B: { extends: Decision, description: d, prefix: SDR }\n"),
           "ADR": "types:\n  X: { extends: Decision, description: d, prefix: ADR }\n",
           "DEC": "types:\n  X: { extends: Decision, description: d, prefix: DEC }\n"}
    found = {p: _invalid(_on_the_shipped_builtin(tmp_path / p, text)) for p, text in own.items()}
    assert found == {"SDR": ["types 'A' and 'B' share the prefix SDR"],
                     "ADR": ["types 'Architecture Decision' and 'X' share the prefix ADR"],
                     "DEC": ["types 'Decision' and 'X' share the prefix DEC"]}


def test_a_prefix_on_a_type_that_is_not_a_decision_is_invalid(tmp_path):
    own = "types:\n  Client Meeting: { extends: Knowledge Fragment, description: d, prefix: CM }\n"
    assert _invalid(_on_the_shipped_builtin(tmp_path, own)) == [
        "type 'Client Meeting' declares a prefix but is not a Decision"]


def test_a_type_that_extends_architecture_decision_and_restates_adr_shares_the_prefix(tmp_path):
    own = "types:\n  X: { extends: Architecture Decision, description: d, prefix: ADR }\n"
    assert _invalid(_on_the_shipped_builtin(tmp_path, own)) == [
        "types 'Architecture Decision' and 'X' share the prefix ADR"]


def test_a_prefix_on_a_type_that_is_not_a_decision_is_never_reported_as_shared(tmp_path):
    own = {"taken": "types:\n  M: { extends: Term, description: d, prefix: ADR }\n",
           "first": ("types:\n  M: { extends: Term, description: d, prefix: SDR }\n"
                     "  S: { extends: Decision, description: d, prefix: SDR }\n")}
    found = {c: _invalid(_on_the_shipped_builtin(tmp_path / c, text)) for c, text in own.items()}
    assert found == {c: ["type 'M' declares a prefix but is not a Decision"] for c in own}


def test_a_prefix_with_a_digit_is_invalid(tmp_path):
    bad = ("A1", '"12"')  # "12" is read as a YAML string
    found = {b: _invalid(_on_the_shipped_builtin(tmp_path / b.strip('"'), _SDR.replace("prefix: SDR", f"prefix: {b}")))
             for b in bad}
    assert found == {b: ["types.Standard Decision.prefix: 2 to 5 capital letters (SDR)"] for b in bad}


def test_a_type_that_is_not_a_decision_has_no_prefix_in_force_even_when_it_declares_one(tmp_path, capsys):
    import okf_lint

    own = "types:\n  A: { extends: Term, description: d, prefix: SDR }\n"
    r = _on_the_shipped_builtin(tmp_path, own)
    assert (r.types["A"]["prefix"], prefix_in_force(r, "A")) == ("SDR", None)
    okf_lint.main([str(tmp_path / "knowledge"), "--profiles", "/base/", "--json"])
    types = json.loads(capsys.readouterr().out)["types"]
    assert {t: d["prefix"] for t, d in types.items()} == {
        **{t: None for t in STANDARD_TYPE_NAMES}, "Decision": "DEC", "Architecture Decision": "ADR", "A": None}


def test_without_the_builtin_file_architecture_decision_still_extends_decision(tmp_path):
    r = load_profile(_bundle(tmp_path), builtin=tmp_path / "missing.md")
    assert (r.builtin_file, r.findings) == (False, [])
    assert r.types["Architecture Decision"].get("extends") == "Decision"
    assert is_a(r, "Architecture Decision", "Decision") is True
    assert {t: r.types[t].get("extends") for t in STANDARD_TYPE_NAMES} == {
        **{t: None for t in STANDARD_TYPE_NAMES}, "Architecture Decision": "Decision"}


def test_lint_profiles_json_carries_the_prefix_in_force_of_every_type(tmp_path, capsys):
    import okf_lint
    import pytest

    if builtin_text() is None:
        pytest.skip("no built-in profile beside this script nor inlined in it")
    own = (_SDR + "  Plain Decision: { extends: Decision, description: d }\n"
           "  Product ADR: { extends: Architecture Decision, description: d }\n")
    assert okf_lint.main([str(_bundle(tmp_path, own)), "--profiles", "/base/decisions/", "--json"]) == 0
    types = json.loads(capsys.readouterr().out)["types"]
    assert {t: d["prefix"] for t, d in types.items()} == {
        **{t: None for t in STANDARD_TYPE_NAMES}, "Decision": "DEC", "Architecture Decision": "ADR",
        "Standard Decision": "SDR", "Plain Decision": "DEC", "Product ADR": "ADR"}
    decisions = {t: d["directory"] for t, d in types.items() if d["prefix"]}
    assert decisions == {"Decision": "/base/decisions/", "Architecture Decision": "/base/decisions/architecture/",
                         "Standard Decision": "/base/decisions/standard/", "Plain Decision": "/base/decisions/",
                         "Product ADR": "/base/decisions/architecture/"}


def test_check_builtin_names_each_type_or_field_that_differs_from_section_4(tmp_path):
    std = tmp_path / "OKF-STANDARD.md"
    std.write_text("## 4. Profile type vocabulary\n\n| `type` | Usual directory | Description |\n|---|---|---|\n"
                   "| `Term` / `Glossary` | `base/domain/` | A term. |\n"
                   "| `Knowledge Fragment` | `fragments/` | Extra fields: `occurred_at` (`YYYY-MM-DD`), `origin`, "
                   "`participants` (list), `distillation_status` (`pending` / `distilled`). Body: `# Record`. |\n"
                   "| `Conflict Log` | root (`conflict-log.md`) | The register. |\n| `Log` | — | log.md. |\n\n### 4.1 Next\n",
                   encoding="utf-8")
    assert standard_types(std.read_text(encoding="utf-8"))["Conflict Log"] == {"directory": "/", "fields": [], "prefix": None}
    assert standard_types(std.read_text(encoding="utf-8"))["Log"] == {"directory": None, "fields": [], "prefix": None}
    problems = check_builtin(std, _builtin(tmp_path))
    assert "§4 type 'Glossary' has no entry in the built-in profile" in problems
    assert "§4 type 'Conflict Log' has no entry in the built-in profile" in problems
    assert "built-in type 'Open Question' is not in the §4 table" in problems
    assert "Knowledge Fragment: directory 'fragments/', §4 says '/fragments/'" in problems
    assert "Term: directory None, §4 says '/base/domain/'" in problems
    assert not any(p.startswith("Knowledge Fragment: fields") for p in problems)  # parentheses are not fields
    assert main(["--check-builtin", str(std)]) == 1


def test_check_builtin_names_a_type_whose_prefix_differs_from_section_4(tmp_path):
    std = tmp_path / "OKF-STANDARD.md"
    std.write_text("## 4. Profile type vocabulary\n\n| `type` | Usual directory | Description |\n|---|---|---|\n"
                   "| `Decision` | `base/decisions/` | A decision. Prefix `DEC`. |\n"
                   "| `Term` | `base/domain/` | A term. |\n\n### 4.1 Next\n", encoding="utf-8")
    builtin = tmp_path / "builtin.md"
    builtin.write_text("---\ntype: Domain Profile\ntitle: B\ndescription: B.\ntypes:\n"
                       "  Decision: { directory: /base/decisions/, prefix: DCS }\n"
                       "  Term: { directory: /base/domain/, prefix: TRM }\n---\n\n# Why\n\nText.\n", encoding="utf-8")
    assert check_builtin(std, builtin) == ["Decision: prefix 'DCS', §4 says 'DEC'", "Term: prefix 'TRM', §4 says None"]


def test_inlined_copy_is_read_when_the_file_is_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(sys.modules[__name__], "BUILTIN_PATH", tmp_path / "missing.md")
    monkeypatch.setattr(sys.modules[__name__], "BUILTIN_TEXT", _STAND_IN)
    r = load_profile(_bundle(tmp_path))
    assert r.builtin_file and r.findings == [] and "Open Question" in r.types and "Glossary" not in r.types
    # a built-in file named by the caller is never replaced by the inlined copy
    assert not load_profile(_bundle(tmp_path / "b"), builtin=tmp_path / "missing.md").builtin_file


def test_the_builtin_file_wins_over_the_inlined_copy(tmp_path, monkeypatch):
    shipped = tmp_path / "profiles" / "knowledge-3.0.md"
    shipped.parent.mkdir()
    shipped.write_text("---\ntype: Domain Profile\ntitle: B\ndescription: B.\ntypes:\n  Glossary: {}\n  Domain Profile: {}\n"
                       "---\n\n# Why\n\nText.\n", encoding="utf-8")
    monkeypatch.setattr(sys.modules[__name__], "BUILTIN_PATH", shipped)
    monkeypatch.setattr(sys.modules[__name__], "BUILTIN_TEXT", _STAND_IN)
    assert builtin_text() == shipped.read_text(encoding="utf-8")
    r = load_profile(_bundle(tmp_path))
    assert r.builtin_file and r.findings == [] and set(r.types) == {"Glossary", "Domain Profile"}


def test_check_builtin_names_a_type_whose_fields_differ_from_section_4(tmp_path):
    std = tmp_path / "OKF-STANDARD.md"
    std.write_text("## 4. Profile type vocabulary\n\n| `type` | Usual directory | Description |\n|---|---|---|\n"
                   "| `Open Question` | `base/questions/` | Extra fields: `owner`, `asked_in` (a path). |\n\n### 4.1 Next\n",
                   encoding="utf-8")
    problems = check_builtin(std, _builtin(tmp_path))
    assert "Open Question: fields owner, question_status, §4 names asked_in, owner" in problems


def test_raising_a_coded_requirement_keeps_its_code(tmp_path):
    k = _bundle(tmp_path, "by_type:\n  Open Question: { required: { owner: { level: error } } }\n")
    r = load_profile(k, builtin=_builtin(tmp_path))
    assert r.findings == []
    owner = type_in_force(r, "Open Question")["required"]["owner"]
    assert (owner["level"], owner["code"], owner["source"]) == ("error", "QUESTION_NO_FIELD", OWN_REL)


def test_30_bundle_without_profile_has_only_the_builtin_layer(tmp_path, capsys):
    import okf_lint

    k = _bundle(tmp_path)
    r = load_profile(k, builtin=_builtin(tmp_path))
    assert r.sources == ["built-in"] and not r.has_own
    rep, _, _ = okf_lint.lint(k)
    assert rep.items == [] and rep.notices == []
    assert okf_lint.main([str(k), "--strict"]) == 0
    assert "NOTICE" not in capsys.readouterr().out


_OWN = """types:
  Client Meeting:
    extends: Knowledge Fragment
    description: A meeting with a client
    fields:
      client: { type: string, level: warn }
families:
  /base/clients/:
    types: [Term, Knowledge Fragment]
    required: [tags]
by_type:
  Policy: { required: [stale_after] }
rules:
  - { name: distilled-names-client, when: { type: Client Meeting, distillation_status: distilled }, require: [client], level: warn }
aliases:
  types: { Reunión con cliente: Client Meeting }
  fields: { cliente: client }
  values: [{ from: { ingerido: true }, to: { distillation_status: distilled } }]
"""
_OWN_ARCHIVED = _OWN.replace("  Policy: { required: [stale_after] }\n", "  Policy: { required: [stale_after] }\n"
                             "  Knowledge Fragment: { values: { distillation_status: [archived] } }\n")


def test_own_profile_loads_into_one_resolved_structure_in_merge_order(tmp_path):
    r = load_profile(_bundle(tmp_path, _OWN), builtin=_builtin(tmp_path))
    assert r.findings == [] and r.has_own and r.sources == ["built-in", OWN_REL]
    cm = type_in_force(r, "Client Meeting")
    assert cm["fields"]["client"]["source"] == OWN_REL
    assert cm["fields"]["distillation_status"]["source"] == "built-in"  # inherited from the type it extends
    assert r.families["/base/clients/"]["required"]["tags"]["source"] == OWN_REL
    assert type_in_force(r, "Policy")["required"]["stale_after"]["source"] == OWN_REL
    assert [x["name"] for x in r.rules] == ["distilled-names-client"]
    assert r.aliases["types"]["Reunión con cliente"]["to"] == "Client Meeting"
    assert r.aliases["fields"]["cliente"]["to"] == "client" and len(r.aliases["values"]) == 1
    # a family that allows a type allows the local types that extend it
    assert in_force(r, "/base/clients/acme/")["types_allowed"] == ["Knowledge Fragment", "Term", "Client Meeting"]


def test_extends_bundle_path_is_merged_before_the_bundles_own(tmp_path):
    shared = _profile_doc("types:\n  Contract:\n    extends: Term\n    fields:\n      signed_on: { type: date }\n")
    own = "extends: [/base/shared/profile.md]\ntypes:\n  Supplier Contract:\n    extends: Contract\n"
    k = _bundle(tmp_path, own, extra={"base/shared/profile.md": shared})
    r = load_profile(k, builtin=_builtin(tmp_path))
    assert r.findings == [] and r.sources == ["built-in", "base/shared/profile.md", OWN_REL]
    assert type_in_force(r, "Supplier Contract")["fields"]["signed_on"]["source"] == "base/shared/profile.md"
    assert r.extended == {"base/shared/profile.md"}


def test_extends_pinned_reference_reads_git_show_at_the_commit(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "profiles").mkdir()
    (repo / "profiles" / "acme.md").write_text(_profile_doc("types:\n  Acme Thing:\n    extends: Term\n"), encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "acme")
    sha = _git(repo, "rev-parse", "--short", "HEAD")
    # the working tree moves on: lint must read the commit, not the file on disk
    (repo / "profiles" / "acme.md").write_text(_profile_doc("types:\n  Other Thing: {}\n"), encoding="utf-8")
    k = _bundle(repo, f'extends: ["profiles/acme.md@{sha}"]\n')
    r = load_profile(k, builtin=_builtin(tmp_path))
    assert r.findings == [] and r.sources == ["built-in", f"profiles/acme.md@{sha}", OWN_REL]
    assert r.types["Acme Thing"]["source"] == f"profiles/acme.md@{sha}" and "Other Thing" not in r.types


def test_extends_url_is_unreadable_and_names_the_missing_support(tmp_path):
    k = _bundle(tmp_path, 'extends: ["https://github.com/acme/profiles/blob/3f2a9c1/acme.md"]\n')
    f = _one(load_profile(k, builtin=_builtin(tmp_path)), "PROFILE_UNREADABLE")
    assert "URLs are not read" in f["message"] and f["path"] == OWN_REL


def test_missing_reference_or_unresolvable_commit_is_unreadable(tmp_path):
    k = _bundle(tmp_path / "a", "extends: [/base/shared/missing.md]\n")
    assert "does not exist" in _one(load_profile(k, builtin=_builtin(tmp_path)), "PROFILE_UNREADABLE")["message"]
    k = _bundle(tmp_path / "out", "extends: [/../outside.md]\n")
    assert "the path leaves the bundle" in _one(load_profile(k, builtin=_builtin(tmp_path)), "PROFILE_UNREADABLE")["message"]
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "README").write_text("x\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "init")
    sha = _git(repo, "rev-parse", "--short", "HEAD")
    k = _bundle(repo, 'extends: ["profiles/acme.md@abc1234"]\n')
    assert "cannot resolve commit abc1234" in _one(load_profile(k, builtin=_builtin(tmp_path)), "PROFILE_UNREADABLE")["message"]
    (k / OWN_REL).write_text(_profile_doc(f'extends: ["profiles/acme.md@{sha}"]\n'), encoding="utf-8")
    assert "does not exist at commit" in _one(load_profile(k, builtin=_builtin(tmp_path)), "PROFILE_UNREADABLE")["message"]


def test_pinned_reference_outside_a_git_repository_is_unreadable(tmp_path, monkeypatch):
    import pytest

    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))  # git does not look above tmp_path
    k = _bundle(tmp_path / "nogit", 'extends: ["profiles/acme.md@abc1234"]\n')
    if _Reader(k, Resolved()).toplevel() is not None:
        pytest.skip(f"{tmp_path} is inside a git work tree even with GIT_CEILING_DIRECTORIES set")
    f = _one(load_profile(k, builtin=_builtin(tmp_path)), "PROFILE_UNREADABLE")
    assert "not inside a git repository" in f["message"]


def test_pinned_blob_missing_from_a_partial_clone_is_unreadable_and_never_fetched(tmp_path):
    origin = tmp_path / "origin"
    origin.mkdir()
    _git(origin, "init", "-q")
    _git(origin, "config", "uploadpack.allowFilter", "true")
    (origin / "profiles").mkdir()
    (origin / "profiles" / "acme.md").write_text(_profile_doc("types:\n  Acme Thing:\n    extends: Term\n"), encoding="utf-8")
    _git(origin, "add", ".")
    _git(origin, "commit", "-q", "-m", "acme")
    sha = _git(origin, "rev-parse", "HEAD")
    _git(origin, "rm", "-q", "profiles/acme.md")
    (origin / "README").write_text("x\n", encoding="utf-8")
    _git(origin, "add", ".")
    _git(origin, "commit", "-q", "-m", "drop acme")
    clone = tmp_path / "clone"
    _git(tmp_path, "clone", "-q", "--filter=blob:none", origin.as_uri(), str(clone))
    blob = _git(origin, "rev-parse", f"{sha}:profiles/acme.md")
    # rev-list --missing=print lists absent objects without fetching them, on any git
    missing = ["rev-list", "--objects", "--missing=print", sha]
    assert f"?{blob}" in _git(clone, *missing).split()  # the blob is not local
    k = _bundle(clone, f'extends: ["profiles/acme.md@{sha[:7]}"]\n')
    f = _one(load_profile(k, builtin=_builtin(tmp_path)), "PROFILE_UNREADABLE")
    no_flag = subprocess.run(["git", "--no-lazy-fetch", "version"], capture_output=True).returncode != 0
    assert ("needs git 2.44" if no_flag else "not in the local object store") in f["message"], f
    assert f"?{blob}" in _git(clone, *missing).split()  # and lint did not fetch it


def test_git_without_no_lazy_fetch_makes_a_pinned_profile_unreadable(tmp_path, monkeypatch):
    real = shutil.which("git")
    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "git").write_text('#!/bin/sh\nif [ "$1" = "--no-lazy-fetch" ]; then\n'
                              '  echo "unknown option: --no-lazy-fetch" >&2; exit 129\nfi\n'
                              f'exec "{real}" "$@"\n', encoding="utf-8")
    (fake / "git").chmod(0o755)
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "profiles").mkdir()
    (repo / "profiles" / "acme.md").write_text(_profile_doc("types:\n  Acme Thing:\n    extends: Term\n"), encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "acme")
    sha = _git(repo, "rev-parse", "--short", "HEAD")
    k = _bundle(repo, f'extends: ["profiles/acme.md@{sha}"]\n')
    monkeypatch.setenv("PATH", f"{fake}{os.pathsep}{os.environ['PATH']}")
    f = _one(load_profile(k, builtin=_builtin(tmp_path)), "PROFILE_UNREADABLE")
    assert "needs git 2.44 or later" in f["message"], f


def test_same_id_from_two_sources_is_a_duplicate_naming_both(tmp_path):
    shared = _profile_doc("types:\n  Contract: { extends: Term }\nfamilies:\n  /base/clients/: {}\n"
                          "rules:\n  - { name: r1, when: { type: Term }, require: [tags] }\naliases:\n  types: { Contrato: Contract }\n"
                          "  values: [{ from: { ingerido: true }, to: { distillation_status: distilled } }]\n")
    cases = {
        "type": "types:\n  Contract: { extends: Term }\n",
        "standard type declared again": "types:\n  Knowledge Fragment: {}\n",
        "family": "families:\n  /base/clients/: {}\n",
        "rule": "rules:\n  - { name: r1, when: { type: Term }, require: [title] }\n",
        "alias": "aliases:\n  types: { Contrato: Contract }\n",
        "alias named like a type": "aliases:\n  types: { Policy: Contract }\n",
        "value alias": "aliases:\n  values: [{ from: { ingerido: true }, to: { distillation_status: pending } }]\n",
        "alias named like a field": "aliases:\n  fields: { owner: client }\n",
    }
    for n, (case, own) in enumerate(cases.items()):
        k = _bundle(tmp_path / str(n), "extends: [/base/shared/profile.md]\n" + own,
                    extra={"base/shared/profile.md": shared})
        f = _one(load_profile(k, builtin=_builtin(tmp_path)), "PROFILE_DUPLICATE_ID")
        if case == "standard type declared again":
            assert "built-in" in f["message"] and OWN_REL in f["message"], f
        elif case in ("alias named like a type", "alias named like a field"):
            assert "built-in" in f["message"] and f["path"] == OWN_REL, f
        else:
            assert "base/shared/profile.md" in f["message"] and OWN_REL in f["message"], (case, f)


def test_changing_an_inherited_item_through_an_adding_key_is_redefined(tmp_path):
    cases = {
        "local type re-declares an inherited field":
            "types:\n  Client Meeting:\n    extends: Knowledge Fragment\n    fields:\n      origin: { type: string }\n",
        "by_type lowers a level": "by_type:\n  System: { required: { owner: { level: warn } } }\n",
        "by_type makes a field optional": "by_type:\n  System: { required: { owner: false } }\n",
        "by_type changes a field type": "by_type:\n  System: { fields: { owner: { type: string } } }\n",
        "by_type removes an enum value":
            "by_type:\n  Open Question: { fields: { question_status: { type: enum, values: [open, answered] } } }\n",
        "by_type gives values to a non-enum": "by_type:\n  System: { values: { owner: [nobody] } }\n",
        "family lowers a level": "fixed:\n  okf_lang: { value: en }\nfamilies:\n  /base/x/: { fixed: { okf_lang: { value: en, level: warn } } }\n",
        "family makes a field optional": "families:\n  /base/systems/: { types: [System], required: { owner: false } }\n",
        "by_type changes a fixed value": "fixed:\n  okf_lang: { value: en }\nby_type:\n  Term: { fixed: { okf_lang: { value: es } } }\n",
        "by_type lowers a forbidden key":
            "forbidden:\n  draft: { reason: r }\nby_type:\n  Term: { forbidden: { draft: { reason: r, level: warn } } }\n",
    }
    expected = {
        "by_type changes a field type": "by_type.System: declares field 'owner' again, declared by built-in: changes its type from actor to string",
        "by_type removes an enum value": "by_type.Open Question: declares field 'question_status' again, declared by built-in: removes value(s) dropped",
        "by_type changes a fixed value": "by_type.Term: fixes 'okf_lang' to 'es', fixed to 'en' by base/profile.md",
        "by_type lowers a forbidden key": "by_type.Term: lowers forbidden 'draft' from error (by base/profile.md)",
    }
    for n, (case, own) in enumerate(cases.items()):
        f = _one(load_profile(_bundle(tmp_path / str(n), own), builtin=_builtin(tmp_path)), "PROFILE_REDEFINED")
        assert f["path"] == OWN_REL, (case, f)
        if case in expected:
            assert expected[case] in f["message"], (case, f)
    # raising a level and adding a requirement are additions, not redefinitions
    ok = "by_type:\n  Open Question: { required: { owner: { level: error } }, forbidden: { draft_notes: {} } }\n"
    assert load_profile(_bundle(tmp_path / "ok", ok), builtin=_builtin(tmp_path)).findings == []


def _swap(a: str, b: str) -> list[str]:
    return [a + b, b + a]


def test_nested_families_and_by_type_give_the_same_result_in_either_order(tmp_path):
    inner_low = "  /base/a/b/: { forbidden: { x: { reason: r, level: warn } } }\n"
    outer_high = "  /base/a/: { forbidden: { x: { reason: r } } }\n"
    for n, fams in enumerate(_swap(inner_low, outer_high)):
        r = load_profile(_bundle(tmp_path / f"f{n}", "families:\n" + fams), builtin=_builtin(tmp_path))
        assert "lowers forbidden 'x'" in _one(r, "PROFILE_REDEFINED")["message"], fams
        assert _lvl(in_force(r, "/base/a/b/")["types"]["Term"]["forbidden"]["x"]) == "error", fams
    inner_high = "  /base/a/b/: { forbidden: { x: { reason: r } }, fixed: { okf_lang: { value: en } } }\n"
    outer_low = "  /base/a/: { forbidden: { x: { reason: r, level: warn } }, fixed: { okf_lang: { value: en, level: warn } } }\n"
    for n, fams in enumerate(_swap(inner_high, outer_low)):
        r = load_profile(_bundle(tmp_path / f"g{n}", "families:\n" + fams), builtin=_builtin(tmp_path))
        assert r.findings == [], fams
        term = in_force(r, "/base/a/b/")["types"]["Term"]
        assert _lvl(term["forbidden"]["x"]) == "error" and _lvl(term["fixed"]["okf_lang"]) == "error", fams
    req_low = "  /base/a/b/: { required: { tags: { level: warn } } }\n"
    req_high = "  /base/a/: { required: [tags] }\n"
    for n, fams in enumerate(_swap(req_low, req_high)):
        r = load_profile(_bundle(tmp_path / f"r{n}", "families:\n" + fams), builtin=_builtin(tmp_path))
        assert "lowers 'tags' from error" in _one(r, "PROFILE_REDEFINED")["message"], fams
    sub = "types:\n  Client Meeting: { extends: Knowledge Fragment }\nby_type:\n"
    sub_low = "  Client Meeting: { required: { tags: { level: warn } } }\n"
    base_high = "  Knowledge Fragment: { required: [tags] }\n"
    for n, bt in enumerate(_swap(sub_low, base_high)):
        r = load_profile(_bundle(tmp_path / f"b{n}", sub + bt), builtin=_builtin(tmp_path))
        assert "by_type.Client Meeting: lowers 'tags'" in _one(r, "PROFILE_REDEFINED")["message"], bt


_SHARED_REL = "base/shared/profile.md"
_EXTENDS = "extends: [/base/shared/profile.md]\n"


def _extending(tmp_path: Path, shared: str, own: str) -> Resolved:
    k = _bundle(tmp_path, _EXTENDS + own, extra={_SHARED_REL: _profile_doc(shared)})
    return load_profile(k, builtin=_builtin(tmp_path))


def test_a_family_cannot_loosen_what_a_type_or_an_earlier_layers_by_type_requires(tmp_path):
    cases = {
        "family without types makes a type requirement optional": "families:\n  /base/x/: { required: { owner: false } }\n",
        "family without types lowers a type requirement": "families:\n  /base/x/: { required: { owner: { level: warn } } }\n",
    }
    for n, (case, own) in enumerate(cases.items()):
        f = _one(load_profile(_bundle(tmp_path / str(n), own), builtin=_builtin(tmp_path)), "PROFILE_REDEFINED")
        assert f["path"] == OWN_REL and "family /base/x/" in f["message"], (case, f)
    across = {
        "family lowers an extended layer's by_type requirement": (
            "by_type:\n  System: { required: [tags] }\n",
            "families:\n  /base/x/: { types: [System], required: { tags: { level: warn } } }\n",
            "family /base/x/: lowers 'tags' from error (by by_type.System (base/shared/profile.md)) to warn"),
        "family makes an extended layer's by_type requirement optional": (
            "by_type:\n  System: { required: [tags] }\n",
            "families:\n  /base/x/: { types: [System], required: { tags: false } }\n",
            "family /base/x/: makes 'tags' optional, required by by_type.System (base/shared/profile.md)"),
        "family lowers an extended layer's by_type forbidden key": (
            "by_type:\n  System: { forbidden: { x: { reason: r } } }\n",
            "families:\n  /base/x/: { forbidden: { x: { reason: r, level: warn } } }\n",
            "family /base/x/: lowers forbidden 'x' from error (by by_type.System (base/shared/profile.md))"),
    }
    for n, (case, (shared, own, msg)) in enumerate(across.items()):
        f = _one(_extending(tmp_path / f"a{n}", shared, own), "PROFILE_REDEFINED")
        assert (f["path"], f["message"]) == (OWN_REL, msg), case
    # a family that only raises, or names a field no covered type requires, adds
    ok = "families:\n  /base/x/: { required: { owner: { level: error }, tags: { level: warn } } }\n"
    assert load_profile(_bundle(tmp_path / "ok", ok), builtin=_builtin(tmp_path)).findings == []


def test_a_by_type_entry_cannot_loosen_a_family_of_its_own_or_an_earlier_layer(tmp_path):
    """§4.1: families, then by_type. A by_type entry that loosens a family is the loosening, never the family."""
    fam = "families:\n  /base/x/: { types: [System], required: [tags], forbidden: { x: { reason: r } } }\n"
    low = {
        "lowers a family requirement": ("by_type:\n  System: { required: { tags: { level: warn } } }\n",
                                        "by_type.System: lowers 'tags' from error (by family /base/x/ ({src})) to warn"),
        "makes a family requirement optional": ("by_type:\n  System: { required: { tags: false } }\n",
                                                "by_type.System: makes 'tags' optional, required by family /base/x/ ({src})"),
        "lowers a family forbidden key": ("by_type:\n  System: { forbidden: { x: { reason: r, level: warn } } }\n",
                                          "by_type.System: lowers forbidden 'x' from error (by family /base/x/ ({src}))"),
    }
    for n, (case, (bt, msg)) in enumerate(low.items()):
        r = load_profile(_bundle(tmp_path / f"s{n}", fam + bt), builtin=_builtin(tmp_path))
        f = _one(r, "PROFILE_REDEFINED")
        assert (f["path"], f["message"]) == (OWN_REL, msg.format(src=OWN_REL)), case
        f = _one(_extending(tmp_path / f"e{n}", fam, bt), "PROFILE_REDEFINED")
        assert (f["path"], f["message"]) == (OWN_REL, msg.format(src=_SHARED_REL)), case
    # a family without types covers System; one naming the type a local type extends covers that local type
    r = load_profile(_bundle(tmp_path / "all", "families:\n  /base/x/: { required: [tags] }\n"
                             "by_type:\n  System: { required: { tags: { level: warn } } }\n"), builtin=_builtin(tmp_path))
    assert "by_type.System: lowers 'tags'" in _one(r, "PROFILE_REDEFINED")["message"]
    r = load_profile(_bundle(tmp_path / "sub", "types:\n  Client Meeting: { extends: Knowledge Fragment }\n"
                             "families:\n  /base/x/: { types: [Knowledge Fragment], required: [tags] }\n"
                             "by_type:\n  Client Meeting: { required: { tags: { level: warn } } }\n"),
                     builtin=_builtin(tmp_path))
    assert "by_type.Client Meeting: lowers 'tags'" in _one(r, "PROFILE_REDEFINED")["message"]
    # a family for other types, or one that a by_type entry only raises, is no loosening
    other = "families:\n  /base/x/: { types: [Term], required: [tags] }\nby_type:\n  System: { required: { tags: { level: warn } } }\n"
    assert load_profile(_bundle(tmp_path / "other", other), builtin=_builtin(tmp_path)).findings == []
    raised = fam.replace("required: [tags]", "required: { tags: { level: warn } }") + "by_type:\n  System: { required: [tags] }\n"
    assert load_profile(_bundle(tmp_path / "raised", raised), builtin=_builtin(tmp_path)).findings == []


def test_a_family_looser_than_a_by_type_entry_of_its_own_or_a_later_layer_adds(tmp_path):
    """The family comes first, so the by_type entry raises it; what is in force is the highest level either way."""
    fam = "families:\n  /base/x/: { types: [System], required: { tags: { level: warn } } }\n"
    bt = "by_type:\n  System: { required: [tags] }\n"
    for r in (load_profile(_bundle(tmp_path / "same", bt + fam), builtin=_builtin(tmp_path)),
              _extending(tmp_path / "later", fam, bt)):
        assert r.findings == []
        assert _lvl(concept_force(r, "System", "/base/x/s.md")["required"]["tags"]) == "error"
        assert _lvl(concept_force(r, "System", "/base/y/s.md")["required"]["tags"]) == "error"
    r = load_profile(_bundle(tmp_path / "opt", "families:\n  /base/x/: { types: [System], required: { tags: false } }\n"
                             + bt), builtin=_builtin(tmp_path))
    assert r.findings == []  # tags is not required by a type, so the family makes nothing optional


def test_family_and_by_type_against_a_type_field(tmp_path):
    """Both layers come after the types: neither lowers a field a type requires, nor declares it again."""
    cases = {
        "family lowers a type field": "families:\n  /base/x/: { types: [System], required: { owner: { level: warn } } }\n",
        "by_type lowers a type field": "by_type:\n  System: { required: { owner: { level: warn } } }\n",
        "by_type makes a type field optional": "by_type:\n  System: { required: { owner: false } }\n",
    }
    for n, (case, own) in enumerate(cases.items()):
        f = _one(load_profile(_bundle(tmp_path / str(n), own), builtin=_builtin(tmp_path)), "PROFILE_REDEFINED")
        assert "'owner'" in f["message"] and "built-in" in f["message"], (case, f)
    ok = ("families:\n  /base/x/: { types: [System], required: { owner: { level: error } } }\n"
          "by_type:\n  System: { required: { owner: { level: error } } }\n")
    assert load_profile(_bundle(tmp_path / "ok", ok), builtin=_builtin(tmp_path)).findings == []


def test_by_type_values_add_archived_for_the_type_and_its_local_subtypes(tmp_path):
    own = _OWN_ARCHIVED
    r = load_profile(_bundle(tmp_path, own), builtin=_builtin(tmp_path))
    assert r.findings == []
    for t in ("Knowledge Fragment", "Client Meeting"):
        vals = type_in_force(r, t)["fields"]["distillation_status"]["values"]
        assert [v["value"] for v in vals] == ["pending", "distilled", "conflict", "archived"], t
        assert vals[-1]["source"] == OWN_REL
    assert "archived" not in [v["value"] for v in type_in_force(r, "Open Question")["fields"]["question_status"]["values"]]


def test_local_type_extending_an_unknown_type_is_invalid(tmp_path):
    k = _bundle(tmp_path, "types:\n  Client Meeting: { extends: Knowledge Fragmnet }\n")
    assert "Knowledge Fragmnet" in _one(load_profile(k, builtin=_builtin(tmp_path)), "PROFILE_INVALID")["message"]
    # without the built-in file, the names of §4 still let a local type extend a standard one
    k = _bundle(tmp_path / "b", "types:\n  Client Meeting: { extends: Knowledge Fragment }\n")
    assert load_profile(k, builtin=tmp_path / "missing.md").findings == []


def test_malformed_keys_are_invalid(tmp_path):
    cases = {
        "field type": "types:\n  T:\n    fields:\n      f: { type: text }\n",
        "level": "types:\n  T:\n    fields:\n      f: { type: string, level: info }\n",
        "enum without values": "types:\n  T:\n    fields:\n      f: { type: enum }\n",
        "rule without name": "rules:\n  - { when: { type: T }, require: [f] }\n",
        "list without of": "types:\n  T:\n    fields:\n      f: { type: list }\n",
        "family outside base": "families:\n  clients/: {}\n",
        "pinned to a branch": 'extends: ["profiles/acme.md@main"]\n',
        "extends neither form": 'extends: ["profiles/acme.md"]\n',
        "by_type adds a field": "by_type:\n  Term: { fields: { newf: { type: string } } }\n",
        "by_type values for a missing field": "by_type:\n  Term: { values: { nope: [a] } }\n",
        "alias for an undeclared type": "aliases:\n  types: { X: Nope }\n",
        "type extends itself": "types:\n  A: { extends: A }\n",
    }
    for n, (case, own) in enumerate(cases.items()):
        f = _one(load_profile(_bundle(tmp_path / str(n), own), builtin=_builtin(tmp_path)), "PROFILE_INVALID")
        assert f["path"] == OWN_REL, (case, f)


def test_a_profile_that_cannot_be_read_as_one_is_invalid(tmp_path):
    term = "---\ntype: Term\ntitle: T\ndescription: T.\n" + _GEN + "---\n\nText.\n"
    ext = "extends: [/base/shared/profile.md]\n"
    cases = {
        "extends a concept of another type": (ext, {"base/shared/profile.md": term}, "base/shared/profile.md",
                                              "a profile in extends must have type: Domain Profile"),
        "extends a file without frontmatter": (ext, {"base/shared/profile.md": "no frontmatter\n"}, "base/shared/profile.md",
                                               "no YAML frontmatter block"),
        "base/profile.md without frontmatter": (None, {OWN_REL: "no frontmatter\n"}, OWN_REL, "no YAML frontmatter block"),
        "base/profile.md of another type": (None, {OWN_REL: term}, OWN_REL, "base/profile.md must have type: Domain Profile"),
    }
    for n, (case, (own, extra, path, msg)) in enumerate(cases.items()):
        f = _one(load_profile(_bundle(tmp_path / str(n), own, extra=extra), builtin=_builtin(tmp_path)), "PROFILE_INVALID")
        assert (f["path"], f["message"]) == (path, msg), (case, f)
    broken = tmp_path / "broken.md"
    broken.write_text(_profile_doc("types:\n  T:\n    fields:\n      f: { type: text }\n"), encoding="utf-8")
    r = load_profile(_bundle(tmp_path / "builtin"), builtin=broken)
    assert _one(r, "PROFILE_INVALID")["path"] == BUILTIN_LABEL and not r.builtin_file
    assert set(r.types) == set(STANDARD_TYPE_NAMES)  # the names of §4 still apply
    r = load_profile(_bundle(tmp_path / "cycle", "types:\n  A: { extends: B }\n  B: { extends: A }\n"), builtin=_builtin(tmp_path))
    assert [f["message"] for f in r.findings] == ["type 'A' extends itself: A → B → A", "type 'B' extends itself: B → A → B"]


def test_fixed_or_forbidden_redefined_across_extends(tmp_path):
    shared = _profile_doc("fixed:\n  okf_lang: { value: en }\nforbidden:\n  draft: { reason: r }\n")
    cases = {
        "fixed to another value": ("fixed:\n  okf_lang: { value: es }\n", "fixes 'okf_lang' to 'es', fixed to 'en' by base/shared/profile.md"),
        "forbidden at a lower level": ("forbidden:\n  draft: { reason: r, level: warn }\n",
                                       "lowers forbidden 'draft' from error (by base/shared/profile.md) to warn"),
        "fixed at a lower level": ("fixed:\n  okf_lang: { value: en, level: warn }\n",
                                   "lowers fixed 'okf_lang' from error (by base/shared/profile.md) to warn"),
    }
    for n, (case, (own, msg)) in enumerate(cases.items()):
        k = _bundle(tmp_path / str(n), "extends: [/base/shared/profile.md]\n" + own, extra={"base/shared/profile.md": shared})
        f = _one(load_profile(k, builtin=_builtin(tmp_path)), "PROFILE_REDEFINED")
        assert (f["path"], f["message"]) == (OWN_REL, msg), case
    k = _bundle(tmp_path / "same", "extends: [/base/shared/profile.md]\nfixed:\n  okf_lang: { value: en }\n",
                extra={"base/shared/profile.md": shared})
    assert load_profile(k, builtin=_builtin(tmp_path)).findings == []


def test_domain_profile_elsewhere_than_base_profile_is_misplaced(tmp_path):
    import okf_lint

    stray = _profile_doc("types: {}\n")
    k = _bundle(tmp_path, "extends: [/base/shared/profile.md]\n",
                extra={"base/shared/profile.md": stray, "base/clients/profile.md": stray})
    (k / "base" / "index.md").write_text("# base\n\n* [Profile](profile.md) - P.\n* [shared](shared/index.md) - S.\n"
                                         "* [clients](clients/index.md) - C.\n", encoding="utf-8")
    (k / "base" / "shared" / "index.md").write_text("# shared\n\n* [P](profile.md) - The taxonomy.\n", encoding="utf-8")
    (k / "base" / "clients" / "index.md").write_text("# clients\n\n* [P](profile.md) - The taxonomy.\n", encoding="utf-8")
    rep, _, _ = okf_lint.lint(k)
    assert [(i["code"], i["path"]) for i in rep.items] == [("PROFILE_MISPLACED", "base/clients/profile.md")]


def test_profile_md_in_a_20_bundle_is_ignored_with_a_notice(tmp_path, capsys):
    import okf_lint

    k = _bundle(tmp_path, "types:\n  T:\n    fields:\n      f: { type: text }\n", profile_name="knowledge/2.0")
    assert not load_profile(k, builtin=_builtin(tmp_path)).has_own
    rep, _, _ = okf_lint.lint(k)
    assert rep.items == [] and len(rep.notices) == 1
    assert okf_lint.main([str(k), "--strict"]) == 0
    out = capsys.readouterr().out
    assert "NOTICE Domain Profile base/profile.md ignored" in out and "knowledge/3.0" in out
    assert okf_lint.main([str(k), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["notices"][0].startswith("Domain Profile base/profile.md ignored")


def test_extends_cycle_is_invalid_and_names_the_cycle(tmp_path):
    a = _profile_doc("extends: [/base/shared/b.md]\n")
    b = _profile_doc("extends: [/base/shared/a.md]\n")
    k = _bundle(tmp_path, "extends: [/base/shared/a.md]\n", extra={"base/shared/a.md": a, "base/shared/b.md": b})
    f = _one(load_profile(k, builtin=_builtin(tmp_path)), "PROFILE_INVALID")
    assert f["message"] == "extends cycle: base/shared/a.md → base/shared/b.md → base/shared/a.md"
    k = _bundle(tmp_path / "self", "extends: [/base/profile.md]\n")
    assert "base/profile.md → base/profile.md" in _one(load_profile(k, builtin=_builtin(tmp_path)), "PROFILE_INVALID")["message"]


def test_lint_profiles_prints_what_is_in_force_and_who_declared_it(tmp_path, capsys, monkeypatch):
    import okf_lint

    own = (_OWN_ARCHIVED.replace("    required: [tags]\n", "    required: [tags]\n"
                                 "    forbidden: { draft_notes: { reason: drafts stay out, level: warn } }\n")
           + "fixed:\n  okf_lang: { value: en }\n")
    k = _bundle(tmp_path, own)
    monkeypatch.setattr(sys.modules[__name__], "BUILTIN_PATH", _builtin(tmp_path))
    monkeypatch.setattr(okf_lint, "load_profile", lambda b, **kw: load_profile(b, builtin=_builtin(tmp_path), **kw))
    assert okf_lint.main([str(k), "--profiles", "/base/clients/"]) == 0
    out = capsys.readouterr().out
    assert "Domain Profile in force at /base/clients/" in out
    assert "types allowed: Knowledge Fragment, Term, Client Meeting" in out
    assert "type Client Meeting extends Knowledge Fragment  [base/profile.md]" in out
    assert "  field client: string, level warn  [base/profile.md]" in out
    assert "  field distillation_status: enum [pending, distilled, conflict, archived (base/profile.md)]" in out
    assert "  required tags (error)  [base/profile.md]" in out
    assert "  required origin (warn, code FRAGMENT_NO_FIELD)  [built-in]" in out
    assert "  fixed okf_lang = 'en' (error)  [base/profile.md]" in out
    assert "  forbidden draft_notes (warn)  [base/profile.md]" in out
    assert "rule distilled-names-client" in out and "alias (type) Reunión con cliente → Client Meeting" in out
    assert okf_lint.main([str(k), "--profiles", str(k / "base" / "clients"), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["path"] == "/base/clients/" and data["types_allowed"] == ["Knowledge Fragment", "Term", "Client Meeting"]
    assert data["types"]["Client Meeting"]["fields"]["client"]["source"] == OWN_REL
    assert data["aliases"]["fields"]["cliente"] == {"to": "client", "source": OWN_REL}
    for t in data["types_allowed"]:
        assert data["types"][t]["fixed"]["okf_lang"] == {"value": "en", "source": OWN_REL}, t
        assert data["types"][t]["forbidden"]["draft_notes"] == {"reason": "drafts stay out", "level": "warn",
                                                                "source": OWN_REL}, t
    assert okf_lint.main([str(k), "--profiles", "/base/", "--json"]) == 0  # the family's forbidden applies only under it
    assert "draft_notes" not in json.loads(capsys.readouterr().out)["types"]["Term"]["forbidden"]
    assert okf_lint.main([str(k), "--profiles", "--no-profile"]) == 2


def test_concept_force_adds_every_family_that_covers_the_directory(tmp_path):
    own = ("families:\n  /base/a/: { required: [tags], fixed: { okf_lang: { value: en, code: MY_LANG } } }\n"
           "  /base/a/b/: { required: { review_on: { level: warn } }, forbidden: { x: { reason: r } } }\n")
    r = load_profile(_bundle(tmp_path, own), builtin=_builtin(tmp_path))
    assert r.findings == []
    deep = concept_force(r, "Open Question", "/base/a/b/q.md")
    assert [f["dir"] for f in deep["families"]] == ["/base/a/", "/base/a/b/"]  # enclosing first
    assert {"tags", "review_on", "owner"} <= set(deep["required"]) and deep["fixed"]["okf_lang"]["code"] == "MY_LANG"
    assert "x" in deep["forbidden"] and deep["required"]["owner"]["code"] == "QUESTION_NO_FIELD"
    shallow = concept_force(r, "Open Question", "/base/a/q.md")
    assert "review_on" not in shallow["required"] and "x" not in shallow["forbidden"] and "tags" in shallow["required"]
    assert concept_force(r, "Open Question", "/fragments/f.md")["families"] == []
    # a type no layer declares gets only the fixed and forbidden keys of its families
    memo = concept_force(r, "Memo", "/base/a/b/m.md")
    assert memo["fields"] == {} and memo["required"] == {} and set(memo["forbidden"]) == {"x"}


def test_resolve_aliases_reads_local_names_as_the_declared_ones(tmp_path):
    r = load_profile(_bundle(tmp_path, _OWN), builtin=_builtin(tmp_path))
    fm = {"type": "Reunión con cliente", "cliente": "Acme", "ingerido": True}
    assert resolve_aliases(r, fm) == {"type": "Client Meeting", "client": "Acme", "distillation_status": "distilled"}
    assert fm == {"type": "Reunión con cliente", "cliente": "Acme", "ingerido": True}  # the frontmatter is not changed
    # the concept's own value under the declared name wins; a value alias whose from does not hold reads nothing
    own = {"type": "Client Meeting", "cliente": "Acme", "client": "Beta", "ingerido": True, "distillation_status": "pending"}
    assert resolve_aliases(r, own) == {"type": "Client Meeting", "client": "Beta", "distillation_status": "pending"}
    assert resolve_aliases(r, {"type": "Term", "ingerido": False}) == {"type": "Term", "ingerido": False}
    assert canonical_type(r, "Reunión con cliente") == "Client Meeting" and canonical_type(None, "X") == "X"
    assert alias_keys(r) == {"cliente", "ingerido"}


_NORMA = ("types:\n  Standard Decision: { extends: Architecture Decision, description: A decision about the standard }\n"
          "aliases:\n  types: { Norma: Standard Decision }\n  fields: { tipo: type }\n")


def test_resolve_aliases_reads_a_local_type_name_written_under_a_local_name_of_the_type_key(tmp_path):
    r = load_profile(_bundle(tmp_path, _NORMA), builtin=_builtin(tmp_path))
    assert r.findings == []
    fm = {"tipo": "Norma", "title": "A norm"}
    assert resolve_aliases(r, fm) == {"type": "Standard Decision", "title": "A norm"}
    assert fm == {"tipo": "Norma", "title": "A norm"}  # the frontmatter is not changed
    for spelled in ({"type": "Standard Decision"}, {"type": "Norma"}, {"tipo": "Standard Decision"}):
        assert resolve_aliases(r, spelled) == {"type": "Standard Decision"}
    # a concept that carries both keys keeps its own `type`, resolved
    assert resolve_aliases(r, {"tipo": "Term", "type": "Norma"}) == {"type": "Standard Decision"}
    assert resolve_aliases(r, {"tipo": "Norma", "type": "Term"}) == {"type": "Term"}


def test_concept_type_is_the_type_with_every_alias_resolved_and_the_type_as_written_without_a_profile(tmp_path):
    values = "  values: [{ from: { clase: norma }, to: { type: Standard Decision } }]\n"
    r = load_profile(_bundle(tmp_path, _NORMA + values), builtin=_builtin(tmp_path))
    assert r.findings == []
    for fm in ({"type": "Standard Decision"}, {"type": "Norma"}, {"tipo": "Standard Decision"}, {"tipo": "Norma"},
               {"clase": "norma"}):
        assert concept_type(r, fm) == "Standard Decision", fm
    # resolving aliases is not walking `extends`; a type no alias names is itself
    assert concept_type(r, {"tipo": "Term"}) == "Term"
    assert concept_type(r, {"type": "Architecture Decision"}) == "Architecture Decision"
    # no profile: the type as written; no type, or a frontmatter that is no mapping: None
    assert concept_type(None, {"type": "Norma"}) == "Norma" and concept_type(None, {"tipo": "Norma"}) is None
    assert [concept_type(x, fm) for x in (r, None) for fm in ({}, {"title": "T"}, None, ["type"], "type")] == [None] * 10


def test_a_value_alias_reads_local_names_in_its_from_and_to(tmp_path):
    """SDR-0027, decision 1: a from written with a local type name or a local name of the type key holds for every
    spelling of the type, and a to that gives a local type name gives the type it stands for."""
    for i, frm in enumerate(("{ type: Norma }", "{ tipo: Norma }", "{ tipo: Standard Decision }", "{ type: Standard Decision }")):
        values = f"  values:\n    - {{ from: {frm}, to: {{ tipo: Norma, tags: [norm] }} }}\n"
        r = load_profile(_bundle(tmp_path / str(i), _NORMA + values), builtin=_builtin(tmp_path / str(i)))
        assert r.findings == [] and r.aliases["values"][0]["from"] == {"type": "Standard Decision"}
        assert r.aliases["values"][0]["to"] == {"type": "Standard Decision", "tags": ["norm"]}
        for spelled in ({"type": "Standard Decision"}, {"type": "Norma"}, {"tipo": "Standard Decision"}, {"tipo": "Norma"}):
            assert resolve_aliases(r, spelled) == {"type": "Standard Decision", "tags": ["norm"]}, (frm, spelled)


def test_a_value_alias_on_a_local_field_name_holds(tmp_path):
    keys = ("aliases:\n  fields: { estado: decision_status }\n"
            "  values: [{ from: { estado: aceptado }, to: { estado: accepted } }]\n")
    r = load_profile(_bundle(tmp_path, keys), builtin=_builtin(tmp_path))
    assert r.findings == []
    fm = {"type": "Architecture Decision", "estado": "aceptado"}
    assert resolve_aliases(r, fm) == {"type": "Architecture Decision", "decision_status": "accepted"}
    assert resolve_aliases(r, {**fm, "estado": "rechazado"})["decision_status"] == "rechazado"


def test_a_value_alias_keeps_the_type_unless_its_to_gives_one(tmp_path):
    """SDR-0027, decision 2: every key of from is removed but the type, removed only when to gives a type."""
    values = ("  values:\n    - { from: { tipo: Norma, clase: vieja }, to: { status: deprecated } }\n"
              "    - { from: { tipo: Norma, clase: rara }, to: { type: Term } }\n")
    r = load_profile(_bundle(tmp_path, _NORMA + values), builtin=_builtin(tmp_path))
    assert r.findings == []
    assert resolve_aliases(r, {"tipo": "Norma", "clase": "vieja"}) == {"type": "Standard Decision", "status": "deprecated"}
    assert resolve_aliases(r, {"type": "Norma", "clase": "rara"}) == {"type": "Term"}
    ingerido = load_profile(_bundle(tmp_path / "i", "aliases:\n  values: [{ from: { ingerido: true }, to: { "
                                                    "distillation_status: distilled } }]\n"), builtin=_builtin(tmp_path / "i"))
    assert resolve_aliases(ingerido, {"type": "Knowledge Fragment", "ingerido": True}) == {
        "type": "Knowledge Fragment", "distillation_status": "distilled"}


def test_a_value_alias_that_can_never_hold_is_invalid_and_two_that_read_alike_are_duplicates(tmp_path):
    """SDR-0027, decision 3."""
    values = ("  values:\n    - { from: { tipo: Norma, type: Policy }, to: { tags: [x] } }\n"
              "    - { from: { clase: a }, to: { tipo: Term, type: Policy } }\n"
              "    - { from: { tipo: Norma, type: Standard Decision }, to: { tags: [same] } }\n"
              "    - { from: { type: Norma }, to: { tags: [y] } }\n")
    r = load_profile(_bundle(tmp_path, _NORMA + values), builtin=_builtin(tmp_path))
    got = [(f["code"], f["message"]) for f in r.findings]
    assert got == [
        ("PROFILE_INVALID", 'value alias {"tipo": "Norma", "type": "Policy"}: its from names \'tipo: Norma\' and '
                            "'type: Policy' both name type, with different values, so it can never hold"),
        ("PROFILE_INVALID", 'value alias {"clase": "a"}: its to names \'tipo: Term\' and \'type: Policy\' both name '
                            "type, with different values, so it can never hold"),
        ("PROFILE_DUPLICATE_ID", 'value alias {"type": "Norma"} declared by base/profile.md and by base/profile.md, '
                                 'read as {"type": "Standard Decision"}')]
    assert [va["to"] for va in r.aliases["values"]] == [{"tags": ["same"]}]


def test_a_type_alias_in_a_family_a_rule_or_a_validator_stands_for_the_declared_type(tmp_path):
    own = (_OWN.replace("types: [Term, Knowledge Fragment]", "types: [Term, Reunión con cliente]")
           .replace("when: { type: Client Meeting,", "when: { type: Reunión con cliente,")
           + "validator:\n  - { name: meetings, types: [Reunión con cliente], command: \"true\" }\n")
    r = load_profile(_bundle(tmp_path, own), builtin=_builtin(tmp_path))
    assert r.findings == []
    assert r.families["/base/clients/"]["types"] == ["Term", "Client Meeting"]
    assert r.rules[-1]["when"] == {"type": "Client Meeting", "distillation_status": "distilled"}
    assert r.validators[0]["types"] == ["Client Meeting"]
    assert "Client Meeting" in in_force(r, "/base/clients/")["types_allowed"]


_FRAGMENTO = "aliases:\n  types: { Fragmento: Knowledge Fragment }\n"


def test_a_type_alias_as_a_by_type_key_stands_for_the_declared_type(tmp_path):
    r = load_profile(_bundle(tmp_path / "v", _FRAGMENTO + "by_type:\n  Fragmento: { values: { distillation_status: [archived] } }\n"),
                     builtin=_builtin(tmp_path))
    assert r.findings == [] and list(r.by_type) == ["Knowledge Fragment"]
    vals = concept_force(r, "Knowledge Fragment", "/fragments/f.md")["fields"]["distillation_status"]["values"]
    assert [v["value"] for v in vals] == ["pending", "distilled", "conflict", "archived"] and vals[-1]["source"] == OWN_REL
    r = load_profile(_bundle(tmp_path / "q", _FRAGMENTO + "by_type:\n  Fragmento: { required: [tags] }\n"),
                     builtin=_builtin(tmp_path))
    assert r.findings == [] and _lvl(concept_force(r, "Knowledge Fragment", "/fragments/f.md")["required"]["tags"]) == "error"
    # a local type's alias, and the checks of the declared type: an alias key that loosens is REDEFINED
    sub = "types:\n  Client Meeting: { extends: Knowledge Fragment }\naliases:\n  types: { Reunión: Client Meeting }\n"
    r = load_profile(_bundle(tmp_path / "s", sub + "by_type:\n  Knowledge Fragment: { required: [tags] }\n"
                             "  Reunión: { required: { tags: { level: warn } } }\n"), builtin=_builtin(tmp_path))
    assert _one(r, "PROFILE_REDEFINED")["message"] == "by_type.Reunión: lowers 'tags' from error (by base/profile.md) to warn"
    f = _one(_extending(tmp_path / "e", "by_type:\n  Knowledge Fragment: { required: [tags] }\n",
                        _FRAGMENTO + "by_type:\n  Fragmento: { required: { tags: false } }\n"), "PROFILE_REDEFINED")
    assert f["message"] == f"by_type.Fragmento: makes 'tags' optional, required by {_SHARED_REL}"


def test_an_alias_and_its_declared_name_in_one_by_type_are_one_entry(tmp_path):
    """One layer, one type: the parts join; they are one declaration, so a key they set apart is REDEFINED."""
    both = (_FRAGMENTO + "by_type:\n  Knowledge Fragment: { required: [tags], values: { distillation_status: [archived] } }\n"
            "  Fragmento: { required: [participants], forbidden: { x: { reason: r } }, values: { distillation_status: [held] } }\n")
    r = load_profile(_bundle(tmp_path / "ok", both), builtin=_builtin(tmp_path))
    assert r.findings == [] and list(r.by_type) == ["Knowledge Fragment"]
    force = concept_force(r, "Knowledge Fragment", "/fragments/f.md")
    assert set(force["required"]) >= {"tags", "participants"} and "x" in force["forbidden"]
    assert [v["value"] for v in force["fields"]["distillation_status"]["values"]][-2:] == ["archived", "held"]
    same = _FRAGMENTO + "by_type:\n  Knowledge Fragment: { required: [tags] }\n  Fragmento: { required: [tags] }\n"
    assert load_profile(_bundle(tmp_path / "same", same), builtin=_builtin(tmp_path)).findings == []
    msg = "by_type.Knowledge Fragment and by_type.Fragmento name the same type 'Knowledge Fragment' and disagree on {}"
    for n, (a, b, what) in enumerate([
            ("{ required: [tags] }", "{ required: { tags: { level: warn } } }", "required 'tags'"),
            ("{ required: { tags: { level: warn } } }", "{ required: [tags] }", "required 'tags'"),
            ("{ required: [tags] }", "{ required: { tags: false } }", "required 'tags'"),
            ("{ fixed: { okf_lang: { value: en } } }", "{ fixed: { okf_lang: { value: es } } }", "fixed 'okf_lang'")]):
        own = _FRAGMENTO + f"by_type:\n  Knowledge Fragment: {a}\n  Fragmento: {b}\n"
        f = _one(load_profile(_bundle(tmp_path / str(n), own), builtin=_builtin(tmp_path)), "PROFILE_REDEFINED")
        assert (f["path"], f["message"]) == (OWN_REL, msg.format(what)), (a, b)


_SHARED_Q = "questions:\n  - { question: \"Who owns each runbook?\", field: Runbook.owner }\n"
_OWN_Q = ("extends: [/base/shared/profile.md]\n"
          "questions:\n  - { question: \"How is the product deployed?\", concept: /base/architecture/deployment.md }\n")


def _questions_bundle(tmp_path: Path) -> Path:
    return _bundle(tmp_path, _OWN_Q, extra={"base/shared/profile.md": _profile_doc(_SHARED_Q)})


def test_in_force_lists_the_questions_of_the_bundles_own_layer(tmp_path):
    r = load_profile(_bundle(tmp_path, _OWN_Q.split("\n", 1)[1]), builtin=_builtin(tmp_path))
    assert r.findings == []
    assert in_force(r)["questions"] == [{"question": "How is the product deployed?",
                                         "concept": "/base/architecture/deployment.md", "source": OWN_REL}]


def test_in_force_composes_the_questions_of_an_extended_layer_before_the_bundles_own(tmp_path):
    r = load_profile(_questions_bundle(tmp_path), builtin=_builtin(tmp_path))
    assert r.findings == []
    assert [(q["question"], q["source"]) for q in in_force(r)["questions"]] == [
        ("Who owns each runbook?", "base/shared/profile.md"), ("How is the product deployed?", OWN_REL)]
    # questions are not scoped to a path: the same list at any path
    assert in_force(r, "/base/questions/")["questions"] == in_force(r)["questions"]


def test_a_question_mapped_to_a_field_or_to_a_concept_keeps_its_target_in_text_and_json(tmp_path):
    r = load_profile(_questions_bundle(tmp_path), builtin=_builtin(tmp_path))
    by_field, by_concept = in_force(r)["questions"]
    assert by_field == {"question": "Who owns each runbook?", "field": "Runbook.owner", "source": "base/shared/profile.md"}
    assert by_concept["concept"] == "/base/architecture/deployment.md" and "field" not in by_concept
    out = format_in_force(in_force(r))
    assert "question Who owns each runbook? → field Runbook.owner  [base/shared/profile.md]" in out
    assert "question How is the product deployed? → concept /base/architecture/deployment.md  [base/profile.md]" in out
    assert json.loads(json.dumps(in_force(r), default=str))["questions"][0]["field"] == "Runbook.owner"


def test_a_question_mapped_with_local_names_is_in_force_with_the_declared_type_and_field(tmp_path):
    own = _OWN + "questions:\n  - { question: \"Which client was each meeting with?\", field: Reunión con cliente.cliente }\n"
    r = load_profile(_bundle(tmp_path, own), builtin=_builtin(tmp_path))
    assert r.findings == []
    q = in_force(r)["questions"][-1]
    assert q["field"] == "Client Meeting.client" and q["field_as_written"] == "Reunión con cliente.cliente"
    assert ("question Which client was each meeting with? → field Client Meeting.client "
            "(written Reunión con cliente.cliente)") in format_in_force(in_force(r))


_MAP_FIELDS = ("types:\n  Site Visit:\n    extends: Knowledge Fragment\n    fields:\n"
               "      site: { type: map, keys: { name: { type: string, required: true }, floor: { type: integer } } }\n"
               "      photos: { type: list, of: map, level: warn, keys: { file: { type: path, required: true }, "
               "kind: { type: enum, values: [jpg, png] } } }\n")


def test_a_map_field_declares_scalar_keys_one_level_deep(tmp_path):
    r = load_profile(_bundle(tmp_path / "ok", _MAP_FIELDS), builtin=_builtin(tmp_path))
    assert r.findings == []
    photos = type_in_force(r, "Site Visit")["fields"]["photos"]
    assert photos["of"] == "map" and photos["keys"]["file"] == {"type": "path", "required": True}
    m = "types:\n  T:\n    fields:\n      f: { type: map, keys: { k: %s } }\n"
    cases = {
        "a map without keys": "types:\n  T:\n    fields:\n      f: { type: map }\n",
        "a list of map without keys": "types:\n  T:\n    fields:\n      f: { type: list, of: map }\n",
        "keys on a string": "types:\n  T:\n    fields:\n      f: { type: string, keys: { k: { type: string } } }\n",
        "a key that is a map": m % "{ type: map, keys: { x: { type: string } } }",
        "a key that is a list": m % "{ type: list, of: string }",
        "a key with its own level": m % "{ type: string, level: warn }",
        "a key with its own code": m % "{ type: string, code: X }",
        "a key of an unknown type": m % "{ type: text }",
        "a key whose required is a map": m % "{ type: string, required: { level: warn } }",
        "an enum key without values": m % "{ type: enum }",
        "a key that is not a map": m % "string",
    }
    for n, (case, own) in enumerate(cases.items()):
        f = _one(load_profile(_bundle(tmp_path / str(n), own), builtin=_builtin(tmp_path)), "PROFILE_INVALID")
        assert f["path"] == OWN_REL and "types.T.fields.f" in f["message"], (case, f)


def test_changing_the_keys_of_an_inherited_map_field_is_redefined(tmp_path):
    own = (_MAP_FIELDS + "by_type:\n  Site Visit: { fields: { site: { type: map, keys: "
           "{ name: { type: string, required: true }, room: { type: string } } } } }\n")
    f = _one(load_profile(_bundle(tmp_path, own), builtin=_builtin(tmp_path)), "PROFILE_REDEFINED")
    assert "declares field 'site' again" in f["message"] and "changes its keys" in f["message"], f


def test_in_force_lists_the_keys_of_a_map_field(tmp_path):
    r = load_profile(_bundle(tmp_path, _MAP_FIELDS), builtin=_builtin(tmp_path))
    out = format_in_force(in_force(r))
    assert "  field site: map {name: string (required), floor: integer}, level error  [base/profile.md]" in out
    assert "  field photos: list of map {file: path (required), kind: enum}, level warn  [base/profile.md]" in out
    data = json.loads(json.dumps(in_force(r), default=str))
    assert data["types"]["Site Visit"]["fields"]["site"]["keys"]["name"] == {"type": "string", "required": True}


def test_the_shipped_builtin_profile_declares_material_and_repository_as_maps():
    import pytest

    if not BUILTIN_PATH.is_file():
        pytest.skip("okf-standard's profiles/ not beside this script")
    fields = type_in_force(load_profile(Path("/nonexistent"), read_own=False), "Knowledge Fragment")["fields"]
    material, repository = fields["material"], fields["repository"]
    assert (material["type"], material["of"], material["code"], material["level"]) == ("list", "map", "BAD_MATERIAL",
                                                                                         "warn")
    assert {k: (d["type"], d["required"]) for k, d in material["keys"].items()} == {
        "path": ("string", True), "sha256": ("string", True)}
    assert (repository["type"], repository["code"], repository["level"]) == ("map", "BAD_REPOSITORY", "warn")
    assert {k: (d["type"], d["required"]) for k, d in repository["keys"].items()} == {
        "url": ("string", True), "commit": ("string", True)}
    assert "material" not in type_in_force(load_profile(Path("/nonexistent"), read_own=False), "Knowledge Fragment")[
        "required"]



def test_the_shipped_builtin_profile_declares_decision_mode_as_an_optional_enum_at_warn():
    import pytest

    if not BUILTIN_PATH.is_file():
        pytest.skip("okf-standard's profiles/ not beside this script")
    fragment = type_in_force(load_profile(Path("/nonexistent"), read_own=False), "Knowledge Fragment")
    d = fragment["fields"]["decision_mode"]
    assert (d["type"], [x["value"] for x in d["values"]], d["level"], d["code"]) == (
        "enum", ["ask", "return"], "warn", "BAD_DECISION_MODE")
    assert "decision_mode" not in fragment["required"]

# --- kinds (standard §2.2, SDR-0024) ---
_KINDS = ("kinds:\n"
          "  Request: { extends: Operational Bundle, description: A request, directory: requests/, states: [in-review] }\n"
          "  Urgent Request: { extends: Request, description: An urgent one, directory: urgent/, states: [escalated] }\n"
          "  Release: { extends: Operational Bundle, description: A release, directory: releases/, holds: [Request] }\n")


def test_the_shipped_builtin_profile_declares_the_abstract_operational_kind():
    r = load_profile(Path("/nonexistent"), read_own=False)
    assert list(r.kinds) == [OPERATIONAL] and not r.findings
    assert kind_in_force(r, OPERATIONAL)["states"] == ["open", "closed"] and operational_kinds(r) == []


def test_kinds_inherit_states_and_holds_and_only_kinds_with_a_directory_have_instances(tmp_path):
    r = load_profile(_bundle(tmp_path, _KINDS))
    assert not r.findings, r.findings
    assert operational_kinds(r) == ["Request", "Urgent Request", "Release"]
    assert kind_in_force(r, "Urgent Request")["states"] == ["open", "in-review", "escalated", "closed"]
    assert kind_in_force(r, "Release")["holds"] == ["Request"] and kind_in_force(r, "Request")["holds"] == []
    assert in_force(r)["kinds"]["Release"]["directory"] == "releases/"
    assert "kind Release extends Operational Bundle in releases/: states open → closed, holds Request" in \
        format_in_force(in_force(r))


def test_each_breach_of_the_kinds_schema_is_profile_invalid(tmp_path):
    bad = ("kinds:\n"
           "  A: { extends: Operational Bundle, directory: base/ }\n"
           "  B: { extends: Operational Bundle, directory: Bees }\n"
           "  C: { extends: Operational Bundle, directory: cs/, states: [open, waiting] }\n"
           "  D: { extends: Operational Bundle, directory: ds/, color: red }\n"
           "  Domain Bundle: { extends: Operational Bundle }\n")
    msgs = [f["message"] for f in load_profile(_bundle(tmp_path, bad)).findings]
    assert {f.split(":")[0] for f in msgs} >= {"kinds.A.directory", "kinds.B.directory", "kinds.C.states", "kinds.D",
                                               "kinds.Domain Bundle"}, msgs


def test_kinds_compose_one_id_one_directory_declared_targets(tmp_path):
    bad = ("kinds:\n"
           "  Request: { extends: Operational Bundle, directory: requests/, holds: [Ghost] }\n"
           "  Ticket: { extends: Operational Bundle, directory: requests/ }\n"
           "  Orphan: { extends: Nothing, directory: orphans/ }\n"
           "  Loose: { directory: loose/ }\n"
           "  Term: { extends: Operational Bundle, directory: terms/ }\n")
    r = load_profile(_bundle(tmp_path, bad))
    got = sorted((f["code"], f["message"]) for f in r.findings)
    assert ("PROFILE_DUPLICATE_ID", "kind 'Term' is named like a type declared by built-in") in got
    msgs = " | ".join(m for _, m in got)
    for frag in ("holds 'Ghost'", "share the directory requests/", "extends 'Nothing'", "'Loose' must extend"):
        assert frag in msgs, msgs


def test_an_operational_bundle_reuses_the_domain_layers_and_may_not_declare_kinds(tmp_path):
    domain = load_profile(_bundle(tmp_path / "d", _KINDS))
    inst = _bundle(tmp_path / "i", "kinds:\n  X: { extends: Operational Bundle, directory: xs/ }\n")
    r = load_profile(inst, domain=domain)
    assert [(f["code"], f["path"]) for f in r.findings] == [("PROFILE_INVALID", OWN_REL)]
    assert "Request" in r.kinds and "X" not in r.kinds and r.has_own
    plain = load_profile(_bundle(tmp_path / "p"), domain=domain)
    assert not plain.findings and plain.sources == domain.sources and plain.has_own


if __name__ == "__main__":
    if "--test" in sys.argv[1:]:
        from okf_common import run_tests

        sys.exit(run_tests(__file__, [a for a in sys.argv[1:] if a != "--test"]))
    sys.exit(main())
