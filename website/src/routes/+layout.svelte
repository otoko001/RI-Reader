<script lang="ts">
  import "../app.css";
  import Background from "$lib/Background.svelte";

  let { children } = $props();
</script>

<Background />
{@render children()}
