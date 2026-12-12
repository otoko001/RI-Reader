<script lang="ts">
  import { untrack } from "svelte";
  import { SITE } from "$lib/site";

  // `term` identifies the discussion thread, e.g. "ri/main/42" (one thread per chapter).
  let { term, theme }: { term: string; theme: string } = $props();

  const cfg = SITE.comments;
  const configured = !!(cfg.enabled && cfg.repo && cfg.repoId && cfg.categoryId);

  // daisyUI themes that are dark -> use Giscus' dark variant, everything else light.
  const DARK_THEMES = new Set([
    "sunset", "night", "business", "black", "dark", "synthwave", "halloween",
    "forest", "aqua", "luxury", "dracula", "coffee", "dim",
  ]);
  const giscusTheme = $derived(
    DARK_THEMES.has(theme) ? "transparent_dark" : "light",
  );

  let open = $state(false); // comments are only loaded after the reader asks for them
  let host = $state<HTMLDivElement>();

  // (Re)mount Giscus when opened or when the chapter changes.
  $effect(() => {
    if (!open || !host || !configured) return;
    const currentTerm = term;
    const initialTheme = untrack(() => giscusTheme);
    const el = host;

    el.replaceChildren();
    const script = document.createElement("script");
    script.src = "https://giscus.app/client.js";
    script.async = true;
    script.crossOrigin = "anonymous";
    const attrs: Record<string, string> = {
      "data-repo": cfg.repo,
      "data-repo-id": cfg.repoId,
      "data-category": cfg.category,
      "data-category-id": cfg.categoryId,
      "data-mapping": "specific",
      "data-term": currentTerm,
      "data-reactions-enabled": "1",
      "data-emit-metadata": "0",
      "data-input-position": "top",
      "data-theme": initialTheme,
      "data-lang": "en",
      "data-loading": "lazy",
    };
    for (const [k, v] of Object.entries(attrs)) script.setAttribute(k, v);
    el.appendChild(script);

    return () => el.replaceChildren();
  });

  // Switch Giscus theme live without reloading the thread.
  $effect(() => {
    const t = giscusTheme;
    if (!open) return;
    const frame = host?.querySelector<HTMLIFrameElement>("iframe.giscus-frame");
    frame?.contentWindow?.postMessage(
      { giscus: { setConfig: { theme: t } } },
      "https://giscus.app",
    );
  });

  const spoilerExample = `<details>
  <summary>Spoiler Warning</summary>
  Your spoiler text here...
</details>`;
</script>

{#if configured}
  <section id="comments" class="mt-12 border-t border-base-content/10 pt-8">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <h2 class="text-lg font-bold tracking-wide">Comments</h2>
      <button
        class="btn btn-sm {open ? 'btn-soft' : 'btn-primary'}"
        aria-expanded={open}
        aria-controls="comments-body"
        onclick={() => (open = !open)}
      >
        {open ? "Hide Comments" : "Show Comments"}
      </button>
    </div>

    {#if open}
      <div id="comments-body" class="mt-4">
        <div class="collapse collapse-arrow bg-base-100 border border-base-content/10 mb-4">
          <input type="checkbox" aria-label="Chat rules and formatting" />
          <div class="collapse-title text-sm font-semibold">
            Chat Rules &amp; Formatting
          </div>
          <div class="collapse-content text-sm space-y-4">
            <div>
              <h3 class="font-bold">No Spoilers Allowed!</h3>
              <p class="opacity-80">
                Please keep chapter discussions spoiler-free. Sign in with
                GitHub to post.
              </p>
              {#if SITE.community.discord || SITE.community.reddit}
                <div class="flex flex-wrap gap-2 mt-2">
                  {#if SITE.community.discord}
                    <a class="btn btn-xs btn-outline" href={SITE.community.discord} target="_blank" rel="noopener noreferrer">Discuss on Discord</a>
                  {/if}
                  {#if SITE.community.reddit}
                    <a class="btn btn-xs btn-outline" href={SITE.community.reddit} target="_blank" rel="noopener noreferrer">Visit Subreddit</a>
                  {/if}
                </div>
              {/if}
            </div>

            <div>
              <h3 class="font-bold mb-1">Markdown Guide</h3>
              <div class="overflow-x-auto">
                <table class="table table-xs">
                  <thead>
                    <tr><th>Style</th><th>Syntax</th></tr>
                  </thead>
                  <tbody>
                    <tr><td>Bold</td><td><code>**text**</code></td></tr>
                    <tr><td>Italics</td><td><code>*text*</code></td></tr>
                    <tr><td>Code</td><td><code>`text`</code></td></tr>
                    <tr><td>Quote</td><td><code>&gt; text</code></td></tr>
                    <tr><td>Image</td><td><code>![](url)</code></td></tr>
                  </tbody>
                </table>
              </div>
            </div>

            <div>
              <h3 class="font-bold mb-1">How to hide spoilers</h3>
              <p class="opacity-80 mb-1">Use an HTML tag to create a collapsible section:</p>
              <pre class="bg-base-300 rounded-box p-3 text-xs overflow-x-auto"><code>{spoilerExample}</code></pre>
            </div>
          </div>
        </div>

        <div bind:this={host} class="min-h-24"></div>
      </div>
    {/if}
  </section>
{/if}
