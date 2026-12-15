<script setup lang="ts">
/** `light` : version pour fond clair (en-tête public) ; sinon la version claire sur fond sombre (barre latérale). */
defineProps<{ light?: boolean }>()
</script>

<template>
  <!-- Toque de diplômé : le sigle d'EduNova. Dessin du projet, sans image externe. -->
  <svg viewBox="0 0 64 64" aria-hidden="true" class="shrink-0">
    <defs>
      <linearGradient :id="light ? 'brand-top-l' : 'brand-top'" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" :stop-color="light ? '#4f86ff' : '#ffffff'" />
        <stop offset="1" :stop-color="light ? '#2548d8' : '#b9c8ff'" />
      </linearGradient>
      <linearGradient :id="light ? 'brand-base-l' : 'brand-base'" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" :stop-color="light ? '#2f5fe8' : '#5b8cff'" />
        <stop offset="1" :stop-color="light ? '#162a8c' : '#2d4fe0'" />
      </linearGradient>
    </defs>
    <path d="M32 7 3 21l29 14 29-14L32 7Z" :fill="light ? 'url(#brand-top-l)' : 'url(#brand-top)'" />
    <path d="M14 29v13c0 5 8 10 18 10s18-5 18-10V29L32 38 14 29Z" :fill="light ? 'url(#brand-base-l)' : 'url(#brand-base)'" />
    <path d="M55 24v15" stroke="#ffc83d" stroke-width="2.6" stroke-linecap="round" />
    <circle cx="55" cy="42" r="3.2" fill="#ffc83d" />
  </svg>
</template>
