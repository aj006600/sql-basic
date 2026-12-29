#!/usr/bin/env python3
"""Run every SQL block in the study material against a fresh copy of the seed database.

Usage:
    python3 scripts/verify.py              # check: fail if any block errors or its output differs
    python3 scripts/verify.py --update     # rewrite the output sections from the real results
    python3 scripts/verify.py README.md    # only these files

How blocks are handled:
    ```sql      runs by default. If it returns rows, the block must be followed by an output
                section (<!-- output --> ... <!-- /output -->) that matches the real result.
    ```python   runs only when marked <!-- verify: run -->; its stdout is the output section.

Markers go on the line right before the opening fence (blank lines in between are fine):
    <!-- verify: error -->   the SQL must fail; the output section shows the real error message
    <!-- verify: skip -->    do not run (syntax for other databases, templates with placeholders)
    <!-- verify: run -->     run a python block (cwd contains data/practice.db)

Every block gets its own fresh copy of the database built from data/seed.sql, so DELETE, DROP
and transaction demos never affect other blocks. Floats are printed like the sqlite3 CLI
(15 significant digits), NULL is printed as NULL.

Chapter layout (files named NN-*.md in the repo root):
    # 第 N 章 標題                 N is the file's number
    > 一句話重點                    the first thing after the title
    ## N.M 標題                    M counts from 1; no other headings
Anything may sit between the one-liner and the first section (the chapter's source tables).
No emoji icons anywhere in a chapter (plain ✓ and ✗ are fine), and README.md links every chapter.

Links in every checked file must point to an existing file, and #anchors to an existing heading
(GitHub's anchor rules).
"""

from __future__ import annotations

import argparse
import difflib
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = ROOT / "data" / "seed.sql"

FENCE_OPEN = re.compile(r"^(`{3,})([\w+-]*)\s*$")
MARKER = re.compile(r"^<!--\s*verify:\s*([\w-]+)\b.*-->\s*$")
OUTPUT_BEGIN = "<!-- output -->"
OUTPUT_END = "<!-- /output -->"
KNOWN_MARKERS = {"error", "skip", "run"}


@dataclass
class Stats:
    ran: int = 0
    errors_expected: int = 0
    skipped: int = 0
    python: int = 0


class BlockFailure(Exception):
    pass


# --------------------------------------------------------------------------- database


def build_base() -> sqlite3.Connection:
    base = sqlite3.connect(":memory:")
    base.executescript(SEED.read_text(encoding="utf-8"))
    return base


def fresh_copy(base: sqlite3.Connection) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:", isolation_level=None)  # autocommit: BEGIN/COMMIT work as in the CLI
    base.backup(conn)
    return conn


def split_statements(sql: str) -> list[str]:
    statements, buf = [], ""
    for line in sql.splitlines(keepends=True):
        buf += line
        if sqlite3.complete_statement(buf):
            statements.append(buf.strip())
            buf = ""
    if not is_only_comments(buf):
        statements.append(buf.strip())
    return statements


def is_only_comments(sql: str) -> bool:
    return all(not ln.strip() or ln.strip().startswith("--") for ln in sql.splitlines())


# --------------------------------------------------------------------------- rendering


def fmt_value(v) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, float):
        s = format(v, ".15g")  # same precision as the sqlite3 CLI ("%!.15g")
        if "e" in s:
            mantissa, exp = s.split("e")
            if "." not in mantissa:
                mantissa += ".0"
            return f"{mantissa}e{exp}"
        if "." not in s and s not in ("inf", "-inf", "nan"):
            s += ".0"
        return s
    return str(v).replace("|", r"\|").replace("*", r"\*").replace("\n", "<br>")


def render_table(columns: list[str], rows: list[tuple]) -> list[str]:
    lines = [
        "| " + " | ".join(fmt_value(c) for c in columns) + " |",
        "|" + "---|" * len(columns),
    ]
    lines += ["| " + " | ".join(fmt_value(v) for v in row) + " |" for row in rows]
    lines += ["", f"（{len(rows)} 列）"]
    return lines


def wrap_output(body: list[str]) -> list[str]:
    return [OUTPUT_BEGIN, *body, OUTPUT_END]


def run_sql(base: sqlite3.Connection, sql: str, expect_error: bool) -> list[str] | None:
    conn = fresh_copy(base)
    results = []
    try:
        for stmt in split_statements(sql):
            cur = conn.execute(stmt)
            if cur.description is not None:
                results.append(([d[0] for d in cur.description], cur.fetchall()))
    except sqlite3.Error as exc:
        if expect_error:
            return wrap_output(["```text", f"Error: {exc}", "```"])
        raise BlockFailure(f"SQL error: {exc}") from exc
    finally:
        conn.close()

    if expect_error:
        raise BlockFailure("marked <!-- verify: error --> but ran without error")
    if not results:
        return None
    body: list[str] = []
    for i, (columns, rows) in enumerate(results, 1):
        if len(results) > 1:
            body += ["", f"第 {i} 個查詢的結果：", ""] if body else [f"第 {i} 個查詢的結果：", ""]
        body += render_table(columns, rows)
    return wrap_output(body)


def run_python(base: sqlite3.Connection, code: str) -> list[str] | None:
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "data").mkdir()
        disk = sqlite3.connect(Path(tmp) / "data" / "practice.db")
        base.backup(disk)
        disk.close()
        script = Path(tmp) / "block.py"
        script.write_text(code, encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, "-I", str(script)], cwd=tmp, capture_output=True, text=True, timeout=60
        )
    if proc.returncode != 0:
        raise BlockFailure(f"python block exited with {proc.returncode}:\n{proc.stderr.strip()}")
    out = proc.stdout.rstrip()
    return wrap_output(["```text", *out.splitlines(), "```"]) if out else None


# --------------------------------------------------------------------------- markdown walking


def find_marker(emitted: list[str]) -> str | None:
    for line in reversed(emitted):
        if line.strip():
            m = MARKER.match(line.strip())
            return m.group(1) if m else None
    return None


def process_file(path: Path, base: sqlite3.Connection, update: bool, stats: Stats) -> list[str]:
    """Return a list of failure messages; rewrite the file in update mode."""
    lines = path.read_text(encoding="utf-8").splitlines()
    out: list[str] = []
    failures: list[str] = []
    rel = os.path.relpath(path, ROOT)
    i = 0
    while i < len(lines):
        m = FENCE_OPEN.match(lines[i])
        if not m:
            out.append(lines[i])
            i += 1
            continue

        ticks, lang = m.group(1), m.group(2).lower()
        j = i + 1
        while j < len(lines) and lines[j].rstrip() != ticks:
            j += 1
        if j >= len(lines):
            failures.append(f"{rel}:{i + 1}: unclosed code fence")
            out.extend(lines[i:])
            break
        code = "\n".join(lines[i + 1 : j]) + "\n"
        marker = find_marker(out) if lang in ("sql", "python") else None
        out.extend(lines[i : j + 1])

        # locate an existing output section right after the block
        k = j + 1
        while k < len(lines) and not lines[k].strip():
            k += 1
        existing, next_i = None, j + 1
        if k < len(lines) and lines[k].strip() == OUTPUT_BEGIN:
            e = k
            while e < len(lines) and lines[e].strip() != OUTPUT_END:
                e += 1
            if e >= len(lines):
                failures.append(f"{rel}:{k + 1}: output section is not closed")
                e = len(lines) - 1
            existing, next_i = lines[k : e + 1], e + 1

        expected = None
        try:
            if marker is not None and marker not in KNOWN_MARKERS:
                raise BlockFailure(f"unknown marker 'verify: {marker}'")
            if lang == "sql" and marker != "skip":
                expected = run_sql(base, code, expect_error=(marker == "error"))
                if marker == "error":
                    stats.errors_expected += 1
                else:
                    stats.ran += 1
            elif lang == "sql":
                stats.skipped += 1
            elif lang == "python" and marker == "run":
                expected = run_python(base, code)
                stats.python += 1
            elif lang == "python" and marker == "error":
                raise BlockFailure("'verify: error' is only supported for sql blocks")
        except BlockFailure as exc:
            failures.append(f"{rel}:{i + 1}: {exc}")
            expected = existing  # keep whatever is there

        if update:
            if expected is not None:
                out.extend(["", *expected])
            i = next_i
            continue

        if [ln.rstrip() for ln in (existing or [])] != [ln.rstrip() for ln in (expected or [])]:
            if existing is None:
                reason = "missing output section (run with --update to generate it)"
            elif expected is None:
                reason = "has an output section but the block returns no rows"
            else:
                diff = difflib.unified_diff(existing, expected, "document", "actual", lineterm="", n=1)
                reason = "output differs from the real result:\n    " + "\n    ".join(list(diff)[:30])
            failures.append(f"{rel}:{i + 1}: {reason}")
        if existing is not None:
            out.extend(lines[j + 1 : next_i])
        i = next_i

    if update:
        new_text = "\n".join(out) + "\n"
        if new_text != path.read_text(encoding="utf-8"):
            path.write_text(new_text, encoding="utf-8")
            print(f"updated {rel}")
    return failures


# --------------------------------------------------------------------------- fences


def fence_mask(lines: list[str]) -> list[bool]:
    """True for every line that is part of a fenced code block, fences included."""
    mask, ticks = [False] * len(lines), ""
    for i, line in enumerate(lines):
        if ticks:
            mask[i] = True
            if line.rstrip() == ticks:
                ticks = ""
        elif FENCE_OPEN.match(line):
            mask[i] = True
            ticks = FENCE_OPEN.match(line).group(1)
    return mask


# --------------------------------------------------------------------------- layout

CHAPTER_FILE = re.compile(r"^(\d{2})-[\w-]+\.md$")
TITLE = re.compile(r"^# 第 (\d+) 章 \S")
SECTION = re.compile(r"^## (\d+)\.(\d+) \S")
HEADING = re.compile(r"^#{1,6} ")
# Emoji icons such as ✅ ❌ ⚠️ 🟨; the plain marks ✓ (U+2713) and ✗ (U+2717) are allowed.
EMOJI = re.compile("[\u2600-\u26ff\u2705\u270a-\u270b\u2728\u274c\u274e\u2753-\u2757\u2795-\u2797\u2b50\u2b55\U0001f000-\U0001faff]")


def check_layout(path: Path, chapter: int) -> list[str]:
    """Chapter files: title, one-liner, then ## N.M sections numbered from 1, and no emoji icons."""
    rel = os.path.relpath(path, ROOT)
    lines = path.read_text(encoding="utf-8").splitlines()
    fence = fence_mask(lines)
    failures = []
    if not lines or not (m := TITLE.match(lines[0])) or int(m.group(1)) != chapter:
        failures.append(f"{rel}:1: first line should be '# 第 {chapter} 章 標題'")
    first = next((i for i in range(1, len(lines)) if lines[i].strip()), None)
    if first is None or not lines[first].startswith("> "):
        failures.append(f"{rel}:{(first or 0) + 1}: the title should be followed by a '> 一句話重點' line")
    expected = 1
    for i, line in enumerate(lines):
        if EMOJI.search(line):
            failures.append(f"{rel}:{i + 1}: emoji icon (use plain ✓ or ✗): {line.strip()}")
        if i == 0 or fence[i] or not HEADING.match(line):
            continue
        m = SECTION.match(line)
        if not m:
            failures.append(f"{rel}:{i + 1}: only '## {chapter}.M 標題' headings are allowed: {line}")
        elif (int(m.group(1)), int(m.group(2))) != (chapter, expected):
            failures.append(f"{rel}:{i + 1}: section should be numbered {chapter}.{expected}: {line}")
            expected = int(m.group(2)) + 1
        else:
            expected += 1
    return failures


def check_readme(path: Path) -> list[str]:
    """README.md must link every chapter file."""
    lines = path.read_text(encoding="utf-8").splitlines()
    linked = {target.partition("#")[0] for line in lines for target in LINK.findall(line)}
    return [f"README.md: does not link {p.name}" for p in sorted(ROOT.glob("*.md"))
            if CHAPTER_FILE.match(p.name) and p.name not in linked]


# --------------------------------------------------------------------------- links

LINK = re.compile(r"\]\(([^)\s]+)\)")


def slugify(heading: str) -> str:
    """GitHub's heading anchor: lowercase, drop punctuation, spaces to hyphens."""
    text = re.sub(r"[`*]", "", heading.strip().lower())
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


def anchors_of(path: Path, cache: dict) -> set[str]:
    if path not in cache:
        lines = path.read_text(encoding="utf-8").splitlines()
        mask = fence_mask(lines)
        cache[path] = {slugify(re.sub(r"^#+ ", "", l)) for i, l in enumerate(lines)
                       if not mask[i] and re.match(r"^#{1,6} ", l)}
    return cache[path]


def check_links(path: Path, cache: dict) -> list[str]:
    rel = os.path.relpath(path, ROOT)
    lines = path.read_text(encoding="utf-8").splitlines()
    mask = fence_mask(lines)
    failures = []
    for i, line in enumerate(lines):
        if mask[i]:
            continue
        for target in LINK.findall(line):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            file_part, _, anchor = target.partition("#")
            dest = (path.parent / file_part).resolve() if file_part else path
            if not dest.exists():
                failures.append(f"{rel}:{i + 1}: link to a missing file: {target}")
            elif anchor and dest.suffix == ".md" and anchor not in anchors_of(dest, cache):
                failures.append(f"{rel}:{i + 1}: link to a missing heading: {target}")
    return failures


def default_files() -> list[Path]:
    return sorted(ROOT.glob("*.md"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="*", type=Path, help="markdown files (default: all study material)")
    parser.add_argument("--update", action="store_true", help="rewrite output sections from real results")
    args = parser.parse_args()

    print(f"SQLite {sqlite3.sqlite_version} · seed: {SEED.relative_to(ROOT)}")
    base = build_base()
    files = [f.resolve() for f in args.files] or default_files()
    total, all_failures, anchor_cache = Stats(), [], {}
    for path in files:
        stats = Stats()
        failures = process_file(path, base, args.update, stats)
        if path.parent == ROOT and (m := CHAPTER_FILE.match(path.name)):
            failures += check_layout(path, int(m.group(1)))
        elif path == ROOT / "README.md":
            failures += check_readme(path)
        failures += check_links(path, anchor_cache)
        all_failures += failures
        for field in ("ran", "errors_expected", "skipped", "python"):
            setattr(total, field, getattr(total, field) + getattr(stats, field))
        status = "FAIL" if failures else "ok"
        print(
            f"  {status:4} {os.path.relpath(path, ROOT)}: {stats.ran} ran, "
            f"{stats.errors_expected} expected errors, {stats.skipped} skipped, {stats.python} python"
        )

    print(
        f"Total: {total.ran} ran, {total.errors_expected} expected errors, "
        f"{total.skipped} skipped, {total.python} python blocks"
    )
    if all_failures:
        print(f"\n{len(all_failures)} failure(s):")
        for f in all_failures:
            print(f"  - {f}")
        return 1
    print("All blocks verified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
