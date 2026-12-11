<script lang="ts">
  import "$lib/landing.css";
  import { SITE } from "$lib/site";

  let { children } = $props();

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
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin="anonymous" />
  <link
    rel="stylesheet"
    href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700&family=Cormorant+Garamond:wght@500;600;700&family=IM+Fell+English&family=Literata:wght@400;700&display=swap"
  />
</svelte:head>

{@render children()}
