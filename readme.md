# Reverend Insanity Reader

A static, fast webnovel reader (SvelteKit + Tailwind/daisyUI, Pandoc for Markdown -> HTML/EPUB),
adapted from LOTM-Reader. See `NOTICE.md`.

## Quick start

```bash
pip install python-frontmatter imagesize pyyaml      # + install pandoc
python scripts/import_chapters.py path/to/book.epub   # or a folder of files, or one .docx/.md/.txt
python scripts/build_web.py                          # generates pages + meta.json
cd website && npm install && npm run dev             # http://localhost:5173/
```

1. **Edit `website/src/lib/site.ts`**: synopsis, site URL, contact email. Cover image goes at `website/static/assets/cover.jpg`.
2. **Edit `chapters/ri/main/0000.md`**: EPUB metadata (title, author).
3. **Delete the 3 placeholder chapters** in `chapters/ri/main/` (the importer overwrites `0001-0003`).
4. Chapter format: `chapters/ri/main/0001.md` with front matter `slug, index, title, section, category`.
   Images: put them in `images/`, reference as `![alt](../../../images/x.jpg)`; they are served as `.webp`
   (convert them to webp yourself).
5. EPUB: `python scripts/build_epub.py` -> `./epub`.
6. Deploy: `.github/workflows/deploy-website.yml` builds and pushes to Cloudflare Pages
   (needs `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` secrets), or upload `website/build/` anywhere static.

## Removed from the original
Comments (Giscus), info banner/ads, donation page, GitHub edit links, LOTM/COI artwork and text.

## Rights
Reverend Insanity is by Gu Zhen Ren. A translation does not transfer the rights in the original text.
Set a real contact address in `site.ts` and honor takedown requests.
