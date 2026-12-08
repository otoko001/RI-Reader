<script>
  import "../app.css";
</script>

<main class="relative flex min-h-dvh flex-col items-center justify-center px-6 text-center">
  <div class="max-w-md space-y-6">
    <h2 class="font-serif text-3xl font-bold tracking-tight text-base-content md:text-5xl">[404] Page not found</h2>
    <p class="text-lg leading-relaxed text-base-content/70 italic">That chapter doesn't exist (yet).</p>
    <div class="flex flex-col justify-center gap-4 sm:flex-row">
      <a href="/" class="btn btn-primary btn-lg shadow-lg">Home</a>
      <button onclick={() => window.history.back()} class="btn btn-outline btn-lg">Go Back</button>
    </div>
  </div>
</main>
