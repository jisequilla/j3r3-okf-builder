"""Shared utilities for the OKF tools of the okf-builder plugin.

Requires PyYAML. The entry scripts declare it in PEP 723 metadata, so
`uv run <script>.py` installs it; plain `python3` works where it is installed.
"""
from __future__ import annotations

import bisect
import errno
import os
import re
import string
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    sys.stderr.write(
        "okf: PyYAML is missing; run the script with `uv run <script>.py` "
        "or install it with `pip install pyyaml`\n"
    )
    raise SystemExit(2)

RESERVED = {"index.md", "log.md"}
PROFILE_20 = "knowledge/2.0"
PROFILE_30 = "knowledge/3.0"
FRAGMENTS_DIR, BASE_DIR, PROJECTIONS_DIR = "fragments", "base", "projections"
LAYER_DIRS = (FRAGMENTS_DIR, BASE_DIR, PROJECTIONS_DIR)
ISO_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2})$"
)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ACTOR_RE = re.compile(r"^(human:[^\s/]+|process:[^\s/]+|[^\s/:]+/[^\s/]+)$")
KEBAB_RE = re.compile(r"^(ADR-\d{4}-)?[a-z0-9]+(-[a-z0-9]+)*\.md$")
VALID_STATUS = {"draft", "stable", "deprecated"}


def run_tests(script: str, argv: list[str]) -> int:
    """Run the pytest functions in `script`; `argv` holds extra pytest arguments."""
    try:
        import pytest
    except ImportError:
        sys.stderr.write("okf: pytest is missing; run the tests with `uv run --with pytest <script>.py --test`\n")
        return 2
    return pytest.main([script, "-q", "-p", "no:cacheprovider", *argv])


def parse_yaml(text: str) -> dict:
    data = yaml.safe_load(text)
    return data if isinstance(data, dict) else {}


# --------------------------------------------------------------------------
# Documents
# --------------------------------------------------------------------------
@dataclass
class Doc:
    path: Path
    rel: str  # path relative to the bundle, with /
    frontmatter: dict | None
    body: str
    fm_error: str | None = None
    has_fm_block: bool = False
    unreadable: str | None = None  # why the file cannot be read as UTF-8 (read_problem); frontmatter and body are empty

    @property
    def is_reserved(self) -> bool:
        return self.path.name in RESERVED

    @property
    def concept_id(self) -> str:
        return self.rel[:-3] if self.rel.endswith(".md") else self.rel


def split_frontmatter(text: str) -> tuple[str | None, str]:
    if not text.startswith("---"):
        return None, text
    lines = text.splitlines()
    if lines[0].strip() != "---":
        return None, text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "\n".join(lines[1:i]), "\n".join(lines[i + 1 :])
    return None, text


def read_problem(path: Path, e: Exception) -> str:
    """Why reading path as UTF-8 raised e, in words that never hold the path: a symbolic-link loop, a symbolic link to
    nothing, not UTF-8, or the system's reason."""
    if isinstance(e, UnicodeDecodeError):
        return f"not UTF-8 (byte {e.object[e.start]:#04x} at offset {e.start})"
    if getattr(e, "errno", None) == errno.ELOOP:
        return "a symbolic-link loop"
    if path.is_symlink() and isinstance(e, FileNotFoundError):
        return "a symbolic link to nothing"
    return getattr(e, "strerror", None) or type(e).__name__


def read_text(path: Path) -> tuple[str | None, str | None]:
    """(the text of path read as UTF-8, None) or (None, read_problem) when it cannot be read."""
    try:
        return path.read_text(encoding="utf-8"), None
    except (OSError, UnicodeDecodeError) as e:
        return None, read_problem(path, e)


def resolved(path: Path) -> Path:
    """path.resolve(), or, for a path whose symbolic links loop (RuntimeError on Python 3.12), its directory resolved
    with its own name: a key that never raises."""
    try:
        return path.resolve()
    except (OSError, RuntimeError):
        return path.parent.resolve() / path.name


def load_doc(bundle: Path, path: Path) -> Doc:
    rel = path.relative_to(bundle).as_posix()
    text, problem = read_text(path)
    if text is None:
        return Doc(path, rel, None, "", unreadable=problem)
    raw, body = split_frontmatter(text)
    if raw is None:
        return Doc(path, rel, None, body, None, False)
    try:
        fm = parse_yaml(raw)
        return Doc(path, rel, fm, body, None, True)
    except Exception as e:  # noqa: BLE001
        return Doc(path, rel, None, body, str(e), True)


def walk_bundle(bundle: Path) -> list[Doc]:
    """Every .md of the bundle; hidden dirs and the root projections/ (not OKF, SDR-0012) are skipped."""
    docs = []
    for root, dirs, files in os.walk(bundle):
        at_root = Path(root) == bundle
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and not (at_root and d == PROJECTIONS_DIR))
        for f in sorted(files):
            if f.endswith(".md"):
                docs.append(load_doc(bundle, Path(root) / f))
    return docs


OKFIGNORE = ".okfignore"


def _glob_re(pat: str) -> str:
    """A gitignore glob as a regex over a whole path: '**' crosses '/', '*' and '?' do not, [...] is a class."""
    out, i = "", 0
    while i < len(pat):
        if pat.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pat.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pat[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif pat[i] == "?":
            out, i = out + "[^/]", i + 1
        elif pat[i] == "[" and "]" in pat[i + 2:]:
            j = pat.index("]", i + 2)
            body = pat[i + 1:j]
            out, i = out + "[" + ("^" + body[1:] if body[:1] == "!" else body).replace("\\", "\\\\") + "]", j + 1
        else:
            out, i = out + re.escape(pat[i]), i + 1
    return out


@dataclass
class OkfIgnore:
    """The .okfignore of a bundle root: gitignore-style globs, one per line, matched against paths from the root.

    A blank line or one that starts with '#' is skipped; '\\#' and '\\!' stand for a literal first character.
    '!' re-includes what an earlier line excluded; a trailing '/' matches directories only; a pattern with a '/'
    other than a trailing one is anchored at the root (a leading '/' only anchors), one without matches a name at
    any depth; '**' crosses directories. The last matching line wins. As in git, a file under an excluded
    directory cannot be re-included: the directory is never entered."""
    rules: list[tuple[re.Pattern, bool, bool]] = field(default_factory=list)  # (regex, negated, directories only)

    @classmethod
    def parse(cls, text: str) -> "OkfIgnore":
        rules = []
        for line in text.splitlines():
            line = line.rstrip()
            if not line or line.startswith("#"):
                continue
            neg = line.startswith("!")
            if neg or line.startswith("\\"):
                line = line[1:]
            dir_only = line.endswith("/")
            line = line.rstrip("/")
            if not line:
                continue
            anchored = "/" in line
            rx = _glob_re(line.lstrip("/"))
            rules.append((re.compile(("" if anchored else "(?:.*/)?") + rx + r"\Z"), neg, dir_only))
        return cls(rules)

    @classmethod
    def load(cls, bundle: Path) -> "OkfIgnore":
        f = bundle / OKFIGNORE
        return cls.parse(f.read_text(encoding="utf-8")) if f.is_file() else cls()

    def match(self, rel: str, is_dir: bool) -> bool:
        hit = False
        for rx, neg, dir_only in self.rules:
            if (is_dir or not dir_only) and rx.match(rel):
                hit = not neg
        return hit


def okf_shaped(doc: Doc) -> bool:
    """A Markdown file that reads as an OKF document: frontmatter with a key of the spec (SPEC_KEYS: type, title,
    description, generated, verified, sources, status, tags, stale_after, resource, timestamp...), or one that
    cannot be parsed. A concept that lost its type and its title keeps NO_TYPE, a broken one its BAD_YAML."""
    if not doc.has_fm_block:
        return False
    return doc.frontmatter is None or bool(SPEC_KEYS & set(doc.frontmatter))


@dataclass
class Scan:
    """What a linter reads of a bundle (scan_bundle): its documents, and what it leaves out and why."""
    docs: list[Doc]
    ignored: list[str] = field(default_factory=list)  # paths .okfignore excludes; a directory ends with '/'
    nested: list[str] = field(default_factory=list)  # directories whose index.md declares okf_version, with '/'
    reserved: list[str] = field(default_factory=list)  # paths .okfignore matches but cannot exclude (reserved_path)
    not_okf: list[tuple[str, int]] = field(default_factory=list)  # (directory with '/', its Markdown files)
    unreadable: list[str] = field(default_factory=list)  # paths of docs that cannot be read (Doc.unreadable)

    def excluded(self, bundle: Path) -> set[Path]:
        """The resolved paths left out: the ignored files and directories, the nested bundles, the non-OKF directories."""
        rels = [*self.ignored, *self.nested, *(d for d, _ in self.not_okf)]
        return {resolved(bundle / r.rstrip("/")) for r in rels}


PROFILE_REL = f"{BASE_DIR}/profile.md"
# The reserved files of the root (SDR-0011 decision 3) and the bundle's Domain Profile: .okfignore never excludes them
RESERVED_PATHS = ("index.md", "log.md", "project.md", "conflict-log.md", PROFILE_REL)


def reserved_path(rel: str) -> bool:
    """A file .okfignore cannot exclude: one of RESERVED_PATHS, or the index.md of any directory."""
    return rel in RESERVED_PATHS or rel.endswith("/index.md")


def scan_bundle(bundle: Path) -> Scan:
    """The documents walk_bundle reads, less three things a linter does not judge as part of the bundle:
    the paths .okfignore matches, a nested bundle (a subdirectory other than a root layer whose index.md declares
    its own okf_version, skipped as a whole), and a non-OKF directory (one that is not the root nor a root layer,
    has no index.md, and whose Markdown files all lack OKF frontmatter: okf_shaped). A directory that mixes OKF
    documents and plain files keeps every file. A match of .okfignore on a reserved_path, or on base/ while it
    holds base/profile.md, is not excluded: it is read as usual and listed under reserved. A document that cannot be
    read (Doc.unreadable) stays in docs and is listed under unreadable."""
    ign = OkfIgnore.load(bundle)
    sc = Scan([])
    for root, dirs, files in os.walk(bundle):
        here = Path(root)
        at_root = here == bundle
        prefix = "" if at_root else here.relative_to(bundle).as_posix() + "/"
        keep = []
        for d in sorted(dirs):
            if d.startswith(".") or (at_root and d == PROJECTIONS_DIR):
                continue
            layer_dir = at_root and d in LAYER_DIRS
            if ign.match(prefix + d, True):
                if not (prefix + d + "/" + "profile.md" == PROFILE_REL and (here / PROFILE_REL).is_file()):
                    sc.ignored.append(prefix + d + "/")
                    continue
                sc.reserved.append(prefix + d + "/")
            if not layer_dir and declared_version(here / d) is not None:
                sc.nested.append(prefix + d + "/")
            else:
                keep.append(d)
        dirs[:] = keep
        found = []
        for f in sorted(files):
            if ign.match(prefix + f, False):
                if not reserved_path(prefix + f):
                    sc.ignored.append(prefix + f)
                    continue
                sc.reserved.append(prefix + f)
            if f.endswith(".md"):
                found.append(load_doc(bundle, here / f))
        candidate = not at_root and not (here.parent == bundle and here.name in LAYER_DIRS) and "index.md" not in files
        if candidate and found and not any(okf_shaped(d) for d in found):
            sc.not_okf.append((prefix, len(found)))
            continue
        sc.docs += found
        sc.unreadable += [d.rel for d in found if d.unreadable is not None]
    return sc


# --------------------------------------------------------------------------
# Body sections and placeholder text (SECTION_EMPTY in okf_lint, the project.md okf_init writes)
# --------------------------------------------------------------------------
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
PLACEHOLDER_RE = re.compile(r"\{\{[^{}]*\}\}")
LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.*?)\s*$")
TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)*\|?\s*$")


@dataclass
class Section:
    level: int  # 1 for '#', 2 for '##'
    title: str
    line: int  # index of the heading in the body's lines
    end: int  # index of the next heading of the same or a higher level, or the number of lines

    @property
    def heading(self) -> str:
        return "#" * self.level + " " + self.title


@dataclass
class BodyLine:
    code: bool  # a code fence line or a line inside one
    in_comment: bool  # the line starts inside an HTML comment
    text: str  # the line without its parts inside HTML comments (a code line is kept whole)


def scan_body(lines: list[str]) -> list[BodyLine]:
    """Each line of a body read as Markdown: inside a code fence or not (a fence opened by n backticks or tildes
    closes only on a line of at least n of the same character and nothing else), and outside a fence, what of it
    lies outside HTML comments, which may span lines."""
    out: list[BodyLine] = []
    fence: tuple[str, int] | None = None
    in_comment = False
    for line in lines:
        if fence is not None:
            m = FENCE_RE.match(line)
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1] and not m.group(2).strip():
                fence = None
            out.append(BodyLine(True, False, line))
            continue
        m = None if in_comment else FENCE_RE.match(line)
        if m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
            fence = (m.group(1)[0], len(m.group(1)))
            out.append(BodyLine(True, False, line))
            continue
        starts_in, visible, pos = in_comment, [], 0
        while True:
            if in_comment:
                end = line.find("-->", pos)
                if end < 0:
                    break
                in_comment, pos = False, end + 3
            else:
                start = line.find("<!--", pos)
                if start < 0:
                    visible.append(line[pos:])
                    break
                visible.append(line[pos:start])
                in_comment, pos = True, start + 4
        out.append(BodyLine(False, starts_in, "".join(visible)))
    return out


def body_sections(lines: list[str]) -> list[Section]:
    """The '#' to '######' headings of a body, outside code fences and HTML comments; a section runs to the next
    heading of the same or a higher level, so a '#' section holds its '##' subsections."""
    heads = []
    for i, (line, b) in enumerate(zip(lines, scan_body(lines))):
        m = None if b.code or b.in_comment else HEADING_RE.match(line)
        if m:
            heads.append((i, len(m.group(1)), m.group(2).strip()))
    out = []
    for n, (i, level, title) in enumerate(heads):
        end = next((j for j, lv, _ in heads[n + 1:] if lv <= level), len(lines))
        out.append(Section(level, title, i, end))
    return out


def table_cells(line: str) -> list[str] | None:
    """The cells of a Markdown table row, or None when the line is not one."""
    s = line.strip()
    if not s.startswith("|"):
        return None
    return [c.strip() for c in s.strip("|").split("|")]


def _is_placeholder(text: str) -> bool:
    """The whole text is one {{...}} placeholder, so not one inside a backtick span or after '$' (${{ secrets.X }})."""
    return bool(PLACEHOLDER_RE.fullmatch(text.strip()))


def template_placeholder_line(line: str) -> bool:
    """A template placeholder left unfilled: a line whose whole text, or a list item whose whole text, is a {{...}}
    placeholder, or a table row whose cells after the first are all empty or {{...}} placeholders (PLACEHOLDER_LEFT in
    okf_lint). A line with a link is never one, nor is a table's separator row; a header row is told apart by
    placeholder_rows, which sees the next line."""
    if inline_links(line) or TABLE_SEP_RE.match(line):
        return False
    if _is_placeholder(line):
        return True
    m = LIST_ITEM_RE.match(line)
    if m and _is_placeholder(m.group(1)):
        return True
    cells = table_cells(line)
    return cells is not None and len(cells) > 1 and all(not c or _is_placeholder(c) for c in cells[1:])


def placeholder_line(line: str) -> bool:
    """Template text left unfilled: a template placeholder (template_placeholder_line), or a list item whose text is
    '...' or ends with ': ...'. A line with a link is never placeholder."""
    if template_placeholder_line(line):
        return True
    m = None if inline_links(line) else LIST_ITEM_RE.match(line)
    return bool(m and (m.group(1) == "..." or m.group(1).endswith(": ...")))


def placeholder_rows(lines: list[str], test=placeholder_line) -> tuple[list[int], list[str]]:
    """A stretch of a body read line by line, its parts inside HTML comments left out: the indexes of the lines test
    calls placeholder text, and the lines that are content (neither blank, nor headings, nor placeholder text). A
    table's header row and separator row are content, and so is each line of a code fence."""
    scanned = scan_body(lines)
    text = [b.text for b in scanned]
    placeholders, content = [], []
    for i, (line, b) in enumerate(zip(text, scanned)):
        if b.code:
            content.append(line)
            continue
        if not line.strip() or (not b.in_comment and HEADING_RE.match(line)):
            continue
        header = table_cells(line) is not None and i + 1 < len(text) and bool(TABLE_SEP_RE.match(text[i + 1]))
        if not header and test(line):
            placeholders.append(i)
        else:
            content.append(line)
    return placeholders, content


def content_lines(lines: list[str]) -> list[str]:
    """The lines of a stretch of a body that are content: neither blank, nor headings, nor placeholder text, once
    their parts inside HTML comments are left out. A table's header row and separator row are content, and so is
    each line of a code fence."""
    return placeholder_rows(lines)[1]


_ESCAPE_RE = re.compile(r"\\([!-/:-@\[-`{-~])")


def extract_links(body: str) -> list[str]:
    """The target of each inline link and image of a body (inline_links), its backslash escapes resolved
    (`/x\\).md` names `/x).md`)."""
    return [link_target(body, link) for link in inline_links(body)]


def link_target(text: str, link: InlineLink) -> str:
    """The target of an inline link of text, its backslash escapes resolved."""
    return _ESCAPE_RE.sub(r"\1", text[link.start:link.end])


# --------------------------------------------------------------------------
# Inline links as CommonMark defines them: the one reading of a link of every script
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class InlineLink:
    start: int  # text[start:end] is the target as written, without the angle brackets of a <target>
    end: int
    image: bool  # ![text](target)


@dataclass(frozen=True)
class LinkSpan:
    start: int  # text[start:end] is the whole link, from its '[' (its '!' for an image) to its closing ')'
    end: int
    text_start: int  # text[text_start:text_end] is the link text, without its brackets
    text_end: int
    target: InlineLink


_PUNCT = frozenset(string.punctuation)
_BLANK_LINE_RE = re.compile(r"(?:\r\n|\n|\r(?!\n))[ \t]*(?=[\r\n])")


def _escaped(text: str, i: int, limit: int) -> bool:
    """text[i] is a backslash that escapes the ASCII punctuation character after it."""
    return text[i] == "\\" and i + 1 < limit and text[i + 1] in _PUNCT


def _after_code_span(text: str, i: int, limit: int) -> int:
    """i is at a run of backticks: the index after the run of the same length that closes the code span, or after
    the opening run when none closes it before limit."""
    n = i
    while n < limit and text[n] == "`":
        n += 1
    j = n
    while True:
        j = text.find("`", j, limit)
        if j < 0:
            return n
        k = j
        while k < limit and text[k] == "`":
            k += 1
        if k - j == n - i:
            return k
        j = k


def _link_text_end(text: str, i: int, limit: int) -> int:
    """i is just after the '[' of a link text: the index of the ']' that closes it, or -1. Brackets inside it are
    balanced or escaped, and a code span is read whole."""
    depth = 1
    while i < limit:
        c = text[i]
        if _escaped(text, i, limit):
            i += 2
            continue
        if c == "`":
            i = _after_code_span(text, i, limit)
            continue
        if c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _after_space(text: str, i: int, limit: int) -> int:
    """The index after spaces, tabs and at most one line ending."""
    while i < limit and text[i] in " \t":
        i += 1
    if i < limit and text[i] in "\r\n":
        i += 2 if text.startswith("\r\n", i) else 1
        while i < limit and text[i] in " \t":
            i += 1
    return i


def _link_tail(text: str, i: int, limit: int) -> tuple[int, int, int] | None:
    """i is just after the '(' that follows a link text: (target start, target end, index after the closing ')'),
    or None when what follows is not a target, an optional title and a ')'."""
    i = _after_space(text, i, limit)
    if i < limit and text[i] == "<":
        j = i + 1
        while j < limit and text[j] not in "<>\r\n":
            j += 2 if _escaped(text, j, limit) else 1
        if j >= limit or text[j] != ">":
            return None
        start, end, i = i + 1, j, j + 1
    else:
        start, depth = i, 0
        while i < limit:
            c = text[i]
            if _escaped(text, i, limit):
                i += 2
                continue
            if c <= " " or c == "\x7f":
                break
            if c == "(":
                depth += 1
            elif c == ")":
                if depth == 0:
                    break
                depth -= 1
            i += 1
        if depth:
            return None
        end = i
    j = _after_space(text, i, limit)
    if i < j < limit and text[j] in "\"'(":
        opener = text[j]
        closer = ")" if opener == "(" else opener
        k = j + 1
        while k < limit and text[k] != closer:
            if _escaped(text, k, limit):
                k += 2
                continue
            if opener == "(" and text[k] == "(":
                return None
            k += 1
        if k >= limit:
            return None
        j = _after_space(text, k + 1, limit)
    return (start, end, j + 1) if j < limit and text[j] == ")" else None


def inline_links(text: str) -> list[InlineLink]:
    """The inline links and images of a Markdown text as CommonMark defines them, in the order of their targets:
    `[text](target)`, `![text](target)` and a linked image `[![text](inner)](outer)`, which gives both targets. The
    link text has its brackets balanced or escaped and reads a code span whole; the target is written plain (no
    space, its parentheses balanced or escaped) or in angle brackets; a title follows in "...", '...' or (...),
    with escapes; the title and the closing parenthesis may lie on the following line. A `[text](target` that is
    never closed is not a link, nor is a link text or a title that crosses a blank line, an opening bracket that is
    escaped, or a link whose text holds another link (the inner one is the link). A reference-style definition
    (`[ref]: target`) is not an inline link. A link written inside a code span or a fenced code block is read as
    one: the text is not split into blocks."""
    return sorted((span.target for span in _scan_links(text)), key=lambda link: link.start)


def link_spans(text: str) -> list[LinkSpan]:
    """The inline links and images of a Markdown text (inline_links) that no other link holds in its text, in order:
    a linked image `[![text](inner)](outer)` is one span, the outer link, whose text holds the image."""
    out: list[LinkSpan] = []
    for span in sorted(_scan_links(text), key=lambda s: s.start):
        if not out or span.start >= out[-1].end:
            out.append(span)
    return out


def _scan_links(text: str) -> list[LinkSpan]:
    """Every inline link and image of a text, an image inside a link text included (inline_links)."""
    blanks = [m.start() for m in _BLANK_LINE_RE.finditer(text)]

    def scan(i: int, end: int) -> list[LinkSpan]:
        found: list[LinkSpan] = []
        while i < end:
            if _escaped(text, i, end):
                i += 2
                continue
            image = text[i] == "!" and text.startswith("[", i + 1)
            if text[i] != "[" and not image:
                i += 1
                continue
            first = i + image + 1
            k = bisect.bisect_left(blanks, first)
            limit = min(end, blanks[k]) if k < len(blanks) else end
            close = _link_text_end(text, first, limit)
            tail = _link_tail(text, close + 2, limit) if close >= 0 and text.startswith("(", close + 1) else None
            if tail is None or close + 1 >= limit:
                i = first
                continue
            inner = scan(first, close)
            if not image and any(not span.target.image for span in inner):
                found += inner
                i = close + 1
                continue
            found += [*inner, LinkSpan(i, tail[2], first, close, InlineLink(tail[0], tail[1], image))]
            i = tail[2]
        return found

    return scan(0, len(text))


def resolve_link(bundle: Path, doc: Doc, target: str) -> Path | None:
    """Return the on-disk path of an internal link, or None if it is external."""
    if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
        return None
    target = target.split("#", 1)[0]
    if not target:
        return None
    if target.startswith("/"):
        return resolved(bundle / target.lstrip("/"))
    return resolved(doc.path.parent / target)


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def is_iso(ts: Any) -> bool:
    """An ISO 8601 datetime with an explicit offset that names a real moment."""
    if isinstance(ts, datetime):
        return ts.tzinfo is not None
    return to_dt(ts) is not None


def is_iso_date_or_datetime(v: Any) -> bool:
    """A calendar date (YYYY-MM-DD) or an ISO 8601 datetime with an explicit offset."""
    if isinstance(v, datetime):
        return v.tzinfo is not None
    if isinstance(v, date):
        return True
    if isinstance(v, str) and DATE_RE.match(v):
        try:
            date.fromisoformat(v)
        except ValueError:
            return False
        return True
    return is_iso(v)


def to_dt(ts: Any) -> datetime | None:
    if isinstance(ts, datetime):
        return ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)
    if isinstance(ts, str) and ISO_RE.match(ts):
        try:
            return datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def as_list(v: Any) -> list:
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


V02_KEYS = {"generated", "verified", "sources", "status", "stale_after", "usage_window",
            "runtime", "parameters", "computation", "executor", "attester"}
V01_SIGNALS = {"timestamp"}
# the keys every concept may carry: the spec's (OKF v0.1 and v0.2) and those of the standard's §3.1
SPEC_KEYS = frozenset({"type", "title", "description", "resource", "tags", "timestamp"}) | V02_KEYS
CITATIONS_RE = re.compile(r"^#\s+Citations\s*$", re.M)
SUPPORTED_VERSIONS = ("0.1", "0.2")


def _root_key(bundle: Path, key: str) -> str | None:
    idx = bundle / "index.md"
    if not idx.exists():
        return None
    text, _ = read_text(idx)
    raw, _ = split_frontmatter(text or "")
    if raw is None:
        return None
    try:
        v = parse_yaml(raw).get(key)
    except Exception:  # noqa: BLE001
        return None
    return str(v) if v is not None else None


def root_frontmatter(bundle: Path) -> dict:
    """The frontmatter of the bundle's root index.md, or {} when it has none or it cannot be read or parsed."""
    idx = bundle / "index.md"
    if not idx.is_file():
        return {}
    text, _ = read_text(idx)
    raw, _ = split_frontmatter(text or "")
    if raw is None:
        return {}
    try:
        fm = parse_yaml(raw)
    except Exception:  # noqa: BLE001
        return {}
    return fm if isinstance(fm, dict) else {}


def closed_domain_bundle(fm: dict) -> bool:
    """A bundle's root frontmatter declares state: closed although it is a domain bundle (no kind, or kind Domain
    Bundle): only an operational bundle has a state (standard §2.2; okf-lint reports BAD_STATE)."""
    return fm.get("state") == "closed" and fm.get("kind") in (None, "Domain Bundle")


def declared_version(bundle: Path) -> str | None:
    return _root_key(bundle, "okf_version")


def declared_profile(bundle: Path) -> str | None:
    """okf_profile of the root index.md, or None."""
    return _root_key(bundle, "okf_profile")


def knowledge_root(bundle: Path) -> Path:
    """Directory that holds the typed directories: base/ in knowledge/3.0, the bundle root otherwise."""
    return bundle / BASE_DIR if declared_profile(bundle) == PROFILE_30 else bundle


def knowledge_dirs(bundle: Path) -> list[Path]:
    """The typed directories of the bundle (under base/ in knowledge/3.0, at the root in knowledge/2.0)."""
    root = knowledge_root(bundle)
    if not root.is_dir():
        return []
    return [p for p in sorted(root.iterdir()) if p.is_dir() and not p.name.startswith(".")
            and not (root == bundle and p.name in LAYER_DIRS)]


def version_signals(docs: list[Doc]) -> tuple[int, int]:
    """(n concepts with 0.2 signals, n concepts with 0.1 signals)."""
    s02 = s01 = 0
    for d in docs:
        if d.is_reserved or not d.frontmatter:
            continue
        fm = d.frontmatter
        has02 = bool(V02_KEYS & set(fm)) or fm.get("type") == "Attested Computation"
        has01 = bool(V01_SIGNALS & set(fm)) or bool(CITATIONS_RE.search(d.body))
        s02 += has02
        s01 += has01
    return s02, s01


def detect_version(bundle: Path, docs: list[Doc] | None = None) -> tuple[str, str]:
    """Return (version, origin) with origin in {declared, heuristic, default, mixed}."""
    dv = declared_version(bundle)
    if dv in SUPPORTED_VERSIONS:
        return dv, "declared"
    docs = docs if docs is not None else walk_bundle(bundle)
    s02, s01 = version_signals(docs)
    if s02 and s01:
        return "0.2", "mixed"
    if s02:
        return "0.2", "heuristic"
    if s01:
        return "0.1", "heuristic"
    return "0.2", "default"


def find_bundle(start: Path | None = None) -> Path | None:
    """Search upwards from start (or cwd) for knowledge/."""
    p = (start or Path.cwd()).resolve()
    for cand in [p, *p.parents]:
        if (cand / "knowledge" / "index.md").exists():
            return cand / "knowledge"
        if cand.name == "knowledge" and (cand / "index.md").exists():
            return cand
    return None


def renamed_bundles(asked: Path) -> list[Path]:
    """The directories beside a missing bundle that look like it renamed in Obsidian: directly inside the parent of
    the path asked for, each holding index.md and the setup okf_obsidian.py writes (.obsidian/app.json or
    knowledge.base), in name order. Reads only that parent; an unreadable or missing parent gives none."""
    asked = asked.resolve()
    try:
        entries = sorted(asked.parent.iterdir(), key=lambda p: p.name)
    except OSError:
        return []

    def looks_renamed(d: Path) -> bool:
        try:
            return d != asked and d.is_dir() and (d / "index.md").is_file() and (
                (d / ".obsidian" / "app.json").is_file() or (d / "knowledge.base").is_file())
        except OSError:
            return False

    return [d for d in entries if looks_renamed(d)]


def renamed_hints(asked: Path) -> list[str]:
    """One line per renamed_bundles candidate, naming how to undo an Obsidian 'Rename vault'."""
    name = asked.resolve().name
    return [f"{d}/ holds an OKF bundle with an Obsidian setup: if the vault was renamed in Obsidian, rename the folder "
            f"back to {name}." for d in renamed_bundles(asked)]
