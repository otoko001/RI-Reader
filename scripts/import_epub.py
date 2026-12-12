#!/usr/bin/env python3
"""Convert an EPUB into this site's chapter .md files AND extract its images.

Run from the repo root:

  python scripts/import_epub.py path/to/book.epub
  python scripts/import_epub.py path/to/book.epub --book ri --tl main

What it does
  * Footnotes/endnotes are kept. Every in-text note link becomes a Pandoc
    footnote  [^c12n1]  and the note text is written as  [^c12n1]: ...  at the
    end of that chapter's .md file. The website (Pandoc + littlefoot) and the
    EPUB build (build_epub.py) both turn these back into footnotes.
    Labels are unique per chapter so nothing collides when a whole volume is
    built into one EPUB.
  * Images are extracted to images/<book>/ (cleaned names, same rules as
    scripts/optimize_images.py) and referenced from the chapters as
    ../../../images/<book>/<name>.<ext>
  * Chapters are split on "Chapter N" headings (falls back to # / ## headings).
  * Volumes: the entry after the last chapter of each volume ("Volume 3: Title")
    ends that volume. Change what counts as that entry with --volume-pattern.
  * Existing chapters/<book>/<tl>/NNNN.md files (not 0000.md) are replaced.

Requires: pandoc, and  pip install beautifulsoup4 pyyaml pillow
"""
import argparse
import posixpath
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from urllib.parse import unquote, urldefrag

import yaml
from bs4 import BeautifulSoup, NavigableString

try:
    from PIL import Image
except ImportError:  # only needed for gif/bmp/tiff conversion
    Image = None

MD_FORMAT = "markdown-raw_html-native_divs-native_spans-header_attributes-link_attributes-fenced_divs-bracketed_spans"

HEAD_STRICT = re.compile(r"^#{1,6}\s*(?:chapter|ch\.?)\s*(\d+)\s*[:\-–—.]?\s*(.*?)\s*$", re.I)
HEAD_LOOSE = re.compile(r"^\s*(?:#+\s*)?(?:chapter|ch\.?)\s*(\d+)\s*[:\-–—.]?\s*(.*?)\s*$", re.I)
ANY_HEAD = re.compile(r"^#{1,2}\s+(.+?)\s*$")
ATX = re.compile(r"^#{1,6}\s+(.+?)\s*$")

NOTE_TYPES = {"footnote", "endnote", "rearnote", "note", "footnotes", "endnotes", "rearnotes", "notes"}
NOTE_ROLES = {"doc-footnote", "doc-endnote", "doc-footnotes", "doc-endnotes", "doc-notes"}
NOTE_CLASS = re.compile(r"(foot|end|rear)notes?|^fn$|^note$|^notes$", re.I)
NOTE_ID = re.compile(r"^(fn|ftn|footnote|endnote|note)[-_:]?\d+", re.I)
LABEL = re.compile(r"^[\[\(]?\s*(\d{1,4}|[*†‡§¶#]+)\s*[\]\)]?[.:]?$")
BACKLINK_TEXT = {"↩", "↩︎", "↑", "⏎", "↵", "back", "return", "^"}
BLOCK_TAGS = ("li", "p", "aside", "dd", "div", "section", "blockquote")
EXTERNAL = re.compile(r"^(https?:|mailto:)", re.I)
HEADING_TAGS = ["h1", "h2", "h3", "h4", "h5", "h6"]


def tokens(el, attr):
    v = el.get(attr)
    if not v:
        return set()
    if isinstance(v, list):
        v = " ".join(v)
    return set(v.lower().split())


def clean_name(stem):
    clean = re.sub(r"[^a-zA-Z0-9_]", "", stem)[:30]
    return clean or "img"


# --------------------------------------------------------------------------
# EPUB reading
# --------------------------------------------------------------------------
class Doc:
    def __init__(self, path, soup):
        self.path = path
        self.soup = soup
        self.body = soup.find("body") or soup


def read_epub(epub_path):
    z = zipfile.ZipFile(epub_path)
    container = ET.fromstring(z.read("META-INF/container.xml"))
    opf_path = container.find(".//{*}rootfile").attrib["full-path"]
    opf_dir = posixpath.dirname(opf_path)
    opf = ET.fromstring(z.read(opf_path))

    manifest = {}
    for it in opf.findall(".//{*}manifest/{*}item"):
        href = posixpath.normpath(posixpath.join(opf_dir, unquote(it.attrib["href"])))
        manifest[it.attrib["id"]] = {
            "path": href,
            "type": it.attrib.get("media-type", ""),
            "props": it.attrib.get("properties", ""),
        }

    docs = []
    for ref in opf.findall(".//{*}spine/{*}itemref"):
        item = manifest.get(ref.attrib["idref"])
        if not item or "nav" in item["props"].split():
            continue
        if item["type"] not in ("application/xhtml+xml", "text/html"):
            continue
        if item["path"] not in z.namelist():
            continue
        soup = BeautifulSoup(z.read(item["path"]), "html.parser")
        docs.append(Doc(item["path"], soup))

    meta = {}
    t = opf.find(".//{*}metadata/{*}title")
    c = opf.find(".//{*}metadata/{*}creator")
    meta["title"] = (t.text or "").strip() if t is not None and t.text else None
    meta["creator"] = (c.text or "").strip() if c is not None and c.text else None

    cover_path = None
    for it in manifest.values():
        if "cover-image" in it["props"].split():
            cover_path = it["path"]
    if cover_path is None:
        cm = opf.find(".//{*}metadata/{*}meta[@name='cover']")
        if cm is not None and cm.attrib.get("content") in manifest:
            cover_path = manifest[cm.attrib["content"]]["path"]
    return z, docs, meta, cover_path


def resolve(doc_path, href):
    """href inside a document -> (zip path, fragment) or None for external links."""
    if not href or EXTERNAL.match(href):
        return None
    p, frag = urldefrag(href)
    if not p:
        return doc_path, frag
    return posixpath.normpath(posixpath.join(posixpath.dirname(doc_path), unquote(p))), frag


# --------------------------------------------------------------------------
# Footnote detection
# --------------------------------------------------------------------------
def is_note_container(el):
    """True if el, or any ancestor, is marked as a footnote/endnote."""
    cur = el
    while cur is not None and getattr(cur, "name", None) not in (None, "[document]", "body", "html"):
        if tokens(cur, "epub:type") & NOTE_TYPES or tokens(cur, "role") & NOTE_ROLES:
            return True
        if any(NOTE_CLASS.search(c) for c in tokens(cur, "class")):
            return True
        if NOTE_ID.match(cur.get("id") or ""):
            return True
        cur = cur.parent
    return False


def note_block(target):
    """The element that holds the full text of the note a link points to."""
    cur = target
    if cur.name in BLOCK_TAGS:
        return cur
    for parent in target.parents:
        if parent.name in BLOCK_TAGS:
            return parent
        if parent.name in ("body", "html", "[document]"):
            break
    return target


def find_refs(docs, idmap):
    refs, unresolved = [], 0
    for doc in docs:
        for a in doc.body.find_all("a", href=True):
            tgt = resolve(doc.path, a["href"])
            if tgt is None or not tgt[1]:
                continue
            explicit = "noteref" in tokens(a, "epub:type") or "doc-noteref" in tokens(a, "role")
            el = idmap.get(tgt)
            if el is None:
                if explicit:
                    unresolved += 1
                continue
            if is_note_container(a):  # backlinks inside a note
                continue
            if any(p is el for p in a.parents) or any(p is a for p in el.parents):
                continue
            text = a.get_text(strip=True)
            classes = " ".join(tokens(a, "class"))
            label_like = bool(LABEL.match(text)) and (
                a.find_parent("sup") is not None
                or a.find("sup") is not None
                or re.search(r"note|fn|foot|ref", classes + " " + (a.get("id") or ""), re.I)
            )
            if el.name in HEADING_TAGS or el.find(HEADING_TAGS):
                continue
            if explicit or is_note_container(el) or label_like:
                refs.append((doc, a, el, text))
    return refs, unresolved


def strip_label(block, label_text):
    """Remove the note's own leading number/marker ('1', '[1]', '1.') and backlinks."""
    for a in block.find_all(True):
        if a.name == "a":
            t = a.get_text(strip=True)
            if (
                "doc-backlink" in tokens(a, "role")
                or "backlink" in tokens(a, "epub:type")
                or t.lower() in BACKLINK_TEXT
                or any("back" in c for c in tokens(a, "class"))
            ):
                a.decompose()
    first = next((c for c in block.contents if not (isinstance(c, NavigableString) and not c.strip())), None)
    if first is not None and getattr(first, "name", None) in ("a", "sup", "span", "strong", "b"):
        if LABEL.match(first.get_text(strip=True)):
            first.decompose()
    elif isinstance(first, NavigableString) and label_text:
        stripped = re.sub(r"^\s*[\[\(]?\d{1,4}[\]\)]?[.:]?\s+", "", str(first))
        if stripped != str(first):
            first.replace_with(stripped)


# --------------------------------------------------------------------------
# Main conversion
# --------------------------------------------------------------------------
def extract_images(z, docs, img_dir, book, cover_path):
    img_dir.mkdir(parents=True, exist_ok=True)
    used, mapping, image_tokens = {}, {}, {}

    def save(zip_path):
        if zip_path in mapping:
            return mapping[zip_path]
        stem, ext = posixpath.splitext(posixpath.basename(zip_path))
        ext = ext.lower()
        data = z.read(zip_path)
        name = clean_name(stem)
        if ext in (".gif", ".bmp", ".tif", ".tiff"):
            ext_out = ".png"
        else:
            ext_out = ext
        final = f"{name}{ext_out}"
        n = 2
        while final in used and used[final] != zip_path:
            final = f"{name}_{n}{ext_out}"
            n += 1
        used[final] = zip_path
        dest = img_dir / final
        if ext_out != ext:
            if Image is None:
                print(f"WARNING: Pillow missing, cannot convert {zip_path}; copying as-is")
                final = f"{name}{ext}"
                dest = img_dir / final
                dest.write_bytes(data)
            else:
                import io
                Image.open(io.BytesIO(data)).convert("RGBA" if ext == ".gif" else "RGB").save(dest, "PNG")
        else:
            dest.write_bytes(data)
        mapping[zip_path] = final
        return final

    counter = 0
    for doc in docs:
        for tag in list(doc.body.find_all(["img", "image"])):
            src = tag.get("src") or tag.get("xlink:href") or tag.get("href")
            tgt = resolve(doc.path, src) if src else None
            if tgt is None or tgt[0] not in z.namelist():
                print(f"WARNING: image not found in EPUB: {src}")
                continue
            if tgt[0].lower().endswith(".svg"):
                print(f"WARNING: SVG images are not supported, skipped: {tgt[0]}")
                continue
            name = save(tgt[0])

            caption = ""
            fig = tag.find_parent("figure")
            if fig is not None:
                fc = fig.find("figcaption")
                if fc is not None:
                    caption = fc.get_text(" ", strip=True)
                    fc.decompose()

            counter += 1
            tok = f"ZZIMGZ{counter}ZZ"
            image_tokens[tok] = (name, caption)

            holder = tag.find_parent("svg") if tag.name == "image" else tag
            parent = holder.parent
            if parent is not None and parent.name == "p" and not (
                "".join(t for t in parent.strings if t.strip()).strip()
            ):
                new_p = doc.soup.new_tag("p")
                new_p.string = tok
                parent.replace_with(new_p)
            elif parent is not None and parent.name == "p":
                holder.replace_with(NavigableString(tok))
            else:
                new_p = doc.soup.new_tag("p")
                new_p.string = tok
                holder.replace_with(new_p)

    if cover_path and cover_path in z.namelist() and not list(img_dir.glob("cover.*")):
        ext = posixpath.splitext(cover_path)[1].lower()
        (img_dir / f"cover{ext}").write_bytes(z.read(cover_path))
        print(f"Extracted cover -> {img_dir / ('cover' + ext)}")
    return image_tokens, len(mapping)


def pandoc_md(html):
    return subprocess.run(
        ["pandoc", "-f", "html", "-t", MD_FORMAT, "--markdown-headings=atx", "--wrap=none"],
        input=html, check=True, capture_output=True, text=True, encoding="utf-8",
    ).stdout


VOL_END = "ZZVOLENDZZ"
DEFAULT_VOL = r"^#{1,6}\s*(?:volume|vol\.?)\s*[\divxlc]+\b.*$"


def pandoc_chunks(pieces, size):
    """Convert many small HTML pieces with several pandoc runs (one huge run gets killed on big books)."""
    out = []
    for i in range(0, len(pieces), size):
        out.append(pandoc_md("\n".join(pieces[i:i + size])))
    return "\n\n".join(out)


def split_chapters(text, vol_pattern):
    """Returns (chapters, volume_boundaries). A volume marker is the entry placed
    AFTER the last chapter of each volume; it ends the volume and is not a chapter."""
    vol_re = re.compile(vol_pattern, re.I)
    lines = text.splitlines()
    marked, n_markers = [], 0
    for line in lines:
        st = line.strip()
        if st and len(st) < 160 and not HEAD_LOOSE.match(st) and vol_re.match(st):
            marked.append(VOL_END)
            n_markers += 1
        else:
            marked.append(line)

    def run(regex, use_markers):
        chapters, bounds, cur = [], [], None
        for line in marked:
            if line == VOL_END:
                if use_markers:
                    cur = None
                    if chapters and (not bounds or bounds[-1] != len(chapters)):
                        bounds.append(len(chapters))
                continue
            m = regex.match(line)
            if m:
                if regex is ANY_HEAD:
                    cur = {"num": None, "title": m.group(1), "lines": []}
                else:
                    cur = {"num": int(m.group(1)), "title": m.group(2), "lines": []}
                chapters.append(cur)
            elif cur is not None:
                cur["lines"].append(line)
        return chapters, bounds

    for regex in (HEAD_STRICT, HEAD_LOOSE, ANY_HEAD):
        chapters, bounds = run(regex, regex is not ANY_HEAD)
        if chapters:
            if regex is not HEAD_STRICT:
                print("NOTE: no '# Chapter N' headings found, used a looser split. Check the result.")
            break
    out = []
    for i, c in enumerate(chapters, 1):
        lines = c["lines"]
        title = c["title"]
        if not title:  # "# Chapter 1" followed by a "## Subtitle" heading
            idx = next((k for k, l in enumerate(lines) if l.strip()), None)
            if idx is not None and ATX.match(lines[idx]):
                title = ATX.match(lines[idx]).group(1)
                lines = lines[idx + 1:]
        title = title or f"Chapter {c['num'] or i}"
        out.append((title, "\n".join(lines).strip()))
    return out, bounds, n_markers, marked


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("epub")
    ap.add_argument("--book", default="ri")
    ap.add_argument("--tl", default="main")
    ap.add_argument("--per-volume", type=int, default=100,
                    help="only used if no volume markers are found in the EPUB")
    ap.add_argument("--volume-pattern", default=DEFAULT_VOL,
                    help="regex for the entry placed after the last chapter of each volume "
                         "(default matches a heading like ## Volume 3)")
    args = ap.parse_args()

    z, docs, meta, cover_path = read_epub(args.epub)
    print(f"Read {len(docs)} content files from {args.epub}")

    # strip noise
    for doc in docs:
        for t in doc.body.find_all(["script", "style"]):
            t.decompose()
        for t in [x for x in doc.body.find_all(True)
                  if "pagebreak" in tokens(x, "epub:type") or "doc-pagebreak" in tokens(x, "role")]:
            t.decompose()

    # ---- footnotes -------------------------------------------------------
    idmap = {}
    for doc in docs:
        for el in doc.soup.find_all(True):
            for key in (el.get("id"), el.get("name") if el.name == "a" else None):
                if key:
                    idmap.setdefault((doc.path, key), el)

    refs, unresolved = find_refs(docs, idmap)
    blocks, note_of_block, ref_ids, label_of = [], {}, set(), {}
    for doc, a, target, text in refs:
        blk = note_block(target)
        if id(blk) not in note_of_block:
            note_of_block[id(blk)] = len(blocks) + 1
            blocks.append(blk)
            label_of[note_of_block[id(blk)]] = text
        for el in (a, a.parent if a.parent is not None and a.parent.name == "sup" else None):
            if el is not None and el.get("id"):
                ref_ids.add((doc.path, el["id"]))

    # note html (copied before the originals are removed)
    note_html = {}
    for blk in blocks:
        idx = note_of_block[id(blk)]
        copy = BeautifulSoup(str(blk), "html.parser")
        top = next(c for c in copy.contents if getattr(c, "name", None))
        strip_label(top, label_of[idx])
        for a2 in top.find_all("a", href=True):
            if EXTERNAL.match(a2["href"]):
                continue
            a2.unwrap()
        inner = top.decode_contents().strip()
        if inner:
            note_html[idx] = f"<div>{inner}</div>"

    # replace refs with tokens
    for doc, a, target, text in refs:
        idx = note_of_block[id(note_block(target))]
        holder = a.parent if a.parent is not None and a.parent.name == "sup" and not a.parent.get_text(strip=True).replace(text, "") else a
        holder.replace_with(NavigableString(f"ZZFNREFZ{idx}ZZ"))

    # remove the original note blocks and tidy what is left behind
    for blk in blocks:
        if not getattr(blk, "decomposed", False):
            try:
                blk.decompose()
            except Exception:
                pass
    for doc in docs:
        for el in reversed(doc.body.find_all(["ol", "ul", "section", "aside", "div", "p", "blockquote"])):
            if not el.get_text(strip=True) and not el.find(["img", "image", "svg", "hr", "table", "video"]):
                el.decompose()
        for h in doc.body.find_all(HEADING_TAGS):
            if re.match(r"^(foot|end|rear)?notes?$", h.get_text(strip=True), re.I):
                rest = []
                for sib in h.next_siblings:
                    if getattr(sib, "name", None) in HEADING_TAGS:
                        break
                    rest.append(sib)
                if not any(
                    (isinstance(s, NavigableString) and s.strip())
                    or (getattr(s, "name", None) and (s.get_text(strip=True) or s.find(["img", "svg"])))
                    for s in rest
                ):
                    h.decompose()

    # ---- images ----------------------------------------------------------
    img_dir = Path("images") / args.book
    image_tokens, n_images = extract_images(z, docs, img_dir, args.book, cover_path)

    # ---- dead internal links -> plain text ------------------------------
    for doc in docs:
        for l in doc.body.find_all("a"):
            if not EXTERNAL.match(l.get("href") or ""):
                l.unwrap()

    # ---- pandoc ----------------------------------------------------------
    print("Converting to Markdown with pandoc ...")
    md = pandoc_chunks([f"<div>{doc.body.decode_contents()}</div>" for doc in docs], 50)

    note_pieces = [
        f"<p>ZZNOTEBEGINZ{i}ZZ</p>{h}<p>ZZNOTEENDZ{i}ZZ</p>" for i, h in note_html.items()
    ]
    note_md = {}
    if note_pieces:
        raw = pandoc_chunks(note_pieces, 300)
        for m in re.finditer(r"ZZNOTEBEGINZ(\d+)ZZ\s*(.*?)\s*ZZNOTEENDZ\1ZZ", raw, re.S):
            paras = [p.strip() for p in re.split(r"\n\s*\n", m.group(2).strip()) if p.strip()]
            note_md[int(m.group(1))] = ("\n\n    ".join(p.replace("\n", "\n    ") for p in paras))

    # image tokens -> markdown
    rel_dir = f"../../../images/{args.book}"
    for tok, (name, caption) in image_tokens.items():
        if caption:
            cap = caption.replace("[", "\\[").replace("]", "\\]")
            rep = f"![{cap}]({rel_dir}/{name})"
        else:
            rep = f"![Image]({rel_dir}/{name}){{.hidden-caption}}"
        md = md.replace(tok, rep)

    chapters, bounds, n_markers, marked = split_chapters(md, args.volume_pattern)
    if not chapters:
        raise SystemExit("No chapters found. Check the heading format of the EPUB.")

    if bounds:
        # chapters before boundary k belong to volume k+1 (a trailing marker adds no extra volume)
        vol_of = [1 + sum(1 for b in bounds if b <= i) for i in range(len(chapters))]
        print(f"Volume markers found: {n_markers} -> {max(vol_of)} volumes")
    else:
        vol_of = [(i // args.per_volume) + 1 for i in range(len(chapters))]
        print(f"No volume markers matched; using --per-volume {args.per_volume}.")
        heads = [l for l in marked if ATX.match(l) and not HEAD_LOOSE.match(l)][:10]
        if heads:
            print("Non-chapter headings seen (use --volume-pattern if one of these ends a volume):")
            for h in heads:
                print("   ", h)
    sizes = {}
    for v in vol_of:
        sizes[v] = sizes.get(v, 0) + 1
    print("Chapters per volume:", ", ".join(f"vol{v}={n}" for v, n in sizes.items()))

    # ---- write -----------------------------------------------------------
    out = Path("chapters") / args.book / args.tl
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("[0-9][0-9][0-9][0-9].md"):
        if old.name != "0000.md":
            old.unlink()

    total_notes = missing = 0
    for i, (title, body) in enumerate(chapters, 1):
        defs, k = [], 0

        def repl(m):
            nonlocal k, missing
            idx = int(m.group(1))
            if idx not in note_md:
                missing += 1
                return ""
            k += 1
            label = f"c{i}n{k}"
            defs.append(f"[^{label}]: {note_md[idx]}")
            return f"[^{label}]"

        body = re.sub(r"(\n\s*-{3,}\s*)+$", "", body.rstrip())  # stray rule left before removed notes
        body = re.sub(r"ZZFNREFZ(\d+)ZZ", repl, body)
        total_notes += k
        if defs:
            body = body.rstrip() + "\n\n" + "\n\n".join(defs)

        vol = vol_of[i - 1]
        fm = {"category": f"Volume {vol}", "index": i, "section": f"vol{vol}", "slug": i, "title": title}
        text = f"---\n{yaml.safe_dump(fm, allow_unicode=True, sort_keys=True)}---\n\n## Chapter {i}: {title}\n\n{body}\n"
        (out / f"{i:04d}.md").write_text(text, encoding="utf-8")

    master = out / "0000.md"
    if not master.exists():
        vols = sorted(set(vol_of))
        body = "\n\n".join(f"# Volume {v}\n\n<!-- [vol{v}] -->" for v in vols)
        m = {
            "metaBook": args.book, "metaTl": args.tl,
            "title": [{"type": "main", "text": meta["title"] or args.book}],
            "creator": [{"role": "author", "text": meta["creator"] or "Unknown"}],
            "identifier": [{"scheme": "URN", "text": f"urn:uuid:{args.book}-{args.tl}"}],
            "language": "en",
        }
        master.write_text(f"---\n{yaml.safe_dump(m, allow_unicode=True, sort_keys=False)}---\n\n{body}\n", encoding="utf-8")

    print(f"Wrote {len(chapters)} chapters to {out}")
    print(f"Footnotes: {len(refs)} links found, {total_notes} written, {missing} without text, {unresolved} unresolved links")
    print(f"Images: {n_images} extracted to {img_dir}")
    if unresolved or missing:
        print("WARNING: some footnote links could not be matched to note text. Check the EPUB's note structure.")


if __name__ == "__main__":
    sys.exit(main())
