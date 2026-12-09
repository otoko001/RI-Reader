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
import shutil
import subprocess
from pathlib import Path

import yaml

# One-time/local conversion helper (NOT part of the CI pipeline).
# Illustrations are extracted to images/<book>/media/ and referenced from the chapters as
#   ../../../images/<book>/media/<name>.<ext>
# which is the path convention build_web.py and build_epub.py expect.
RASTER_OK = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp", ".avif"}


def clean_name(stem: str) -> str:
    """Same rule as scripts/optimize_images.py, so links survive the renaming workflow."""
    return re.sub(r"[^a-zA-Z0-9_]", "", stem)[:30] or "img"


def normalise_media(text: str, book: str) -> str:
    media = Path("images") / book / "media"
    if not media.exists():
        return text
    used, mapping = set(), {}
    for f in sorted(media.iterdir()):
        if not f.is_file():
            continue
        ext = f.suffix.lower()
        if ext in {".gif", ".bmp"}:  # the web build maps every image to .webp, so make these raster-convertible
            from PIL import Image
            with Image.open(f) as im:
                im.convert("RGBA" if "A" in im.getbands() or im.mode == "P" else "RGB").save(f.with_suffix(".png"))
            f.unlink()
            f, ext = f.with_suffix(".png"), ".png"
        elif ext not in RASTER_OK:
            print(f"WARNING: {f.name} ({ext}) is not supported by the image pipeline and will not display.")
        base, n = clean_name(f.stem), 0
        new = f"{base}{ext}"
        while new.lower() in used:
            n += 1
            new = f"{base}{n}{ext}"
        used.add(new.lower())
        target = media / new
        if target != f:
            f.rename(target)
        mapping[f.name if f.suffix.lower() == ext else f.name] = new
    def fix(m):
        name = Path(m.group(2)).name
        stem_match = [k for k in mapping if Path(k).stem == Path(name).stem]
        new = mapping.get(name) or (mapping[stem_match[0]] if stem_match else name)
        return f"{m.group(1)}../../../images/{book}/media/{new}{m.group(3)}"
    return re.sub(r"(\]\()images/" + re.escape(book) + r"/media/([^)]+)(\))", fix, text)

HEAD = re.compile(r"^\s*(?:#+\s*)?(?:chapter|ch\.?)\s*(\d+)\s*[:\-–—.]?\s*(.*?)\s*$", re.I)


def natural(p: Path):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.name)]


def read_text(p: Path, book: str = "ri") -> str:
    if p.suffix.lower() in {".docx", ".epub"}:
        out = subprocess.run(
            ["pandoc", str(p), f"--extract-media={(Path('images') / book).as_posix()}", "-t", "markdown-raw_html-native_divs-native_spans-header_attributes-link_attributes-fenced_divs-bracketed_spans", "--markdown-headings=atx", "--wrap=none"],
            check=True, capture_output=True, text=True, encoding="utf-8",
        ).stdout
        return normalise_media(out, book)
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
    old_media = Path("images") / a.book / "media"
    if old_media.exists():
        shutil.rmtree(old_media)  # drop illustrations from a previous import (cover.* is kept)
    if src.is_dir():
        for f in sorted((p for p in src.iterdir() if p.suffix.lower() in {".md", ".txt", ".docx"}), key=natural):
            text = read_text(f, a.book).strip()
            first, _, rest = text.partition("\n")
            m = HEAD.match(first)
            if m:
                chapters.append((m.group(2) or f.stem, rest.strip()))
            else:
                chapters.append((f.stem, text))
    else:
        text = read_text(src, a.book)
        chapters = split_chapters(text)
        if not chapters:
            chapters = split_by_headings(text)
            if chapters:
                print("No 'Chapter N' headings found; split on # / ## headings instead. Check the result.")
    if not chapters:
        raise SystemExit("No chapters found. Check the heading format (see --help).")

    out = Path("chapters") / a.book / a.tl
    out.mkdir(parents=True, exist_ok=True)

    # Remove previously generated numbered chapter files first. This prevents
    # chapters that disappeared from a newer EPUB from remaining on the site.
    for old in out.glob("*.md"):
        if old.name != "0000.md" and re.fullmatch(r"\d+\.md", old.name):
            old.unlink()

    for i, (title, body) in enumerate(chapters, 1):
        vol = (i - 1) // a.per_volume + 1
        fm = {"category": f"Volume {vol}", "index": i, "section": f"vol{vol}", "slug": i, "title": title}
        text = f"---\n{yaml.safe_dump(fm, allow_unicode=True, sort_keys=True)}---\n\n## Chapter {i}: {title}\n\n{body}\n"
        (out / f"{i:04d}.md").write_text(text, encoding="utf-8")

    # Preserve the repository's book metadata while refreshing its volume list.
    master = out / "0000.md"
    meta = {}
    if master.exists():
        existing = master.read_text(encoding="utf-8")
        if existing.startswith("---\n"):
            parts = existing.split("---", 2)
            if len(parts) >= 3:
                try:
                    meta = yaml.safe_load(parts[1]) or {}
                except yaml.YAMLError:
                    meta = {}
    meta.setdefault("metaBook", a.book)
    meta.setdefault("metaTl", a.tl)
    meta.setdefault("title", [{"type": "main", "text": "Reverend Insanity"}])
    meta.setdefault("creator", [{"role": "author", "text": "Gu Zhen Ren"}])
    meta.setdefault("identifier", [{"scheme": "URN", "text": f"urn:uuid:{a.book}-{a.tl}"}])
    meta.setdefault("language", "en")

    vols = sorted({(i - 1) // a.per_volume + 1 for i in range(1, len(chapters) + 1)})
    body = "\n\n".join(f"# Volume {v}\n\n<!-- [vol{v}] -->" for v in vols)
    master.write_text(
        f"---\n{yaml.safe_dump(meta, allow_unicode=True, sort_keys=False)}---\n\n{body}\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(chapters)} chapters to {out}; removed obsolete generated chapters")


if __name__ == "__main__":
    main()
