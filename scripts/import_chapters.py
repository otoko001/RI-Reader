"""Convert your translation into the chapter format this site expects.

Usage (run from repo root):
  # a folder of files, one chapter per file (.md .txt .docx), sorted naturally
  python scripts/import_chapters.py path/to/folder

  # one big file containing every chapter (.md .txt .docx .epub)
  python scripts/import_chapters.py path/to/all.docx
  python scripts/import_chapters.py path/to/book.epub

Chapters in a single file are split on lines like:
  "Chapter 12: Title", "Chapter 12 - Title", "# Chapter 12 Title"

Options:
  --book ri --tl main        folder names (must match src/lib/site.ts)
  --per-volume 100           group chapters into "Volume N" sections of this size
Requires pandoc for .docx and .epub.  `pip install python-frontmatter pyyaml`
"""
import argparse
import re
import subprocess
from pathlib import Path

import yaml

HEAD = re.compile(r"^\s*(?:#+\s*)?(?:chapter|ch\.?)\s*(\d+)\s*[:\-–—.]?\s*(.*?)\s*$", re.I)


def natural(p: Path):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.name)]


def read_text(p: Path) -> str:
    if p.suffix.lower() in {".docx", ".epub"}:
        return subprocess.run(
            ["pandoc", str(p), "-t", "markdown-raw_html-native_divs-native_spans-header_attributes-link_attributes-fenced_divs-bracketed_spans", "--markdown-headings=atx", "--wrap=none"],
            check=True, capture_output=True, text=True, encoding="utf-8",
        ).stdout
    return p.read_text(encoding="utf-8")


def split_chapters(text: str):
    chapters, cur = [], None
    for line in text.splitlines():
        m = HEAD.match(line)
        if m:
            cur = {"num": int(m.group(1)), "title": m.group(2), "lines": []}
            chapters.append(cur)
        elif cur is not None:
            cur["lines"].append(line)
    return [(c["title"] or f"Chapter {c['num']}", "\n".join(c["lines"]).strip()) for c in chapters]


ANY_HEAD = re.compile(r"^#{1,2}\s+(.+?)\s*$")


def split_by_headings(text: str):
    """Fallback for EPUBs whose headings don't say 'Chapter N': split on # / ## headings."""
    chapters, cur = [], None
    for line in text.splitlines():
        m = ANY_HEAD.match(line)
        if m:
            cur = {"title": m.group(1), "lines": []}
            chapters.append(cur)
        elif cur is not None:
            cur["lines"].append(line)
    return [(c["title"], "\n".join(c["lines"]).strip()) for c in chapters]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("--book", default="ri")
    ap.add_argument("--tl", default="main")
    ap.add_argument("--per-volume", type=int, default=100)
    a = ap.parse_args()

    src = Path(a.source)
    chapters = []
    if src.is_dir():
        for f in sorted((p for p in src.iterdir() if p.suffix.lower() in {".md", ".txt", ".docx"}), key=natural):
            text = read_text(f).strip()
            first, _, rest = text.partition("\n")
            m = HEAD.match(first)
            if m:
                chapters.append((m.group(2) or f.stem, rest.strip()))
            else:
                chapters.append((f.stem, text))
    else:
        text = read_text(src)
        chapters = split_chapters(text)
        if not chapters:
            chapters = split_by_headings(text)
            if chapters:
                print("No 'Chapter N' headings found; split on # / ## headings instead. Check the result.")
    if not chapters:
        raise SystemExit("No chapters found. Check the heading format (see --help).")

    out = Path("chapters") / a.book / a.tl
    out.mkdir(parents=True, exist_ok=True)
    for i, (title, body) in enumerate(chapters, 1):
        vol = (i - 1) // a.per_volume + 1
        fm = {"category": f"Volume {vol}", "index": i, "section": f"vol{vol}", "slug": i, "title": title}
        text = f"---\n{yaml.safe_dump(fm, allow_unicode=True, sort_keys=True)}---\n\n## Chapter {i}: {title}\n\n{body}\n"
        (out / f"{i:04d}.md").write_text(text, encoding="utf-8")

    master = out / "0000.md"
    if not master.exists():
        vols = sorted({(i - 1) // a.per_volume + 1 for i in range(1, len(chapters) + 1)})
        body = "\n\n".join(f"# Volume {v}\n\n<!-- [vol{v}] -->" for v in vols)
        meta = {
            "metaBook": a.book, "metaTl": a.tl,
            "title": [{"type": "main", "text": "Reverend Insanity"}],
            "creator": [{"role": "author", "text": "Gu Zhen Ren"}],
            "identifier": [{"scheme": "URN", "text": f"urn:uuid:{a.book}-{a.tl}"}],
            "language": "en",
        }
        master.write_text(f"---\n{yaml.safe_dump(meta, allow_unicode=True, sort_keys=False)}---\n\n{body}\n", encoding="utf-8")
    print(f"Wrote {len(chapters)} chapters to {out}")


if __name__ == "__main__":
    main()
