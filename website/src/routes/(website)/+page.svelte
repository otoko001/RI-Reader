<script lang="ts">
  import { onMount } from "svelte";
  import { fade, fly } from "svelte/transition";
  import { cubicOut } from "svelte/easing";
  import { SITE } from "$lib/site";
  import book_meta from "$lib/meta.json";
  import { THEMES, DEFAULT_THEME, getSavedTheme, setTheme } from "$lib/theme";

  const bookSlug = SITE.bookSlug;
  const meta = book_meta as Record<string, Record<string, { slug: number; title: string; category?: string }[]>>;
  const paragraphs = SITE.synopsis.split("\n\n");

  // --- theme menu (top left) ---
  let theme = $state(DEFAULT_THEME);
  let themeOpen = $state(false);
  let menuEl: HTMLDivElement | undefined = $state();

  function chooseTheme(id: string) {
    theme = id;
    setTheme(id);
    themeOpen = false;
  }
  function onWindowClick(e: MouseEvent) {
    if (themeOpen && menuEl && !menuEl.contains(e.target as Node)) themeOpen = false;
  }
  function onKey(e: KeyboardEvent) {
    if (e.key === "Escape") themeOpen = false;
  }

  // --- intro <-> chapter list ---
  // false = intro screen (cover, Read Now / Download, synopsis); true = chapter list slid in from the right
  let open = $state(false);
  let searchQuery = $state("");
  let selectedTL = $state(SITE.translation);
  let isReversed = $state(false);
  let continueData = $state<{ book: string; tl: string; slug: number | string } | null>(null);
  let synopsisModal = $state<HTMLDialogElement>();

  const availableTLs = Object.keys(meta[bookSlug] || {});
  const chapters = $derived(meta[bookSlug]?.[selectedTL] || []);

  const filteredChapters = $derived.by(() => {
    const q = searchQuery.toLowerCase();
    const list = chapters.filter((ch) => ch.title.toLowerCase().includes(q) || ch.slug.toString().includes(q));
    return isReversed ? [...list].reverse() : list;
  });

  const readHref = $derived(
    continueData
      ? `/read/${continueData.book}/${continueData.tl}/${continueData.slug}`
      : `/read/${SITE.bookSlug}/${SITE.translation}/1`
  );

  // The open state lives in the URL hash (#chapters), so the browser Back button from a chapter returns to the list.
  function syncFromHash() {
    open = location.hash === "#chapters";
    if (open) window.scrollTo({ top: 0 });
  }
  function openList() {
    open = true;
    window.scrollTo({ top: 0 });
    location.hash = "chapters";
  }
  function closeList() {
    open = false;
    location.hash = "";
  }

  onMount(() => {
    theme = getSavedTheme();
    document.documentElement.setAttribute("data-theme", theme);

    syncFromHash();
    try {
      const data = JSON.parse(localStorage.getItem("lastRead") || "null");
      if (data && data.book === bookSlug) continueData = data;
    } catch {
      /* ignore broken history */
    }
    window.addEventListener("hashchange", syncFromHash);
    return () => window.removeEventListener("hashchange", syncFromHash);
  });
</script>

<svelte:window onclick={onWindowClick} onkeydown={onKey} />

<!--
  Intro (open = false)
    PC:    cover + [Read Now | Download] on the left, title + synopsis on the right
    Phone: cover, [Read Now | Download], synopsis
  Click "Read Now" (open = true): the intro fades out, the chapter list slides in from the right and the page
  becomes the book layout (PC: sticky left panel + list; phone: panel on top + list below).
-->
<div class="landing">
  <div class="ri-theme" bind:this={menuEl}>
    <button
      class="ri-theme-btn"
      type="button"
      aria-haspopup="true"
      aria-expanded={themeOpen}
      onclick={() => (themeOpen = !themeOpen)}
    >
      <svg viewBox="0 0 24 24" aria-hidden="true"
        ><path
          d="M12 2C6.49 2 2 6.49 2 12s4.49 10 10 10c1.38 0 2.5-1.12 2.5-2.5 0-.61-.23-1.2-.64-1.67-.08-.1-.13-.21-.13-.33 0-.28.22-.5.5-.5H16c3.31 0 6-2.69 6-6 0-4.96-4.49-9-10-9zm-5.5 9c-.83 0-1.5-.67-1.5-1.5S5.67 8 6.5 8 8 8.67 8 9.5 7.33 11 6.5 11zm3-4C8.67 7 8 6.33 8 5.5S8.67 4 9.5 4s1.5.67 1.5 1.5S10.33 7 9.5 7zm5 0c-.83 0-1.5-.67-1.5-1.5S13.67 4 14.5 4s1.5.67 1.5 1.5S15.33 7 14.5 7zm3 4c-.83 0-1.5-.67-1.5-1.5S16.67 8 17.5 8s1.5.67 1.5 1.5-.67 1.5-1.5 1.5z"
        /></svg
      >
      Theme
    </button>
    {#if themeOpen}
      <ul class="ri-theme-menu" role="menu">
        {#each THEMES as t}
          <li role="none">
            <button
              type="button"
              role="menuitemradio"
              aria-checked={theme === t.id}
              onclick={() => chooseTheme(t.id)}>{t.label}</button
            >
          </li>
        {/each}
      </ul>
    {/if}
  </div>

  <div class="grid min-h-dvh grid-cols-1 overflow-x-clip">
    {#if !open}
      <!-- ============ INTRO ============ -->
      <main class="ri-main col-start-1 row-start-1" out:fade={{ duration: 180 }}>
        <div class="ri-wrap">
          <div class="ri-left">
            <div class="ri-coverbox">
              <div class="hover-3d relative">
                <figure class="ri-cover">
                  <img
                    src={SITE.cover}
                    alt="{SITE.bookTitle} cover"
                    onerror={(e) => ((e.currentTarget as HTMLImageElement).style.display = "none")}
                  />
                </figure>
                <div></div><div></div><div></div><div></div><div></div><div></div><div></div><div></div>
              </div>
            </div>

            <!-- buttons: always side by side -->
            <div class="ri-btns" class:two={!!SITE.downloadUrl}>
              <button type="button" class="ri-btn main" onclick={openList}>Read Now</button>
              {#if SITE.downloadUrl}
                <a
                  class="ri-btn"
                  href={SITE.downloadUrl}
                  target="_blank"
                  rel="noopener noreferrer">Download</a
                >
              {/if}
            </div>
          </div>

          <div class="ri-right ri-panel">
            <h1>{SITE.bookTitle}</h1>
            <p class="ri-by">by {SITE.author}</p>
            <div class="ri-desc">
              {#each paragraphs as para}
                <p>{para}</p>
              {/each}
            </div>
          </div>
        </div>

        <footer class="ri-foot">
          {#each SITE.officialLinks as link}
            <p><a href={link.url} rel="noopener noreferrer">{link.label}</a></p>
          {/each}
          <p>
            {SITE.bookTitle} is the work of {SITE.author}. Rights holders:
            {#if SITE.contactEmail}<a href="mailto:{SITE.contactEmail}">{SITE.contactEmail}</a>{:else}add a contact address in src/lib/site.ts{/if}
            for takedown requests.
          </p>
        </footer>
      </main>
    {:else}
      <!-- ============ BOOK LAYOUT (after Read Now) ============ -->
      <div class="col-start-1 row-start-1 flex min-h-dvh flex-col md:flex-row">
        <aside
          class="ri-side flex w-full flex-col items-center md:sticky md:top-0 md:h-dvh md:w-[35vw]"
          in:fade={{ duration: 350, delay: 120 }}
        >
          <div class="flex w-full flex-col items-center p-6 pt-16 md:p-8 md:pt-16">
            <div class="group relative mb-6">
              <img
                src={SITE.cover}
                alt="{SITE.bookTitle} cover"
                class="ri-side-cover relative w-48 md:w-64"
                onerror={(e) => ((e.currentTarget as HTMLImageElement).style.display = "none")}
              />
            </div>
            <div class="space-y-1 text-center">
              <h1 class="ri-side-title">{SITE.bookTitle}</h1>
              <h2 class="ri-side-by">By: {SITE.author}</h2>
            </div>
          </div>

          <div class="mb-8 flex w-full gap-2 px-6">
            <a href={readHref} class="ri-btn main grow" data-sveltekit-preload-data>
              {continueData ? "Continue Reading" : "Start Reading"}
            </a>
            {#if SITE.downloadUrl}
              <a
                href={SITE.downloadUrl}
                target="_blank"
                rel="noopener noreferrer"
                class="ri-btn ri-btn-icon"
                aria-label="Download EPUB"
              >
                <svg class="size-6" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <path d="M12 3v12" /><path d="m7 10 5 5 5-5" /><path d="M5 21h14" />
                </svg>
              </a>
            {/if}
          </div>

          <div class="w-full grow overflow-hidden px-6 pb-8 md:px-8">
            <div class="hidden h-full md:block">
              <div class="ri-side-syn h-full space-y-3 overflow-y-auto pr-2 text-sm leading-relaxed text-justify">
                {#each paragraphs as para}
                  <p>{para}</p>
                {/each}
              </div>
            </div>
            <button class="ri-syn-btn md:hidden" onclick={() => synopsisModal?.showModal()}>
              <p class="line-clamp-2 text-xs italic">{SITE.synopsis.replace(/\n+/g, " ")}</p>
            </button>
          </div>
        </aside>

        <dialog bind:this={synopsisModal} class="modal modal-bottom sm:modal-middle">
          <div class="modal-box bg-base-200">
            <form method="dialog">
              <button class="btn btn-circle absolute top-2 right-2 btn-ghost btn-sm">✕</button>
            </form>
            <h3 class="mb-4 text-lg font-bold">Synopsis</h3>
            <div class="max-h-[60vh] space-y-3 overflow-y-auto text-sm leading-relaxed opacity-90">
              {#each paragraphs as para}
                <p>{para}</p>
              {/each}
            </div>
          </div>
          <form method="dialog" class="modal-backdrop"><button>close</button></form>
        </dialog>

        <!-- chapter list: slides in from the right -->
        <div
          class="ri-list min-h-dvh w-full md:w-[65vw]"
          in:fly={{ x: 600, duration: 550, easing: cubicOut }}
          out:fly={{ x: 600, duration: 300 }}
        >
          <div class="ri-list-bar sticky top-0 z-10 flex w-full flex-row items-center gap-2 p-4">
            <button class="btn btn-square btn-ghost" onclick={closeList} aria-label="Back to the book page">
              <svg class="size-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <path d="m15 18-6-6 6-6" />
              </svg>
            </button>
            <label class="input grow input-bordered flex items-center gap-2">
              <svg class="size-5 opacity-50" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" />
              </svg>
              <input type="search" bind:value={searchQuery} placeholder="Search title or number..." class="grow" />
            </label>
            <button class="btn btn-square btn-soft btn-primary" onclick={() => (isReversed = !isReversed)} aria-label="Reverse chapter order">
              <svg class="size-6 transition-transform duration-300 {isReversed ? 'rotate-180' : ''}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <path d="m3 8 4-4 4 4" /><path d="M7 4v16" /><path d="m21 16-4 4-4-4" /><path d="M17 20V4" />
              </svg>
            </button>
            {#if availableTLs.length > 1}
              <select class="select select-bordered" bind:value={selectedTL}>
                {#each availableTLs as tl}
                  <option value={tl}>{tl.toUpperCase()}</option>
                {/each}
              </select>
            {/if}
          </div>

          <div class="grid w-full grid-cols-1 gap-2 p-4">
            {#if filteredChapters.length > 0}
              {#each filteredChapters as ch}
                <a
                  href="/read/{bookSlug}/{selectedTL}/{ch.slug}"
                  class="btn relative h-auto w-full justify-start overflow-hidden py-4 text-left shadow-sm transition-transform btn-soft btn-secondary hover:scale-[1.01]"
                >
                  <div class="flex w-full min-w-0 flex-col pr-12">
                    <span class="font-mono text-xs opacity-60">CHAPTER {ch.slug}</span>
                    <span class="block w-full truncate text-base font-bold sm:text-xl">{ch.title}</span>
                    {#if ch.category}
                      <span class="absolute top-2 right-2 badge badge-ghost badge-sm font-mono text-[10px] tracking-widest uppercase opacity-60">{ch.category}</span>
                    {/if}
                  </div>
                </a>
              {/each}
            {:else}
              <div class="flex flex-col items-center justify-center py-20 opacity-30">
                <p class="text-xl font-bold">No chapters found</p>
              </div>
            {/if}
          </div>

          <footer class="mx-auto max-w-xl space-y-1 px-4 pt-2 pb-10 text-center text-xs opacity-60">
            {#each SITE.officialLinks as link}
              <p><a class="link" href={link.url} rel="noopener noreferrer">{link.label}</a></p>
            {/each}
            <p>
              {SITE.bookTitle} is the work of {SITE.author}. Rights holders:
              {#if SITE.contactEmail}<a class="link" href="mailto:{SITE.contactEmail}">{SITE.contactEmail}</a>{:else}add a contact address in src/lib/site.ts{/if}
              for takedown requests.
            </p>
          </footer>
        </div>
      </div>
    {/if}
  </div>
</div>
