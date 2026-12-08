"""Generate SvelteKit pages + meta.json from chapters/<book>/<translation>/*.md

Requires: pandoc on PATH, `pip install python-frontmatter imagesize`
Run from repo root:  python scripts/build_web.py
"""
import asyncio
import json
import re
import shutil
import sys
from pathlib import Path

import frontmatter

try:
    import imagesize
except ImportError:  # images are optional
    imagesize = None

CHAPTERS_DIR = Path("chapters")
IMG_STORAGE_DIR = Path("website/static/assets/images")
IMG_PUBLIC_PREFIX = "/assets/images"
TEMPLATE_PATH = Path("website/src/lib/reader/template.svelte")
META_OUTPUT_PATH = Path("website/src/lib/meta.json")
OUTPUT_ROOT = Path("website/src/routes/(reader)/read/")
MAX_CONCURRENT = 50


def process_html_images(html: str) -> str:
    """Rewrite <img> src to /assets/images/<path>.webp and add width/height when known."""

    def replacer(m):
        tag = m.group(0)
        src = re.search(r'src=["\'](.*?)["\']', tag)
        if not src:
            return tag
        norm = src.group(1).replace("\\", "/")
        rel = norm.split("images/")[-1] if "images/" in norm else Path(norm).name
        rel = Path(rel).with_suffix(".webp")
        new_src = f"{IMG_PUBLIC_PREFIX}/{rel.as_posix()}"
        size = ""
        local = IMG_STORAGE_DIR / rel
        if imagesize and local.exists():
            w, h = imagesize.get(local)
            size = f" width={w} height={h}"
        tag = re.sub(r'src=["\'].*?["\']', f'src="{new_src}"', tag)
        return tag.replace("/>", f"{size} />") if "/>" in tag else tag.replace(">", f"{size}>", 1)

    return re.sub(r"<img\s+[^>]*?>", replacer, html, flags=re.DOTALL)


async def convert(sem, content, meta, dest, template):
    async with sem:
        proc = await asyncio.create_subprocess_exec(
            "pandoc", "-f", "markdown", "-t", "html",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        out, err = await proc.communicate(content.encode("utf-8"))
        if err:
            print(f"pandoc warning ({meta.get('title')}): {err.decode()}")
        html = process_html_images(out.decode("utf-8"))
        page = template.replace("<!-- [DATA] -->", html)
        page = page.replace("// [METADATA]", f"let ch_meta = {json.dumps(meta)}")
        page = page.replace("// [IMG_IMPORT]", "")
        dest.write_text(page, encoding="utf-8")


async def main():
    if not TEMPLATE_PATH.exists():
        sys.exit(f"Template not found: {TEMPLATE_PATH}")
    if shutil.which("pandoc") is None:
        sys.exit("pandoc is not installed / not on PATH")
    template = TEMPLATE_PATH.read_text(encoding="utf-8")

    if OUTPUT_ROOT.exists():
        shutil.rmtree(OUTPUT_ROOT)

    meta_map, jobs = {}, []
    for master in sorted(CHAPTERS_DIR.glob("*/*/0000.md")):
        folder = master.parent
        info = frontmatter.load(master)
        book, tl = str(info["metaBook"]), str(info["metaTl"]).lower()
        entries = []
        for f in sorted(folder.glob("*.md")):
            if f.name == "0000.md":
                continue
            post = frontmatter.load(f)
            slug = post.metadata.get("slug")
            if slug is None:
                print(f"skip (no slug): {f}")
                continue
            post.content = re.sub(r"^#(#+)", r"\1", post.content, flags=re.MULTILINE)
            entries.append(post.metadata)
            out_dir = OUTPUT_ROOT / book / tl / str(slug)
            out_dir.mkdir(parents=True, exist_ok=True)
            jobs.append((post.content, post.metadata, out_dir / "+page.svelte"))
        entries.sort(key=lambda m: int(m["slug"]))
        meta_map.setdefault(book, {})[tl] = entries
        print(f"{book}/{tl}: {len(entries)} chapters")

    META_OUTPUT_PATH.write_text(json.dumps(meta_map, indent=2, ensure_ascii=False), encoding="utf-8")
    sem = asyncio.Semaphore(MAX_CONCURRENT)
    await asyncio.gather(*(convert(sem, c, m, d, template) for c, m, d in jobs))
    print(f"Built {len(jobs)} chapter pages.")


if __name__ == "__main__":
    asyncio.run(main())
