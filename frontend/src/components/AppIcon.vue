<script setup lang="ts">
const paths = {
  book: 'M4 5a2 2 0 0 1 2-2h13v15H6a2 2 0 0 0-2 2V5Zm0 15a2 2 0 0 0 2 2h13v-4',
  exam: 'M9 3h6v3H9zM9 4H6v17h12V4h-3M9 13l2 2 4-4',
  teacher: 'M12 3 2 8l10 5 10-5-10-5ZM6 11v5c3 3 9 3 12 0v-5M22 8v6',
  family: 'M8 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6Zm9 1a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5ZM2 20c0-3.5 2.5-6 6-6s6 2.5 6 6m1-5c3.5 0 6 1.8 6 5',
  star: 'm12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3l-5.6 2.9 1.1-6.2L3 9.6l6.2-.9L12 3Z',
  globe: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18ZM3 12h18M12 3c3 3 3 15 0 18-3-3-3-15 0-18Z',
  shield: 'M12 3 4 6v6c0 4.5 3.5 8 8 9 4.5-1 8-4.5 8-9V6l-8-3Zm-3 9 2 2 4-4',
  arrow: 'M5 12h14m-6-6 6 6-6 6',
}
defineProps<{ name: keyof typeof paths }>()
</script>

<template>
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" class="size-6 shrink-0">
    <path :d="paths[name]" />
  </svg>
</template>
