<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import AppIcon, { type IconName } from '../../components/AppIcon.vue'

export type Hue = 'blue' | 'emerald' | 'violet' | 'amber' | 'rose' | 'sky'
const HUES: Record<Hue, string> = {
  blue: 'from-brand-700 to-sky-500',
  emerald: 'from-emerald-700 to-teal-400',
  violet: 'from-violet-700 to-fuchsia-500',
  amber: 'from-amber-600 to-orange-400',
  rose: 'from-rose-700 to-pink-400',
  sky: 'from-sky-700 to-cyan-400',
}

/** Tuile de chiffre clé en dégradé, avec une mini-courbe facultative (une valeur par jour). */
const props = defineProps<{ icon: IconName; value: string | number; label: string; hint?: string; hue: Hue; to?: string; spark?: number[]; alert?: boolean }>()

const path = computed(() => {
  const values = props.spark ?? []
  if (values.length < 2) return ''
  const top = Math.max(1, ...values)
  return values.map((v, i) => `${i ? 'L' : 'M'}${(i * 100) / (values.length - 1)},${28 - (v / top) * 24}`).join(' ')
})
</script>

<template>
  <li>
    <component :is="to ? RouterLink : 'div'" :to="to" class="relative flex h-full min-h-36 flex-col justify-between gap-3 overflow-hidden rounded-2xl bg-gradient-to-br p-5 text-white shadow-sm transition" :class="[HUES[hue], to ? 'hover:-translate-y-0.5 hover:shadow-lift' : '']">
      <div class="flex items-start justify-between gap-3">
        <span class="text-sm font-medium leading-snug text-white/85">{{ label }}</span>
        <span class="relative grid size-10 shrink-0 place-items-center rounded-xl bg-white/20">
          <AppIcon :name="icon" class="size-5" />
          <span v-if="alert" class="absolute -end-1 -top-1 size-3 rounded-full bg-amber-300 ring-2 ring-white/60" aria-hidden="true" />
        </span>
      </div>
      <div>
        <span class="block text-3xl font-extrabold tracking-tight" dir="ltr">{{ value }}</span>
        <span v-if="hint" class="mt-0.5 block text-sm text-white/80">{{ hint }}</span>
      </div>
      <svg v-if="path" viewBox="0 0 100 30" preserveAspectRatio="none" class="pointer-events-none absolute inset-x-0 bottom-0 h-10 w-full opacity-40" aria-hidden="true">
        <path :d="path" fill="none" stroke="currentColor" stroke-width="1.5" vector-effect="non-scaling-stroke" stroke-linecap="round" stroke-linejoin="round" />
      </svg>
    </component>
  </li>
</template>
