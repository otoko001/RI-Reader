"""Build one EPUB per chapters/<book>/<translation>/ folder into ./epub

Run from repo root:  python scripts/build_epub.py
Requires pandoc + `pip install python-frontmatter`.
"""
import datetime
import subprocess
from collections import defaultdict
from pathlib import Path

import frontmatter

out_dir = Path("epub")
out_dir.mkdir(exist_ok=True)
today = datetime.date.today().strftime("%B %d, %Y")

for master_path in sorted(Path("chapters").glob("*/*/0000.md")):
    folder = master_path.parent
    master = frontmatter.load(master_path)
    sections = defaultdict(list)
    for f in folder.glob("*.md"):
        if f.name == "0000.md":
            continue
        post = frontmatter.load(f)
        sections[post["section"]].append({**post.metadata, "content": post.content})

    content = master.content.replace("{{DATE}}", today)
    for section, chapters in sections.items():
        chapters.sort(key=lambda c: int(c["index"]))
        body = "\n\n".join(c["content"].strip() + "\n\n___\n" for c in chapters)
        content = content.replace(f"<!-- [{section}] -->", body)

    title = master["title"][0]["text"]
    md_path = out_dir / f"{master['metaBook']}_{master['metaTl']}.md"
    md_path.write_text(frontmatter.dumps(frontmatter.Post(content, **master.metadata)), encoding="utf-8")
    epub_path = out_dir / f"{title} - {master['metaTl']}.epub"
    cmd = ["pandoc", str(md_path), "-o", str(epub_path), "--to=epub3",
           "--css", "scripts/epub.css", "--toc", "--toc-depth=3", "--split-level=2",
           "--epub-title-page=false"]
    cover = Path("images") / master["metaBook"] / "cover.jpg"
    if cover.exists():
        cmd.append(f"--epub-cover-image={cover}")
    subprocess.run(cmd, check=True)
    md_path.unlink()
    print("Wrote", epub_path)
