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

1. **Edit `website/src/lib/site.ts`**: translator name, synopsis, site URL, contact email.
2. **Edit `chapters/ri/main/0000.md`**: EPUB metadata (title, translator).
3. **Delete the 3 placeholder chapters** in `chapters/ri/main/` (the importer overwrites `0001-0003`).
4. Chapter format: `chapters/ri/main/0001.md` with front matter `slug, index, title, section, category`.
   Images: put them in `images/`, reference as `![alt](../../../images/x.jpg)`; they are served as `.webp`
   (convert them to webp yourself).
5. EPUB: `python scripts/build_epub.py` -> `./epub`.
6. Deploy: `.github/workflows/deploy-website.yml` builds and pushes to Cloudflare Pages
   (needs `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` secrets), or upload `website/build/` anywhere static.

## Comments (Giscus)
Per-chapter comments live in `website/src/lib/reader/Comments.svelte` (toggle: Settings -> Show Comments).
One-time setup, then fill `SITE.comments` in `website/src/lib/site.ts`:
1. Create a **public** GitHub repo (can be this one) and enable **Discussions**.
2. Add a Discussions category (format: *Announcements*), e.g. "Chapter Comments".
3. Install the Giscus app: https://github.com/apps/giscus (grant it that repo).
4. Open https://giscus.app, enter the repo + category, and copy `repo`, `repoId`, `category`, `categoryId`.
Each chapter gets its own thread (`ri/main/<n>`), created automatically on the first comment.

## Removed from the original
Info banner/ads, donation page, GitHub edit links, LOTM/COI artwork and text.

## Rights
Reverend Insanity is by Gu Zhen Ren. A translation does not transfer the rights in the original text.
Set a real contact address in `site.ts` and honor takedown requests.
