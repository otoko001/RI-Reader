# RI Reader

Static webnovel reader (SvelteKit) using the LOTM-Reader pipeline. See `NOTICE.md`.
Reverend Insanity is by Gu Zhen Ren; a translation does not transfer rights in the original text. Honor takedown requests.

## Pipeline (same as LOTM-Reader)

| Workflow | Trigger | What it does |
|---|---|---|
| `deploy-website.yml` | 1st & 15th of each month, or manual | copies `images/` to the site, runs `scripts/build_web.py`, builds SvelteKit, deploys to Cloudflare Pages (`ri-reader`) |
| `process-images.yml` | push touching `images/**`, or manual | `scripts/optimize_images.py`: ImageMagick renames to a clean name, converts to WebP, deletes the original, commits |
| `generate-epub.yml` | 1st of each month, or manual | `scripts/images_epub.py` + `scripts/build_epub.py`: Default (EPUB3/WebP) and Legacy (EPUB2/grayscale JPG) EPUBs, published as a GitHub Release |

Chapters are plain Markdown in `chapters/ri/main/`; edit them directly. Images live in `images/` and are referenced as
`../../../images/ri/media/name.jpg` (served as `.webp`). The EPUB cover is `images/ri/cover.*`.
Secrets: `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`. Pushes do not deploy by themselves: run **Build & Deploy Website** manually when you want a deploy.

## One-time conversion of your EPUB to this format (run locally)

```bash
pip install python-frontmatter imagesize pyyaml pillow   # + pandoc
python scripts/import_chapters.py path/to/book.epub --book ri --tl main
```
This writes `chapters/ri/main/*.md` and extracts illustrations to `images/ri/media/` with the path/name convention above.
Commit both; `process-images.yml` then converts the images to WebP. Re-running the importer replaces the numbered chapters
and `images/ri/media/`. SVG/GIF illustrations are not supported by this pipeline (GIF/BMP are converted to PNG; SVG is warned about).
