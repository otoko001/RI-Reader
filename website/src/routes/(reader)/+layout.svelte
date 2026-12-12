<script lang="ts">
  import "../../app.css";
  import { onMount, onDestroy, tick } from "svelte";
  import { browser } from "$app/environment";
  import { page } from "$app/state";
  import { goto, afterNavigate } from "$app/navigation";
  import Icon from "@iconify/svelte";

  // Components
  import Navbar from "$lib/reader/Navbar.svelte";
  import Comments from "$lib/reader/Comments.svelte";

  // Data
  import { readerState } from "$lib/reader.svelte.ts";
  import bookData from "$lib/meta.json";
  import { SITE } from "$lib/site";
  import { DEFAULT_THEME, getSavedTheme, setTheme } from "$lib/theme";

  let { children } = $props();

  // --- Logic: User Preferences ---
  class UserPreferences {
    config = $state({
      theme: DEFAULT_THEME,
      font: "Alegreya",
      fontSize: 25,
      fontWeight: 450,
      lineHeight: 1.8,
      textAlign: "justify",
      hyphens: false,
      indent: false,
      navbarVisible: true,
      navbarSticky: true,
      solidBackground: true,
      showComments: true,
    });

    constructor() {
      if (browser) {
        this.load();
        $effect(() => {
          localStorage.setItem("readerSettings", JSON.stringify(this.config));
          setTheme(this.config.theme);
        });
      }
    }

    load() {
      const saved = localStorage.getItem("readerSettings");
      if (saved) this.config = { ...this.config, ...JSON.parse(saved) };
      // the theme is shared with the landing page
      this.config.theme = getSavedTheme();
      document.documentElement.setAttribute("data-theme", this.config.theme);
    }

    reset() {
      if (confirm("Reset settings?")) {
        this.config = {
          theme: DEFAULT_THEME,
          font: "Alegreya",
          fontSize: 25,
          fontWeight: 450,
          lineHeight: 1.8,
          textAlign: "justify",
          hyphens: false,
          indent: false,
          navbarVisible: true,
          navbarSticky: true,
          solidBackground: true,
          showComments: true,
        };
      }
    }
  }


  // --- State ---
  const prefs = new UserPreferences();
  let mainContainer: HTMLDivElement;
  let navbarRef: any;


  // 1. Parse URL manually (since page.params is empty)
  const pathSegments = $derived(page.url.pathname.split("/").filter(Boolean));

  // 2. Derive values from URL position
  const bookSlug = $derived(pathSegments[1] ?? SITE.bookSlug);
  const currentTL = $derived(pathSegments[2] ?? SITE.translation);
  const currentChapter = $derived(Number(pathSegments[3]) || 1);

  // Derive chapter metadata directly from meta.json based on URL (ensuring SSR & crawler accuracy)
  const currentChapterMeta = $derived.by(() => {
    const chapters = (bookData as any)[bookSlug]?.[currentTL];
    if (!Array.isArray(chapters)) return null;

    const idx = currentChapter - 1;
    if (chapters[idx] && Number(chapters[idx].slug) === currentChapter) {
      return chapters[idx];
    }
    return chapters.find((ch: any) => Number(ch.slug) === currentChapter) || chapters[idx] || null;
  });

  const chapterSlug = $derived(currentChapterMeta?.slug ?? readerState.ch_meta.slug ?? currentChapter);
  const chapterTitle = $derived(currentChapterMeta?.title || readerState.ch_meta.title || "");

  // 3. Get Total Chapters for the current TL
  const totalChapters = $derived(
    (bookData as any)[bookSlug]?.[currentTL]?.length ?? 1
  );

  let navState = $state({ searchQuery: "", selectedTL: SITE.translation });

  // 4. Sync internal state with URL
  $effect(() => {
    navState.selectedTL = currentTL;
  });

  function readerPathId(url: URL): string | null {
    const p = url.pathname.replace(/\/$/, "").split("/").filter(Boolean);
    if (p[0] !== "read" || p.length < 4) return null;
    return `${p[1]}/${p[2]}/${p[3]}`;
  }

  async function scrollReaderToTop() {
    await tick();

    requestAnimationFrame(() => {
      window.scrollTo({
        top: 0,
        left: 0,
        behavior: "auto",
      });
    });
  }

  // --- Handlers ---

  afterNavigate(async ({ from, to }) => {
    const { littlefoot } = await import("littlefoot");
    littlefoot({
      activateOnHover: true,
      hoverDelay: 50,
      dismissOnUnhover: true,
      buttonTemplate: `<button aria-label="Footnote <% number %>" class="relative btn btn-xs btn-info px-3 py-2 h-3 text-sm mx-1 font-mono"><% number %></button>`,
    });

    if (!browser || !from || !to) return;

    const prevId = readerPathId(from.url);
    const nextId = readerPathId(to.url);
    // When loading a new chapter ensure reader scrolls to top of page
    if (prevId && nextId && prevId !== nextId) {
      await scrollReaderToTop();
    }
  });

  onMount(async () => {
    if (browser) {
      const lastRead = JSON.parse(localStorage.getItem("lastRead") || "{}");
      // Check if saved position matches current URL
      if (lastRead.slug == currentChapter && lastRead.book === bookSlug) {
        window.scrollTo({ top: lastRead.scroll, behavior: "instant" });
      }
      window.addEventListener("scroll", handleScroll);
    }
  });

  onDestroy(() => {
    if (browser) window.removeEventListener("scroll", handleScroll);
  });

  function handleScroll() {
    localStorage.setItem(
      "lastRead",
      JSON.stringify({
        book: bookSlug,
        tl: currentTL,
        slug: currentChapter,
        scroll: window.scrollY,
        timestamp: Date.now(),
      }),
    );
  }

  function toggleFullscreen() {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen().catch(console.error);
    } else {
      document.exitFullscreen();
    }
  }

  function handleKeydown(event: KeyboardEvent) {
    if (["INPUT", "TEXTAREA"].includes((event.target as HTMLElement).tagName))
      return;

    // Use derived URL chapter for navigation
    const slug = currentChapter;
    const key = event.key.toLowerCase();

    switch (key) {
      case "h":
        goto(`/`);
        break;
      case "t":
        navbarRef?.openTOC();
        break;
      case "s":
        navbarRef?.openSettings();
        break;
      case "f":
        toggleFullscreen();
        break;
      case "n":
      case "arrowright":
        // Check if it's the last chapter before navigating
        if (slug < totalChapters) {
          goto(`/read/${bookSlug}/${currentTL}/${slug + 1}`);
        }
        break;
      case "p":
      case "arrowleft":
        if (slug > 1) {
          goto(`/read/${bookSlug}/${currentTL}/${slug - 1}`);
        }
        break;
    }
  }
</script>

<svelte:head>
  <title>{SITE.shortName} {chapterSlug}{chapterTitle ? ` — ${chapterTitle}` : ""}</title>
  <meta name="description" content={`Read ${SITE.shortName} Chapter ${chapterSlug}${chapterTitle ? `: ${chapterTitle}` : ""} online.`} />
  <meta property="og:type" content="article" />
  <meta property="og:site_name" content={SITE.name} />
  <meta property="og:title" content="{SITE.shortName} {chapterSlug}{chapterTitle ? ` — ${chapterTitle}` : ""}" />
  <meta property="og:description" content={`Read ${SITE.shortName} Chapter ${chapterSlug}${chapterTitle ? `: ${chapterTitle}` : ""} online.`} />
  <meta name="twitter:card" content="summary" />
  <meta name="twitter:title" content="{SITE.shortName} {chapterSlug}{chapterTitle ? ` — ${chapterTitle}` : ""}" />
  <meta name="twitter:description" content={`Read ${SITE.shortName} Chapter ${chapterSlug}${chapterTitle ? `: ${chapterTitle}` : ""} online.`} />
</svelte:head>

<svelte:window onkeydown={handleKeydown} />

<div
  bind:this={mainContainer}
  class="min-h-screen w-full text-base-content relative transition-colors duration-200"
  style="
    --chapter-font: {prefs.config.font}, serif; 
    --chapter-size: {prefs.config.fontSize}px; 
    --chapter-weight: {prefs.config.fontWeight};
    --chapter-lh: {prefs.config.lineHeight};
    --chapter-indent: {prefs.config.indent ? '1.5em' : '0'};
    --chapter-align: {prefs.config.textAlign};
    --chapter-hyphens: {prefs.config.hyphens ? 'auto' : 'none'};
    --card-bg-opacity: {prefs.config.solidBackground ? 1 : 0};
  "
>
  <Navbar bind:this={navbarRef} {prefs} {bookSlug} {bookData} bind:navState />

  <main class="mx-auto my-3 max-w-4xl w-full px-6 py-12 md:px-12 z-0 relative">
    <div
      class="absolute inset-0 bg-base-200 -z-10 rounded-box transition-opacity duration-300"
      style="opacity: var(--card-bg-opacity);"
    ></div>

    <article
      class="chapter-content prose prose-lg md:prose-xl max-w-none wrap-break-word"
    >
      {@render children()}
    </article>

    <div class="mt-16 flex items-center justify-between border-t border-base-content/10 pt-8">
      <a
        href={currentChapter <= 1 
            ? `/` 
            : `/read/${bookSlug}/${navState.selectedTL}/${currentChapter - 1}`}
        class="btn btn-soft btn-sm gap-2"
        aria-label={currentChapter <= 1 ? "Go Home" : "Previous Chapter"}
      >
        <Icon icon={currentChapter <= 1 ? "iconamoon:home-light" : "mage:previous"} class="size-5" />
        <span class="hidden sm:inline">{currentChapter <= 1 ? "Home" : "Prev"}</span>
      </a>

      <span class="text-xs font-mono font-bold opacity-50 tracking-wider">
        CH. {chapterSlug}
      </span>

      <a
        href={currentChapter >= totalChapters
            ? `/`
            : `/read/${bookSlug}/${navState.selectedTL}/${currentChapter + 1}`}
        class="btn btn-soft btn-sm gap-2"
        aria-label={currentChapter >= totalChapters ? "Go Home" : "Next Chapter"}
        data-sveltekit-preload-data="viewport"
      >
        <span class="hidden sm:inline">{currentChapter >= totalChapters ? "Home" : "Next"}</span>
        <Icon icon={currentChapter >= totalChapters ? "iconamoon:home-light" : "mage:next"} class="size-5" />
      </a>
    </div>

    {#if prefs.config.showComments}
      <Comments
        term="{bookSlug}/{currentTL}/{currentChapter}"
        theme={prefs.config.theme}
      />
    {/if}
  </main>
</div>

<style>
  .chapter-content {
    font-family: var(--chapter-font);
    font-size: var(--chapter-size);
    line-height: var(--chapter-lh);
    text-align: var(--chapter-align);
    hyphens: var(--chapter-hyphens);
    font-weight: var(--chapter-weight, 400);
  }

  .chapter-content :global(p) {
    text-indent: var(--chapter-indent);
  }

  :global(:fullscreen) {
    width: 100vw;
    height: 100vh;
    overflow-y: auto;
    overflow-x: hidden;
    background-color: var(--color-base-100);
  }
</style>