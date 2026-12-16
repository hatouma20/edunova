<script setup lang="ts">
import { computed } from 'vue'

export interface Slice {
  label: string
  value: number
  /** Classe Tailwind `stroke-*` du segment et `bg-*` de la pastille de légende. */
  stroke: string
  dot: string
}
const props = defineProps<{ slices: Slice[]; total: number; caption: string; centre?: string; percent?: boolean }>()

const sum = computed(() => props.slices.reduce((s, slice) => s + slice.value, 0) || 1)
const share = (value: number) => `${Math.round((value / sum.value) * 100)}%`

const R = 52
const C = 2 * Math.PI * R
const GAP = 3
/** Chaque segment commence où le précédent finit ; un petit blanc les sépare. */
const arcs = computed(() => {
  let offset = 0
  const sum = props.slices.reduce((s, slice) => s + slice.value, 0) || 1
  return props.slices
    .filter((slice) => slice.value > 0)
    .map((slice) => {
      const length = (slice.value / sum) * C
      const arc = { ...slice, dash: `${Math.max(length - GAP, 0.5)} ${C}`, offset: -offset }
      offset += length
      return arc
    })
})
</script>

<template>
  <div class="flex flex-wrap items-center gap-6">
    <div class="relative size-36 shrink-0">
      <svg viewBox="0 0 140 140" class="size-full -rotate-90" role="img" :aria-label="`${caption} : ${total}`">
        <circle cx="70" cy="70" :r="R" fill="none" class="stroke-slate-100" stroke-width="16" />
        <circle v-for="arc in arcs" :key="arc.label" cx="70" cy="70" :r="R" fill="none" :class="arc.stroke" stroke-width="16" stroke-linecap="butt" :stroke-dasharray="arc.dash" :stroke-dashoffset="arc.offset" />
      </svg>
      <div class="absolute inset-0 grid place-content-center text-center">
        <span class="text-3xl font-extrabold leading-none" dir="ltr">{{ centre ?? total }}</span>
        <span v-if="!centre" class="mt-1 text-xs font-medium text-slate-500">{{ caption }}</span>
      </div>
    </div>
    <ul class="flex min-w-40 flex-1 flex-col gap-2.5 text-sm">
      <li v-for="slice in slices" :key="slice.label" class="flex items-center justify-between gap-3">
        <span class="flex items-center gap-2 text-slate-600"><span class="size-2.5 rounded-full" :class="slice.dot" aria-hidden="true" />{{ slice.label }}</span>
        <span class="font-bold" dir="ltr">{{ percent ? share(slice.value) : slice.value }}</span>
      </li>
    </ul>
  </div>
</template>
