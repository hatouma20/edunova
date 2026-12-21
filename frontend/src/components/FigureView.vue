<script setup lang="ts">
import { computed } from 'vue'
import { buildFigure, FIGURE_HEIGHT, FIGURE_WIDTH } from '../lib/figures'

const props = defineProps<{ name: string; query: string; alt: string }>()
const shapes = computed(() => buildFigure(props.name, props.query))
const points = (pts: [number, number][]): string => pts.map((p) => `${p[0]},${p[1]}`).join(' ')
</script>

<template>
  <!-- Figure dessinée par le code (voir lib/figures.ts) : jamais de HTML saisi, seulement des formes. -->
  <figure v-if="shapes.length" class="self-center" dir="ltr" data-test="figure">
    <svg
      :viewBox="`0 0 ${FIGURE_WIDTH} ${FIGURE_HEIGHT}`"
      role="img"
      :aria-label="alt || name"
      class="h-auto w-full max-w-md rounded-xl border border-slate-200 bg-white"
      font-family="system-ui, sans-serif"
    >
      <template v-for="(shape, index) in shapes" :key="index">
        <polygon v-if="shape.t === 'poly'" :points="points(shape.pts)" :fill="shape.fill ?? 'none'" stroke="#334155" stroke-width="2" stroke-linejoin="round" />
        <line v-else-if="shape.t === 'line'" :x1="shape.a[0]" :y1="shape.a[1]" :x2="shape.b[0]" :y2="shape.b[1]" :stroke="shape.color ?? '#334155'" :stroke-width="shape.w ?? 2" :stroke-dasharray="shape.dash ? '6 5' : undefined" stroke-linecap="round" />
        <path v-else-if="shape.t === 'path'" :d="shape.d" :fill="shape.fill ?? 'none'" :stroke="shape.color ?? '#c2410c'" :stroke-width="shape.w ?? 2" :stroke-dasharray="shape.dash ? '6 5' : undefined" stroke-linejoin="round" />
        <circle v-else-if="shape.t === 'circle'" :cx="shape.c[0]" :cy="shape.c[1]" :r="shape.r" :fill="shape.fill ?? 'none'" stroke="#334155" stroke-width="2" />
        <text v-else :x="shape.at[0]" :y="shape.at[1]" :text-anchor="shape.anchor ?? 'middle'" :font-size="shape.size ?? 14" :font-weight="shape.bold ? 700 : 500" :fill="shape.color ?? '#334155'">{{ shape.text }}</text>
      </template>
    </svg>
    <figcaption v-if="alt" dir="auto" class="mt-1 text-center text-sm text-slate-500">{{ alt }}</figcaption>
  </figure>
</template>
