<script lang="ts">
  import { SITE } from "$lib/site";
</script>

<main class="flex min-h-dvh flex-col items-center justify-center gap-8 p-8 text-center">
  <div class="max-w-xl flex flex-col items-center">
    <div class="hover-3d relative mb-6">
      <figure class="rounded-2xl shadow-2xl">
        <img
          src={SITE.cover}
          alt="{SITE.bookTitle} cover"
          class="max-h-[50dvh] w-auto object-cover"
          onerror={(e) => ((e.currentTarget as HTMLImageElement).style.display = "none")}
        />
      </figure>
      <div></div>
      <div></div>
      <div></div>
      <div></div>
      <div></div>
      <div></div>
      <div></div>
      <div></div>
    </div>
    <h1 class="lg:text-6xl text-4xl font-bold text-primary">{SITE.bookTitle}</h1>
    <p class="mt-2 opacity-70">by {SITE.author}</p>
    <div class="py-6 space-y-4 text-base lg:text-lg brightness-95 text-left">
      {#each SITE.synopsis.split("\n\n") as para}
        <p>{para}</p>
      {/each}
    </div>
  </div>

  <a
    class="btn btn-lg btn-soft btn-primary"
    href="/read/{SITE.bookSlug}/{SITE.translation}/1"
    data-sveltekit-preload-data>Read Now</a
  >

  <footer class="max-w-xl text-xs opacity-60 space-y-1">
    {#each SITE.officialLinks as link}
      <p><a class="link" href={link.url} rel="noopener noreferrer">{link.label}</a></p>
    {/each}
    <p>
      Reverend Insanity is the work of {SITE.author}. Rights holders:
      {#if SITE.contactEmail}<a class="link" href="mailto:{SITE.contactEmail}">{SITE.contactEmail}</a>{:else}add a contact address in src/lib/site.ts{/if}
      for takedown requests.
    </p>
  </footer>
</main>
