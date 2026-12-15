<script setup lang="ts">
/** Illustration originale du bandeau administrateur : un ordinateur et un bouclier de confiance. */
</script>

<template>
  <svg viewBox="0 0 260 190" class="h-full max-h-44 w-auto" aria-hidden="true">
    <defs>
      <linearGradient id="adm-s" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#34d399" /><stop offset="1" stop-color="#047857" /></linearGradient>
      <linearGradient id="adm-l" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" /><stop offset="1" stop-color="#dbe4ff" /></linearGradient>
    </defs>
    <ellipse cx="120" cy="176" rx="104" ry="9" fill="#4f46e5" opacity=".18" />
    <path d="M30 168h176l-14-12H44z" fill="#b6c4f5" />
    <rect x="44" y="40" width="148" height="112" rx="10" fill="#1e2a6b" />
    <rect x="52" y="48" width="132" height="96" rx="5" fill="url(#adm-l)" />
    <rect x="60" y="58" width="52" height="7" rx="3.5" fill="#6d83f2" />
    <rect x="60" y="72" width="30" height="40" rx="4" fill="#c7d2fe" /><rect x="64" y="96" width="6" height="12" rx="2" fill="#4f46e5" /><rect x="74" y="88" width="6" height="20" rx="2" fill="#4f46e5" />
    <path d="M98 108l14-12 12 6 16-20 14 8" fill="none" stroke="#4f46e5" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" />
    <rect x="98" y="116" width="72" height="6" rx="3" fill="#c7d2fe" /><rect x="98" y="127" width="48" height="6" rx="3" fill="#c7d2fe" />
    <path d="M196 34l38 14v30c0 26-17 44-38 54-21-10-38-28-38-54V48z" fill="url(#adm-s)" stroke="#ffffff" stroke-width="4" stroke-linejoin="round" />
    <path d="M178 82l13 13 24-26" fill="none" stroke="#ffffff" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" />
    <circle cx="150" cy="30" r="5" fill="#a5b4fc" /><circle cx="236" cy="132" r="4" fill="#c4b5fd" /><circle cx="28" cy="70" r="4" fill="#93c5fd" />
  </svg>
</template>
