<script setup lang="ts">
import { computed } from 'vue'

/** Anneau d'avancement ; `tone` choisit la couleur (`light` pour un fond sombre ou coloré). */
const props = withDefaults(defineProps<{ value: number; max: number; label: string; size?: number; light?: boolean }>(), { size: 96, light: false })

const R = 40
const C = 2 * Math.PI * R
const percent = computed(() => (props.max > 0 ? Math.min(100, Math.round((props.value / props.max) * 100)) : 0))
</script>

<template>
  <div class="relative shrink-0" :style="{ width: `${size}px`, height: `${size}px` }" role="progressbar" :aria-label="label" aria-valuemin="0" aria-valuemax="100" :aria-valuenow="percent">
    <svg viewBox="0 0 100 100" class="size-full -rotate-90" aria-hidden="true">
      <circle cx="50" cy="50" :r="R" fill="none" stroke-width="9" :class="light ? 'stroke-white/20' : 'stroke-slate-200'" />
      <circle cx="50" cy="50" :r="R" fill="none" stroke-width="9" stroke-linecap="round" :class="light ? 'stroke-white' : percent === 100 ? 'stroke-emerald-500' : 'stroke-brand-600'" :stroke-dasharray="C" :stroke-dashoffset="C * (1 - percent / 100)" class="transition-[stroke-dashoffset] duration-700" />
    </svg>
    <span class="absolute inset-0 grid place-items-center font-extrabold" :class="[light ? 'text-white' : '', size >= 90 ? 'text-xl' : 'text-sm']" dir="ltr">{{ percent }}%</span>
  </div>
</template>
