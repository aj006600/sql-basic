#!/usr/bin/env python3
"""Run every SQL block in the study material against a fresh copy of the seed database.

Usage:
    python3 scripts/verify.py              # check: fail if any block errors or its output differs
    python3 scripts/verify.py --update     # rewrite the output sections from the real results
    python3 scripts/verify.py chapters/03-join.md   # only these files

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

Layout of chapters/NN-*.md (reported as failures, also with --update):
    # 第 N 章 標題【必考|常考|加分】          N matches the file name
    > **一句話重點**：...                      the only paragraph before the index
    | # | 考點 | 優先級 | 一句話 |              one row per topic: number, [title](#anchor), priority
    ## N.1 標題【...】 ... ## N.k 標題【...】  topics numbered from 1, then
    ## 練習題                                  **1.** ... each followed by <details><summary>答案</summary>
A topic is either
    ### 題目 / ### 解法                        解法 holds only **labels**, code blocks and outputs;
                                               folds: 先問清楚? 說明 常見錯誤? 口答與追問
                                               (a 【加分】 topic may end with 追問 or nothing instead)
    ### 題目 / ### 口答 [/ ### 示範]           for spoken questions; 示範 holds only labels, code, outputs;
                                               folds: 說明 常見錯誤? 追問?
Folds are <details> blocks in that order, not nested, with nothing outside them after the code;
口答與追問 opens with the interviewer's question (**面試官：...**).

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


# --------------------------------------------------------------------------- chapter layout

PRIORITY = r"【(?:必考|常考|加分)】"
CHAPTER_TITLE = re.compile(rf"^# 第 (\d+) 章 .+{PRIORITY}$")
SUMMARY_START = "> **一句話重點**："
INDEX_HEADER = "| # | 考點 | 優先級 | 一句話 |"
INDEX_ROW = re.compile(r"^\| (\d+\.\d+) \| \[(.+)\]\(#([^)]+)\) \| (【..】) \| .+ \|$")
TOPIC = re.compile(rf"^## (\d+)\.(\d+) (.+?)({PRIORITY})$")
PRACTICE = "## 練習題"
PRACTICE_ITEM = re.compile(r"^\*\*(\d+)\.\*\* ")
SUMMARY_LINE = re.compile(r"^<summary>(.+)</summary>$")
LABEL_LINE = re.compile(r"^\*\*.+\*\*$")
CODE_PARTS = {"解法", "示範"}
# The two shapes a topic can take, and the folds each allows, in order (required ones marked).
WRITE_PARTS = ["題目", "解法"]
WRITE_FOLDS = [("先問清楚", False), ("說明", True), ("常見錯誤", False), ("口答與追問", True)]
TALK_PARTS = [["題目", "口答"], ["題目", "口答", "示範"]]
TALK_FOLDS = [("說明", True), ("常見錯誤", False), ("追問", False)]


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


def check_folds(names: list[str], allowed: list[tuple[str, bool]], optional_last: bool) -> str | None:
    """Return a complaint if the fold names are not an in-order subset with the required ones present."""
    order = [n for n, _ in allowed]
    if any(n not in order for n in names) or names != sorted(names, key=order.index) or len(set(names)) != len(names):
        return f"folds must be {order} in this order (optional ones may be left out), found {names}"
    missing = [n for n, required in allowed if required and n not in names and not (optional_last and n == order[-1])]
    return f"missing fold(s) {missing}" if missing else None


def check_topic(lines: list[str], mask: list[bool], start: int, end: int, rel: str, bonus: bool) -> list[str]:
    where = f"{rel}:{start + 1}"
    failures = []
    parts = [(i, lines[i][4:].strip()) for i in range(start + 1, end) if not mask[i] and lines[i].startswith("### ")]
    names = [n for _, n in parts]
    if names == WRITE_PARTS:
        folds_allowed = WRITE_FOLDS
    elif names in TALK_PARTS:
        folds_allowed = TALK_FOLDS
    else:
        return [f"{where}: a topic needs '### 題目' then '### 解法', or '### 題目', '### 口答' (and '### 示範'); found {names}"]

    first_fold = next((i for i in range(parts[-1][0], end) if not mask[i] and lines[i].strip() == "<details>"), end)
    for (i, name), nxt in zip(parts, [p[0] for p in parts[1:]] + [first_fold]):
        if name not in CODE_PARTS:
            continue
        in_output = False
        for k in range(i + 1, nxt):
            text = lines[k].strip()
            if text in (OUTPUT_BEGIN, OUTPUT_END):
                in_output = text == OUTPUT_BEGIN
                continue
            if in_output or mask[k] or not text or LABEL_LINE.match(text) or MARKER.match(text):
                continue
            failures.append(f"{rel}:{k + 1}: '{name}' should hold only labels, code and output; fold this text: {text[:40]}")

    folds, depth, open_at = [], 0, None
    for k in range(first_fold, end):
        text = lines[k].strip()
        if mask[k]:
            if depth == 0:
                failures.append(f"{rel}:{k + 1}: code after the folds belongs inside a <details>")
            continue
        if text == "<details>":
            if depth:
                failures.append(f"{rel}:{k + 1}: nested <details>")
            depth, open_at = depth + 1, k
            m = SUMMARY_LINE.match(lines[k + 1].strip()) if k + 1 < end else None
            if not m:
                failures.append(f"{rel}:{k + 1}: <details> must be followed by a <summary> line")
            else:
                folds.append(m.group(1))
                if m.group(1) == "口答與追問":
                    body = next((lines[j].strip() for j in range(k + 2, end) if lines[j].strip()), "")
                    if not body.startswith("**面試官："):
                        failures.append(f"{rel}:{k + 1}: '口答與追問' starts with the interviewer's question (**面試官：...**)")
        elif text == "</details>":
            depth -= 1
        elif depth == 0 and text and text != "---":
            failures.append(f"{rel}:{k + 1}: text after the folds belongs inside a <details>: {text[:40]}")
    if depth:
        failures.append(f"{rel}:{open_at + 1}: <details> is not closed")
    if bonus and folds_allowed is WRITE_FOLDS and "追問" in folds:
        folds_allowed = WRITE_FOLDS[:-1] + [("追問", False)]  # a bonus topic may have follow-ups without a spoken answer
    complaint = check_folds(folds, folds_allowed, optional_last=bonus)
    if complaint:
        failures.append(f"{where}: {complaint}")
    return failures


def check_practice(lines: list[str], mask: list[bool], start: int, end: int, rel: str) -> list[str]:
    failures, expected, k = [], 1, start + 1
    while k < end:
        text = lines[k].strip()
        if mask[k] or not text or text == "---" or (text.startswith("[") and k == end - 1):
            k += 1
            continue
        m = PRACTICE_ITEM.match(text)
        if not m:
            failures.append(f"{rel}:{k + 1}: practice questions start with '**{expected}.**': {text[:40]}")
            k += 1
            continue
        if int(m.group(1)) != expected:
            failures.append(f"{rel}:{k + 1}: practice question should be numbered {expected}")
        expected += 1
        d = next((j for j in range(k + 1, end) if not mask[j] and lines[j].strip() == "<details>"), None)
        if d is None or not (d + 1 < end and lines[d + 1].strip() == "<summary>答案</summary>"):
            failures.append(f"{rel}:{k + 1}: each practice question needs a <details> with <summary>答案</summary>")
            break
        close = next((j for j in range(d + 1, end) if not mask[j] and lines[j].strip() == "</details>"), None)
        if close is None:
            failures.append(f"{rel}:{d + 1}: <details> is not closed")
            break
        if any(not mask[j] and lines[j].strip() == "<details>" for j in range(d + 1, close)):
            failures.append(f"{rel}:{d + 1}: nested <details>")
        k = close + 1
    return failures


def check_chapter(path: Path) -> list[str]:
    """Chapter layout: title, one summary, a linked topic index, numbered topics, practice last."""
    rel = os.path.relpath(path, ROOT)
    lines = path.read_text(encoding="utf-8").splitlines()
    mask = fence_mask(lines)
    m = CHAPTER_TITLE.match(lines[0]) if lines else None
    if not m:
        return [f"{rel}:1: first line must be '# 第 N 章 標題【必考/常考/加分】'"]
    chapter = int(m.group(1))
    if not path.name.startswith(f"{chapter:02d}-"):
        return [f"{rel}:1: chapter number {chapter} does not match the file name"]

    failures = []
    sections = [i for i, line in enumerate(lines) if not mask[i] and line.startswith("## ")]
    intro = [(i, lines[i].strip()) for i in range(1, sections[0] if sections else len(lines)) if lines[i].strip()]
    if not intro or not intro[0][1].startswith(SUMMARY_START):
        failures.append(f"{rel}:2: the chapter starts with one '{SUMMARY_START}' paragraph")
    rest = [(i, t) for i, t in intro[1:] if t != "---"]
    if not rest or rest[0][1] != INDEX_HEADER:
        failures.append(f"{rel}: after the summary comes the topic index '{INDEX_HEADER}'")
    index_rows = [INDEX_ROW.match(t) for _, t in rest[2:]]
    for (i, t), row in zip(rest[2:], index_rows):
        if not row:
            failures.append(f"{rel}:{i + 1}: only the summary and the topic index go before the first topic: {t[:40]}")

    if not sections or lines[sections[-1]].strip() != PRACTICE:
        failures.append(f"{rel}: the last '## ' section must be '{PRACTICE}'")
    topics = []
    for n, s in enumerate(sections):
        if lines[s].strip() == PRACTICE:
            if n != len(sections) - 1:
                failures.append(f"{rel}:{s + 1}: '{PRACTICE}' must be the last section")
            continue
        t = TOPIC.match(lines[s].strip())
        if not t:
            failures.append(f"{rel}:{s + 1}: topics are '## {chapter}.N 標題【必考/常考/加分】': {lines[s][:40]}")
            continue
        if int(t.group(1)) != chapter or int(t.group(2)) != len(topics) + 1:
            failures.append(f"{rel}:{s + 1}: expected topic {chapter}.{len(topics) + 1}")
        topics.append((f"{t.group(1)}.{t.group(2)}", t.group(3), t.group(4), slugify(lines[s][3:])))
        end = sections[n + 1] if n + 1 < len(sections) else len(lines)
        failures += check_topic(lines, mask, s, end, rel, bonus=t.group(4) == "【加分】")

    listed = [(r.group(1), r.group(2), r.group(4), r.group(3)) for r in index_rows if r]
    if listed != [(num, title.replace("*", r"\*"), tag, anchor) for num, title, tag, anchor in topics]:
        failures.append(f"{rel}: the topic index must list every topic in order with its title, priority and anchor")

    if sections and lines[sections[-1]].strip() == PRACTICE:
        failures += check_practice(lines, mask, sections[-1], len(lines), rel)
    return failures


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
    return sorted(ROOT.glob("*.md")) + sorted((ROOT / "chapters").glob("*.md"))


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
        if path.parent == ROOT / "chapters":
            failures += check_chapter(path)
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
