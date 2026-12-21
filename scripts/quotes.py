#!/usr/bin/env python3
"""Check that every quoted line appears word for word in its raw source, and that nothing on the
keep-out list appears outside the raw sources. Exit 1 on any problem; read the warnings too.

Copy to _tools/ in a bundle built from sources and run from anywhere:
    python -I _tools/quotes.py [ROOT] [--show-cuts]
ROOT defaults to the folder that holds _tools/. Standard library only.

A quote is  "verbatim line" (key position)  where
  key       names a file in sources/raw/ (its name without the extension, or a short name
            declared in _meta/sources.txt as  key = filename)
  position  a timestamp or range for transcripts (12:30, 1:02:15, 12:30-13:05), or a page or
            page range for documents (page 2, p2, pp 4-5)
Transcripts are timed when their lines start with **[12:30]** or [12:30]. A document is paged when
it has lines that read  Page 1, Page 2 ... ; any other source is matched anywhere and its position
is not checked. A cut inside a quote is written ... and each piece is checked in order.
A timed quote is accepted within one paragraph of its cited position, since a line can straddle two.
Every bullet under an "In their words" heading must be a cited quote, and a cut must not drop a
negation. Keep-out phrases (_meta/keep-out.txt, one per line, whole words, any case) fail anywhere
outside sources/raw/ and _meta/, frontmatter included. --show-cuts lists what every cut drops.
"""
import bisect
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

SKIP_DIRS = {"raw", "_meta", "_tools", "_templates", ".git"}
NOT_NOTES = {"index.md", "_index.md", "log.md", "agents.md", "claude.md", "gemini.md", "context.md"}
TIME = r"\d+(?::\d+)+"
QUOTE = re.compile(r'"([^"\n]+?)"\s*\(([A-Za-z0-9_.-]+)(?:\s+([^)]*))?\)')
ANY_QUOTE = re.compile(r'"([^"\n]+)"')
POSITION = re.compile(rf"({TIME})(?:\s*[–-]\s*({TIME}))?")
PAGE_POSITION = re.compile(r"(?:\bpp?\.?|\bpages?)\s*(\d+)(?:\s*[–-]\s*(\d+))?", re.I)
PAGE_LINE = re.compile(r"^\s*\[?page\s+(\d+)\]?\s*$", re.I)
CITATION_LIKE = re.compile(rf"{TIME}|\bpp?\.?\s*\d+|\bpages?\b|§", re.I)
WORDS_HEADING = re.compile(r"#{1,6}\s*in\s+(their|his|her|the speaker'?s?)\s+words", re.I)
NEGATION = re.compile(r"\b(never|not|no|none|nothing|nobody|without|cannot|neither|nor|hardly|"
                      r"cant|dont|doesnt|didnt|isnt|arent|wasnt|werent|wont|wouldnt|shouldnt|couldnt)\b")

problems, warnings, cuts = [], [], []


def norm(s):
    s = s.lower().replace("’", "'").replace("'", "")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", s)).strip()

def is_within(path, directory):
    try:
        path.relative_to(directory)
        return True
    except ValueError:
        return False

def secs(t):
    n = 0
    for part in t.split(":"):
        n = n * 60 + int(part)
    return n


def straighten(text):
    return text.replace("“", '"').replace("”", '"')


def match_in_order(pieces, haystack):
    """Return (missing_piece, gaps): the first piece not found in order, and the text between pieces."""
    pos, gaps = 0, []
    for k, piece in enumerate(pieces):
        i = haystack.find(piece, pos)
        if i < 0:
            return piece, gaps
        if k:
            gaps.append(haystack[pos:i])
        pos = i + len(piece)
    return None, gaps



def load_sources(root):
    raw = root / "sources" / "raw"
    sources_dir = root / "sources"
    meta_dir = root / "_meta"
    sources = {}

    if sources_dir.is_symlink():
        problems.append("sources/: directory must not be a symlink")
        return sources

    if meta_dir.is_symlink():
        problems.append("_meta/: directory must not be a symlink")
        meta_is_safe = False
    else:
        meta_is_safe = True

    if raw.is_symlink():
        problems.append("sources/raw/: directory must not be a symlink")
        return sources

    if not raw.is_dir():
        return sources

    raw_root = raw.resolve()
    files = {}

    for path in sorted(raw.glob("*")):
        resolved = path.resolve()

        if not is_within(resolved, raw_root):
            problems.append(
                f"sources/raw/{path.name}: source resolves outside sources/raw/"
            )
            continue

        if path.is_file():
            files[path.stem] = path

    if meta_is_safe:
        aliases = meta_dir / "sources.txt"

        if aliases.is_symlink():
            problems.append("_meta/sources.txt: must not be a symlink")
        elif aliases.exists():
            try:
                lines = aliases.read_text(
                    encoding="utf-8-sig"
                ).splitlines()
            except OSError as exc:
                problems.append(
                    f"_meta/sources.txt: could not read file: {exc}"
                )
                lines = []

            for line in lines:
                if "=" not in line or line.lstrip().startswith("#"):
                    continue

                key, name = (x.strip() for x in line.split("=", 1))
                candidate = raw / name
                resolved = candidate.resolve()

                if not is_within(resolved, raw_root):
                    problems.append(
                        f"_meta/sources.txt: {key} -> {name} escapes sources/raw/"
                    )
                    continue

                if candidate.is_file():
                    files[key] = candidate
                else:
                    problems.append(
                        f"_meta/sources.txt: {key} -> {name} is not in sources/raw/"
                    )

    for key, path in files.items():
        try:
            text = path.read_text(
                encoding="utf-8-sig",
                errors="replace"
            )
        except OSError as exc:
            problems.append(f"{path}: could not read source: {exc}")
            continue

        paras = []

        for line in text.splitlines():
            m = re.match(
                rf"\s*(?:\*\*)?\[({TIME})\](?:\*\*)?\s*(.*)",
                line
            )
            if m:
                paras.append((secs(m.group(1)), norm(m.group(2))))

        if paras:
            sources[key] = ("timed", paras)
            continue

        pages, current = {}, None

        for line in text.splitlines():
            m = PAGE_LINE.match(line)

            if m:
                current = int(m.group(1))
                pages[current] = []
            elif current is not None:
                pages[current].append(line)

        if pages:
            sources[key] = (
                "paged",
                {n: norm(" ".join(lines)) for n, lines in pages.items()}
            )
        else:
            sources[key] = ("plain", norm(text))

    return sources



def check_quote(text, key, position, sources):
    """Return (error or None, warning or None, cut gaps)."""
    pieces = [norm(p) for p in re.split(r"\.\.\.|…", text) if norm(p)]
    if len(pieces) > 1 and any(len(p.split()) < 2 for p in pieces):
        return "a piece of a cut quote is too short to verify", None, []
    kind, data = sources[key]
    if kind == "plain":
        missing, gaps = match_in_order(pieces, data)
        return (f"not found in the source: {missing[:60]}" if missing else None), None, gaps
    if kind == "paged":
        m = PAGE_POSITION.search(position or "")
        if not m:
            return "the citation has no page", None, []
        first, last = int(m.group(1)), int(m.group(2) or m.group(1))
        absent = [n for n in range(first, last + 1) if n not in data]
        if absent:
            return f"page {absent[0]} is not in the source", None, []
        missing, gaps = match_in_order(pieces, " ".join(data[n] for n in range(first, last + 1)))
        return (f"not found on the cited page: {missing[:60]}" if missing else None), None, gaps
    m = POSITION.search(position or "")
    if not m:
        return "the citation has no timestamp", None, []
    start, end = secs(m.group(1)), secs(m.group(2) or m.group(1))
    times = [t for t, _ in data]
    lo, hi = bisect.bisect_right(times, start) - 1, bisect.bisect_right(times, end) - 1
    wide = " ".join(p for _, p in data[max(0, lo - 1): hi + 2])
    missing, gaps = match_in_order(pieces, wide)
    if missing:
        return f"not found near that position: {missing[:60]}", None, gaps
    tight = " ".join(p for _, p in data[max(0, lo): hi + 1])
    if match_in_order(pieces, tight)[0]:
        return None, "found in a neighboring paragraph, not the cited one", gaps
    return None, None, gaps


def body_of(text):
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[end + 4:]
    return text



def keep_out_patterns(root):
    meta_dir = root / "_meta"
    path = meta_dir / "keep-out.txt"

    if meta_dir.is_symlink():
        problems.append("_meta/: directory must not be a symlink")
        return []

    if path.is_symlink():
        problems.append("_meta/keep-out.txt: must not be a symlink")
        return []

    if not path.exists():
        return []

    try:
        lines = path.read_text(
            encoding="utf-8-sig"
        ).splitlines()
    except OSError as exc:
        problems.append(
            f"_meta/keep-out.txt: could not read file: {exc}"
        )
        return []

    return [
        re.compile(r"(?<!\w)" + re.escape(p.strip()) + r"(?!\w)", re.I)
        for p in lines
        if p.strip() and not p.strip().startswith("#")
    ]



def check_words_sections(rel, body, sources):
    """Every bullet under 'In their words' must be a cited quote."""
    inside = False
    for line in straighten(body).splitlines():
        if line.lstrip().startswith("#"):
            inside = bool(WORDS_HEADING.match(line.strip()))
            continue
        if inside and re.match(r"\s*[-*]\s", line):
            if not any(m.group(2) in sources for m in QUOTE.finditer(line)):
                problems.append(f"{rel}: a bullet under 'In their words' has no cited quote: {line.strip()[:60]}")


def main():
    problems.clear()
    warnings.clear()
    cuts.clear()

    args = [a for a in sys.argv[1:] if a != "--show-cuts"]

    root_arg = (
        Path(args[0])
        if args
        else Path(__file__).resolve().parent.parent
    )

    if not root_arg.exists() or not root_arg.is_dir():
        print(f"ERROR: Workspace root is not a valid directory: {root_arg}")
        sys.exit(2)

    root = root_arg.resolve()
    sources = load_sources(root)
    keep_out = keep_out_patterns(root)

    files = []

    for f in sorted(root.rglob("*.md")):
        rel = f.relative_to(root).as_posix()

        if SKIP_DIRS & set(f.relative_to(root).parts):
            continue

        resolved = f.resolve()

        if not is_within(resolved, root):
            problems.append(f"{rel}: file resolves outside workspace")
            continue

        if resolved.is_file():
            files.append(f)
    notes, quotes = 0, 0
    for f in files:
        rel = f.relative_to(root).as_posix()
        try:
            text = f.read_text(encoding="utf-8-sig", errors="replace")
        except OSError as exc:
            problems.append(f"{rel}: could not read file: {exc}")
            continue
        if any(p.search(text) for p in keep_out):  # every file, frontmatter included
            problems.append(f"{rel}: contains a phrase from _meta/keep-out.txt")
        if (
            f.name.lower() in NOT_NOTES
            or "templates" in f.relative_to(root).parts
        ):
            continue
        notes += 1
        body = body_of(text)
        check_words_sections(rel, body, sources)
        text_q, cited = straighten(body), set()
        for m in QUOTE.finditer(text_q):
            quote, key, position = m.group(1), m.group(2), m.group(3)
            cited.add(m.start())
            if key not in sources:
                if CITATION_LIKE.search(position or ""):
                    problems.append(f"{rel}: unknown source key '{key}' for: {quote[:50]}")
                continue
            quotes += 1
            error, warn, gaps = check_quote(quote, key, position, sources)
            where = f"{rel} ({key} {position or ''})".replace(" )", ")")
            if error:
                problems.append(f"{where}: {error}")
            if warn:
                warnings.append(f"{where}: {warn}")
            if "..." in quote or "…" in quote:
                cuts.append((where, quote, gaps))
                dropped = [g for g in gaps if NEGATION.search(g)]
                if dropped and not error:
                    problems.append(f"{where}: a cut drops a negation: ...{dropped[0][:60]}...")
        for m in ANY_QUOTE.finditer(text_q):
            if m.start() not in cited and len(m.group(1).split()) >= 8:
                warnings.append(f"{rel}: quoted words with no citation: {m.group(1)[:60]}")

    print(f"{notes} notes, {quotes} quotes checked, {len(cuts)} with cuts")
    if "--show-cuts" in sys.argv:
        for where, quote, gaps in cuts:
            print(f"  cut in {where}: \"{quote[:80]}\" drops: " + " | ".join(g[:50] for g in gaps))
    if warnings:
        print(f"{len(warnings)} warning(s), read them:")
        for w in warnings:
            print("  " + w)
    if problems:
        print(f"{len(problems)} problem(s):")
        for p in problems:
            print("  " + p)
        sys.exit(1)
    print("ok: every quote matches its source")


if __name__ == "__main__":
    main()
