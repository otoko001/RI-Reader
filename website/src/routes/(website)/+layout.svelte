<script lang="ts">
  import "../../app.css";
  import { SITE } from "$lib/site";

  let { children } = $props();

  $effect(() => {
    document.documentElement.setAttribute("data-theme", "sunset");
  });
</script>

<svelte:head>
  <title>{SITE.name}</title>
  <meta name="description" content={SITE.tagline} />
  <meta property="og:type" content="website" />
  <meta property="og:title" content={SITE.name} />
  <meta property="og:description" content={SITE.tagline} />
  <meta name="twitter:card" content="summary" />
  <meta name="twitter:title" content={SITE.name} />
  <meta name="twitter:description" content={SITE.tagline} />
</svelte:head>

<div class="fixed inset-0 -z-10 overflow-hidden bg-gradient-to-br from-base-300 via-base-200 to-base-100">
  <img
    src={SITE.background}
    alt=""
    class="w-full h-full object-cover"
    onerror={(e) => ((e.currentTarget as HTMLImageElement).style.display = "none")}
  />
  <div class="absolute inset-0 bg-black/50 backdrop-blur-xs"></div>
</div>

{@render children()}
