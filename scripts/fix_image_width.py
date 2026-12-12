#!/usr/bin/env python3
"""Make chapter images fill the text column (website + EPUB), keeping aspect ratio.

Run from the repo root:  python scripts/fix_image_width.py
"""
import re
import sys
from pathlib import Path

READER = Path("website/src/routes/(reader)/reader.css")
EPUB = Path("scripts/epub.css")

READER_NEW = """.chapter-content img {
  display: block;
  width: 100%;
  max-width: 100%;
  height: auto;
  max-height: none;
  margin: 1.5em auto;
  border-radius: 0.5em;
}

.chapter-content figure {
  width: 100%;
  margin: 1.5em 0;
}
"""

EPUB_NEW = """img {
  display: block;
  width: 100%;
  max-width: 100%;
  height: auto;
  max-height: none;
  margin: 1.5em auto;
  page-break-inside: avoid;
}
"""


def patch(path, pattern, new, marker):
    if not path.exists():
        sys.exit(f"Not found: {path} (run from the repo root)")
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    if marker in text:
        print(f"Already patched: {path}")
        return
    nl = "\r\n" if "\r\n" in text else "\n"
    new_text, n = re.subn(pattern, new.replace("\n", nl), text, count=1, flags=re.S)
    if n != 1:
        sys.exit(f"Could not find the img rule to replace in {path}")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(new_text)
    print(f"Patched: {path}")


patch(READER, r"img\s*\{\s*border-radius:\s*0\.5em;\s*max-height:\s*85vh;\s*width:\s*auto;\s*margin:\s*auto;\s*\}\s*\n", READER_NEW, ".chapter-content img {")
patch(EPUB, r"/\* 2\. The Image \*/\s*\nimg\s*\{.*?\}\s*\n", "/* 2. The Image */\n" + EPUB_NEW, "width: 100%;\n  max-width: 100%;\n  height: auto;\n  max-height: none;")
