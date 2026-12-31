#!/usr/bin/env python3
"""Check every quotation in the raw audit-pass files against the volume texts.

Usage: python3 -I scripts/check_raw_quotes.py notes/audit-raw/V1A.md [...]

Entries are markdown lists whose `**quote**` field holds one or more quoted strings (straight
or curly double quotes, or backticks) separated by " | " or ";". A quote counts as found if,
after normalization (whitespace, typographic punctuation, quote nesting, bullets, hyphenated line
breaks), every part of it occurs in one volume; "[...]" and "..." mark gaps between parts.
Exits 1 on a missing quotation, an unchecked entry, or a file with no checked fragments.
"""
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("locate", ROOT / "scripts" / "locate.py")
locate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(locate)

def canon(text):
    """Fold differences that are layout, not wording: quote nesting, bullets, space before punctuation."""
    text = text.replace('"', "'").replace("\u2022", " ")
    text = re.sub(r"\s+", " ", text)
    return re.sub(r" ([,;:.)\]])", r"\1", text)


TEXTS = {}
for vol, name in (("I", "foundations-8.0"), ("II", "engineering-3.5")):
    raw = (ROOT / "text" / f"{name}.txt").read_text(encoding="utf-8")
    flat, _ = locate.normalize_with_offsets(raw)
    # Also a version with page furniture and hyphenated line breaks removed.
    flat2 = re.sub(r"(FOUNDATIONS OF REASON · 8\.0|ENGINEERING OF REASON · 3\.5)", " ", raw)
    flat2, _ = locate.normalize_with_offsets(flat2)
    flat2 = re.sub(r" \d{1,3} (?=[a-z])", " ", flat2)
    TEXTS[vol] = tuple(canon(v) for v in (flat, flat2, flat2.replace("- ", "-")))


def parts(fragment):
    """The canonical pieces of a quotation; "[...]", "..." and "…" mark gaps between them."""
    needle = locate.normalize(fragment).strip(" .,;:")
    needle = needle.replace("&gt;", ">").replace("&lt;", "<").replace("&amp;", "&")
    needle = canon(needle)
    return [p.strip() for p in re.split(r"\s*(?:\[\.\.\.\]|\.\.\.|…)\s*", needle) if p.strip()]


def found(fragment):
    """The volumes ("I", "II") in which every piece of the quotation occurs."""
    parts_ = parts(fragment)
    hits = set()
    for vol, variants in TEXTS.items():
        if all(any(p in v or p.lower() in v.lower() for v in variants) for p in parts_):
            hits.add(vol)
    return hits


# Find candidate list blocks first. Requiring correctly styled key names here
# would hide a whole entry if the author removed the Markdown emphasis.
BULLET = re.compile(r"^[ \t]*(?:[-*+]|\d+[.)])(?:[ \t]+|$)")
KEY = re.compile(r"^[*_]*([a-z][a-z0-9_-]*?)[*_]*[ \t]*:", re.I)
FIELD = re.compile(r"^[ \t]*(?:[-*+][ \t]+)?\*\*(id|quote|problem)\*\*[ \t]*(:)?[ \t]*(.*)$", re.M)

# Consume from the current position. A search for the next well-formed
# quotation would skip malformed items, especially at the end of a field.
# The archives use leading locators, parenthesized page notes, a quoted
# Markdown rule ("---") and a double-quoted word inside a longer passage.
QUOTATION = re.compile(
    r'\s*(?:\([^"“”`|;()]*\)\s*)?(?:\[[^\]"“”`|;]+\]\s*|[^"“”`|;:\n]+:\s*)?'
    r'(?:"((?:[^"\\]|\\.|(?<=\s)"\w+"(?=\s)){6,}|-{3,})"|“([^“”]{6,})”|`([^`]{12,})`)'
    r'(?:[ \t]*\([^"“”`|;()]*\))?[ \t]*'
)
# Some nested bullets compare passages using prose between the quotations.
SEPARATOR = re.compile(
    r'(?:\||;|,(?:[ \t]+then\b)?|\.\.\.|\n|'
    r'(?:versus|and|with|through|followed by)\b[^"“”`|;\n]*)\s*'
)


def entries(text):
    """Yield line numbers and raw records, including incomplete list blocks."""
    rows = []
    start = 0
    in_records = closed = False
    for number, line in enumerate(text.splitlines(), 1):
        item = BULLET.match(line)
        body = line[item.end():] if item else line.strip()
        key = KEY.match(body)
        name = key[1].lower() if key else ""
        heading = line.lstrip().startswith("#")
        # Flat records can follow each other without an intervening blank
        # line. Only fix and confidence normally follow the problem field.
        if rows and (not line.strip() or heading or name == "id"
                     or (closed and item and name not in ("fix", "confidence"))):
            yield start, "\n".join(rows)
            rows = []
            closed = False
        if heading:
            # A finding heading can still identify an otherwise unmarked list.
            in_records = bool(re.match(r"^#+\s+(?:Findings|V\d+[A-Z]-\d+)\b", line.strip(), re.I))
            continue
        if not rows:
            # Preambles and closing notes contain ordinary prose lists.
            # A key/value item starts a record even if every key is misspelled.
            if not (item and (key or in_records)
                    or name in ("id", "quote", "problem")
                    or re.match(r"^(?:\*\*|__)(?:id|quote|problem)\b", body, re.I)
                    or re.match(r"^V\d+[A-Z]-\d+\b", body)):
                continue
            start = number
            in_records = True
        rows.append(line)
        if name == "problem":
            closed = True
    if rows:
        yield start, "\n".join(rows)


def quote_items(body, line):
    """Keep wrapped prose together, but never pair delimiters across bullets."""
    rows = []
    start = line
    for number, row in enumerate(body.splitlines(), line):
        item = BULLET.match(row)
        if item:
            if rows:
                yield start, "\n".join(rows)
            rows = [row[item.end():]]
            start = number
        elif rows or row.strip():
            if not rows:
                start = number
            rows.append(row)
    yield start, "\n".join(rows)


def fragments(item):
    """Yield each passage and signal any unparsed part of this item with None."""
    pos = 0
    while True:
        match = QUOTATION.match(item, pos)
        if not match or (match[3] is not None and " " not in match[3]):
            yield None
            return
        fragment = match[1] or match[2] or match[3]
        yield fragment
        # Keep checking curly passages nested inside straight quotes or code.
        yield from re.findall(r'“([^”]{6,})”', fragment)
        if match.end() == len(item):
            return
        separator = SEPARATOR.match(item, match.end())
        if not separator:
            yield None
            return
        pos = separator.end()


def main(paths):
    total = bad = skipped = empty = 0
    for path in paths:
        text = Path(path).read_text(encoding="utf-8")
        before = total
        for line, entry in entries(text):
            fields = list(FIELD.finditer(entry))
            ident = fields[0][3].strip() if fields and fields[0][1] == "id" else ""
            if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", ident)
                    or [field[1] for field in fields] != ["id", "quote", "problem"]
                    or not all(field[2] for field in fields)):
                skipped += 1
                print(f"SKIPPED {path}:{line} {ident or '(no id)'}: expected id, quote and problem fields")
                continue
            start = fields[1].start(3)
            quote_line = line + entry.count("\n", 0, start)
            incomplete = False
            for number, item in quote_items(entry[start:fields[2].start()], quote_line):
                for fragment in fragments(item):
                    if fragment is None or not parts(fragment):
                        incomplete = True
                        print(f"SKIPPED {path}:{number} {ident}: empty or malformed quotation")
                        break
                    total += 1
                    if not found(fragment):
                        bad += 1
                        print(f"NOT FOUND {ident}: {' '.join(fragment.split())[:120]}")
            if incomplete:
                skipped += 1
        if total == before:
            empty += 1
            print(f"NO QUOTATIONS {path}: no fragments checked")
    print(f"\n{total - bad}/{total} quoted fragments found verbatim (normalized)")
    print(f"Skipped entries: {skipped}")
    return 1 if bad or skipped or empty or not total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
