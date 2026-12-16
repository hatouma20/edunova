<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

/** Courbe d'une valeur par jour, sans bibliothèque : un tracé SVG lisible aussi par un lecteur d'écran. */
const props = defineProps<{ values: number[]; label: string; from?: string; to?: string; legend?: string; labels?: string[] }>()

/** Largeur du tracé = largeur réelle du cadre : les textes gardent leur taille, seule la courbe s'étire. */
const W = ref(440)
const H = 150
const box = ref<HTMLElement>()
let watcher: ResizeObserver | undefined
onMounted(() => {
  if (!box.value || typeof ResizeObserver === 'undefined') return
  watcher = new ResizeObserver(([entry]) => {
    if (entry.contentRect.width > 200) W.value = Math.round(entry.contentRect.width)
  })
  watcher.observe(box.value)
})
onBeforeUnmount(() => watcher?.disconnect())
const PAD = { top: 14, right: 12, bottom: 8, left: 28 }
const top = computed(() => Math.max(4, Math.ceil(Math.max(0, ...props.values) / 4) * 4))
const x = (index: number) => PAD.left + (index * (W.value - PAD.left - PAD.right)) / Math.max(props.values.length - 1, 1)
const y = (value: number) => PAD.top + (1 - value / top.value) * (H - PAD.top - PAD.bottom)
const points = computed(() => props.values.map((value, index) => [x(index), y(value)] as const))
/** Courbe lissée (Catmull-Rom convertie en Bézier) : plus douce qu'une ligne brisée. */
const line = computed(() => {
  const p = points.value
  if (p.length < 2) return ''
  let d = `M${p[0][0]},${p[0][1]}`
  for (let i = 0; i < p.length - 1; i++) {
    const [x0, y0] = p[Math.max(i - 1, 0)]
    const [x1, y1] = p[i]
    const [x2, y2] = p[i + 1]
    const [x3, y3] = p[Math.min(i + 2, p.length - 1)]
    const clamp = (v: number) => Math.min(Math.max(v, PAD.top), H - PAD.bottom)
    d += ` C${x1 + (x2 - x0) / 6},${clamp(y1 + (y2 - y0) / 6)} ${x2 - (x3 - x1) / 6},${clamp(y2 - (y3 - y1) / 6)} ${x2},${y2}`
  }
  return d
})
const area = computed(() => (line.value ? `${line.value} L${x(props.values.length - 1)},${H - PAD.bottom} L${x(0)},${H - PAD.bottom} Z` : ''))
const ticks = computed(() => [0, 1, 2, 3, 4].map((i) => ({ value: (top.value * i) / 4, y: y((top.value * i) / 4) })))
const last = computed(() => points.value[points.value.length - 1])
const lastValue = computed(() => props.values[props.values.length - 1] ?? 0)
/** Bulle au-dessus du dernier point ; calée dans le cadre pour ne pas sortir du tracé. */
const bubble = computed(() => {
  const [px, py] = last.value ?? [0, 0]
  const w = String(lastValue.value).length * 7 + 18
  return { x: Math.min(px - w / 2, W.value - PAD.right - w), y: Math.max(py - 30, 2), w }
})
const total = computed(() => props.values.reduce((sum, value) => sum + value, 0))
</script>

<template>
  <figure ref="box" class="m-0">
    <p v-if="legend" class="mb-1 flex items-center justify-end gap-2 text-xs font-medium text-slate-600"><span class="size-2.5 rounded-full bg-brand-600" aria-hidden="true" />{{ legend }}</p>
    <svg :viewBox="`0 0 ${W} ${H}`" role="img" :aria-label="`${label} : ${total}`" class="h-auto w-full">
      <defs>
        <linearGradient id="area-fill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="var(--color-brand-500)" stop-opacity="0.28" />
          <stop offset="1" stop-color="var(--color-brand-500)" stop-opacity="0" />
        </linearGradient>
      </defs>
      <g class="text-slate-400" font-size="10.5">
        <g v-for="tick in ticks" :key="tick.value">
          <line :x1="PAD.left" :x2="W - PAD.right" :y1="tick.y" :y2="tick.y" class="stroke-slate-200" stroke-dasharray="3 4" />
          <text :x="PAD.left - 8" :y="tick.y + 4" text-anchor="end" fill="currentColor" dir="ltr">{{ tick.value }}</text>
        </g>
      </g>
      <path :d="area" fill="url(#area-fill)" />
      <path :d="line" fill="none" class="stroke-brand-600" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" />
      <g v-if="last">
        <circle :cx="last[0]" :cy="last[1]" r="9" class="fill-brand-600/15" />
        <circle :cx="last[0]" :cy="last[1]" r="4.5" class="fill-brand-600 stroke-surface" stroke-width="2" />
        <g v-if="legend">
          <rect :x="bubble.x" :y="bubble.y" :width="bubble.w" height="20" rx="6" class="fill-brand-700" />
          <text :x="bubble.x + bubble.w / 2" :y="bubble.y + 14" text-anchor="middle" font-size="11" font-weight="700" fill="#fff" dir="ltr">{{ lastValue }}</text>
        </g>
      </g>
    </svg>
 <figcaption v-if="labels?.length" class="mt-1 flex justify-between ps-[5%] text-[0.7rem] text-slate-500">
      <span v-for="(item, index) in labels" :key="index">{{ item }}</span>
    </figcaption>
    <figcaption v-else-if="from || to" class="mt-1 flex justify-between ps-[5%] text-xs text-slate-500">
      <span>{{ from }}</span><span>{{ to }}</span>
    </figcaption>
  </figure>
</template>
