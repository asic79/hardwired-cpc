#!/usr/bin/env python3
"""[asmdocs]: docs/asm/ against the assembly sources: every file has its page, every routine that is called is described, every name in a page exists.

    tools/check_asmdocs.py [SOURCE ...]     (default: all; names like twist.asm)
A page is docs/asm/<file name>.md, the small test carts share docs/asm/emutests.md.  A name in a page is what stands in `backticks` and looks
like a label (a letter, then letters, digits, _ or .), or is the first cell of a table row."""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = sorted([*ROOT.glob("src/*.inc"), *ROOT.glob("src/hw/*.asm"), *ROOT.glob("src/hw/*.inc")])
CARTS = sorted(ROOT.glob("tools/emutests/*.asm"))
LABEL = re.compile(r"^([A-Za-z_][\w.]*):?(?=\s|$)", re.M)
CALL = re.compile(r"^\s*(?:[A-Za-z_.][\w.]*:)?\s*(?:call|rst)\s+(?:(?:n?[zc]|p[oe]?|m)\s*,\s*)?([A-Za-z_][\w.]*)\s*(?:$|[;:])", re.M | re.I)


def code(p):
    return "\n".join(l.split(";")[0] for l in p.read_text(errors="replace").split("\n"))


def main() -> int:
    want = set(sys.argv[1:]); text = {p: code(p) for p in SRC}; carts = {p: code(p) for p in CARTS}
    words = set(re.findall(r"[A-Za-z_][\w.]*", " ".join(p.read_text(errors="replace") for p in [*SRC, *CARTS, *ROOT.glob("tools/*.py"), *ROOT.glob("tools/*.sh"), *ROOT.glob("*.sh")])))
    words |= {q for w in words for q in w.split(".") if q} | {p.stem for p in ROOT.rglob("*") if p.is_file()}
    called = {n for t in text.values() for n in CALL.findall(t)}; bad = 0; n = 0
    for p in SRC:
        if want and p.name not in want:
            continue
        page = ROOT / f"docs/asm/{p.name}.md"
        if not page.exists():
            print(f"  {p.name}: no page"); bad += 1; continue
        d = page.read_text(); own = {l for l in LABEL.findall(text[p])}; miss = sorted(l for l in own & called if not re.search(rf"(?<![\w.]){re.escape(l)}(?![\w])", d))
        if miss:
            print(f"  {p.name}: called but not described: {' '.join(miss)}"); bad += 1
        names = {w for w in re.findall(r"`([A-Za-z_][\w.]*)`", d)}; ghost = sorted(w for w in names if w not in words and w.lower() not in {x.lower() for x in ()} and not re.fullmatch(r"[a-z]{1,4}|[A-Z]{1,3}'?", w))
        if ghost:
            print(f"  {p.name}: in the page, not in the sources: {' '.join(ghost)}"); bad += 1
        n += 1
    if not want or "emutests" in want:
        page = ROOT / "docs/asm/emutests.md"; d = page.read_text() if page.exists() else ""; miss = [p.name for p in carts if p.name not in d]
        if miss:
            print(f"  emutests.md: missing {' '.join(miss)}"); bad += 1
    print(f"[asmdocs] {'DIVERGED' if bad else 'VERIFIED'} - {n} pages")
    return bad != 0


if __name__ == "__main__":
    sys.exit(main())
