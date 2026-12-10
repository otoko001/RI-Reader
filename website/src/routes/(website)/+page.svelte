<script lang="ts">
  import { onMount } from "svelte";
  import { fade, fly } from "svelte/transition";
  import { cubicOut } from "svelte/easing";
  import { SITE } from "$lib/site";
  import book_meta from "$lib/meta.json";

  const bookSlug = SITE.bookSlug;
  const meta = book_meta as Record<string, Record<string, { slug: number; title: string; category?: string }[]>>;

  // false = intro screen (cover, Read Now / Download, synopsis); true = chapter list slid in from the right
  let open = $state(false);
  let searchQuery = $state("");
  let selectedTL = $state(SITE.translation);
  let isReversed = $state(false);
  let continueData = $state<{ book: string; tl: string; slug: number | string } | null>(null);
  let synopsisModal = $state<HTMLDialogElement>();

  const availableTLs = Object.keys(meta[bookSlug] || {});
  const chapters = $derived(meta[bookSlug]?.[selectedTL] || []);
  const paragraphs = SITE.synopsis.split("\n\n");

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

<!--
  Intro (open = false)
    PC:    cover + [Read Now | Download] on the left, title + synopsis on the right, no scrolling
    Phone: cover, title, [Read Now | Download], synopsis
  Click "Read Now" (open = true): the intro fades out, the chapter list slides in from the right and the page
  becomes the book layout (PC: sticky left panel + list; phone: panel on top + list below).
-->
<main class="grid min-h-dvh grid-cols-1 overflow-x-clip">
  {#if !open}
    <section
      class="col-start-1 row-start-1 flex min-h-dvh flex-col justify-center p-5 sm:p-8 md:h-dvh md:overflow-hidden"
      out:fade={{ duration: 180 }}
    >
      <div
        class="mx-auto grid w-full max-w-6xl grid-cols-1 items-center gap-y-5
               md:grid-cols-[minmax(16rem,22rem)_minmax(0,1fr)] md:gap-x-14 md:gap-y-6"
      >
        <!-- cover -->
        <div class="order-1 flex justify-center md:col-start-1 md:row-start-1">
          <div class="hover-3d relative">
            <figure class="rounded-2xl shadow-2xl">
              <img
                src={SITE.cover}
                alt="{SITE.bookTitle} cover"
                class="max-h-[45dvh] w-auto object-cover md:max-h-[58dvh]"
                onerror={(e) => ((e.currentTarget as HTMLImageElement).style.display = "none")}
              />
            </figure>
            <div></div><div></div><div></div><div></div><div></div><div></div><div></div><div></div>
          </div>
        </div>

        <!-- title + synopsis: separate grid items on phones, one block on the right on PC -->
        <div class="contents md:col-start-2 md:row-span-2 md:row-start-1 md:block md:max-h-[88dvh] md:overflow-y-auto md:pr-2">
          <div class="order-2 text-center md:text-left">
            <h1 class="text-4xl font-bold text-primary md:text-5xl xl:text-6xl">{SITE.bookTitle}</h1>
            <p class="mt-2 opacity-70">by {SITE.author}</p>
          </div>
          <div class="order-4 space-y-3 text-base brightness-95 md:mt-5 md:text-[1.05rem] md:leading-relaxed xl:text-lg">
            {#each paragraphs as para}
              <p>{para}</p>
            {/each}
          </div>
        </div>

        <!-- buttons: always side by side -->
        <div class="order-3 flex w-full max-w-sm gap-3 justify-self-center md:col-start-1 md:row-start-2">
          <button type="button" class="btn btn-soft btn-primary flex-1 md:btn-lg" onclick={openList}>Read Now</button>
          {#if SITE.downloadUrl}
            <a
              class="btn btn-soft btn-secondary flex-1 md:btn-lg"
              href={SITE.downloadUrl}
              target="_blank"
              rel="noopener noreferrer">Download</a
            >
          {/if}
        </div>
      </div>

      <footer class="mx-auto mt-8 max-w-xl space-y-1 text-center text-xs opacity-60 md:mt-4">
        {#each SITE.officialLinks as link}
          <p><a class="link" href={link.url} rel="noopener noreferrer">{link.label}</a></p>
        {/each}
        <p>
          Reverend Insanity is the work of {SITE.author}. Rights holders:
          {#if SITE.contactEmail}<a class="link" href="mailto:{SITE.contactEmail}">{SITE.contactEmail}</a>{:else}add a contact address in src/lib/site.ts{/if}
          for takedown requests.
        </p>
      </footer>
    </section>
  {:else}
    <div class="col-start-1 row-start-1 flex min-h-dvh flex-col md:flex-row">
      <aside
        class="flex w-full flex-col items-center border-b border-base-300 bg-base-200/50 md:sticky md:top-0 md:h-dvh md:w-[35vw] md:border-r md:border-b-0"
        in:fade={{ duration: 350, delay: 120 }}
      >
        <div class="flex w-full flex-col items-center p-6 md:p-8">
          <div class="group relative mb-6">
            <div class="absolute -inset-1 rounded-2xl bg-current opacity-10 blur-xl transition-opacity group-hover:opacity-20"></div>
            <img
              src={SITE.cover}
              alt="{SITE.bookTitle} cover"
              class="relative w-48 rounded-xl shadow-2xl transition-transform duration-300 group-hover:scale-[1.02] md:w-64"
              onerror={(e) => ((e.currentTarget as HTMLImageElement).style.display = "none")}
            />
          </div>
          <div class="space-y-1 text-center">
            <h1 class="text-2xl leading-tight font-black text-primary md:text-3xl">{SITE.bookTitle}</h1>
            <h2 class="text-sm font-bold tracking-widest uppercase opacity-70">By: {SITE.author}</h2>
          </div>
        </div>

        <div class="mb-8 flex w-full gap-2 px-6">
          <a href={readHref} class="btn grow font-bold shadow-lg btn-primary" data-sveltekit-preload-data>
            <svg class="size-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M2 4h6a4 4 0 0 1 4 4v12a3 3 0 0 0-3-3H2z" /><path d="M22 4h-6a4 4 0 0 0-4 4v12a3 3 0 0 1 3-3h7z" />
            </svg>
            {continueData ? "Continue Reading" : "Start Reading"}
          </a>
          {#if SITE.downloadUrl}
            <a href={SITE.downloadUrl} target="_blank" rel="noopener noreferrer" class="btn btn-square btn-secondary shadow-lg" aria-label="Download EPUB">
              <svg class="size-6" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <path d="M12 3v12" /><path d="m7 10 5 5 5-5" /><path d="M5 21h14" />
              </svg>
            </a>
          {/if}
        </div>

        <div class="w-full grow overflow-hidden px-6 pb-8 md:px-8">
          <div class="hidden h-full md:block">
            <div class="h-full space-y-3 overflow-y-auto pr-2 text-sm leading-relaxed text-justify opacity-80">
              {#each paragraphs as para}
                <p>{para}</p>
              {/each}
            </div>
          </div>
          <button class="btn h-auto w-full bg-base-300/30 py-3 btn-ghost btn-sm md:hidden" onclick={() => synopsisModal?.showModal()}>
            <p class="line-clamp-2 text-xs italic opacity-70">{SITE.synopsis.replace(/\n+/g, " ")}</p>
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
        class="min-h-dvh w-full bg-base-100/50 backdrop-blur-sm md:w-[65vw]"
        in:fly={{ x: 600, duration: 550, easing: cubicOut }}
        out:fly={{ x: 600, duration: 300 }}
      >
        <div class="sticky top-0 z-10 flex w-full flex-row items-center gap-2 border-b border-white/5 bg-base-100/30 p-4 backdrop-blur-md">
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
            Reverend Insanity is the work of {SITE.author}. Rights holders:
            {#if SITE.contactEmail}<a class="link" href="mailto:{SITE.contactEmail}">{SITE.contactEmail}</a>{:else}add a contact address in src/lib/site.ts{/if}
            for takedown requests.
          </p>
        </footer>
      </div>
    </div>
  {/if}
</main>
