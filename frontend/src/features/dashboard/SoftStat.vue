<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import AppIcon, { type IconName } from '../../components/AppIcon.vue'

/** Carte de chiffre clé claire des maquettes : pastille colorée à gauche, grand nombre, libellé, indication. */
const props = defineProps<{ icon: IconName; value: string | number; unit?: string; label: string; hint?: string; tone: string; to?: string; spark?: number[] }>()
const path = computed(() => {
  const values = props.spark ?? []
  if (values.length < 2 || !values.some(Boolean)) return ''
  const top = Math.max(1, ...values)
  return values.map((v, i) => `${i ? 'L' : 'M'}${(i * 100) / (values.length - 1)},${26 - (v / top) * 22}`).join(' ')
})
</script>

<template>
  <li>
    <component :is="to ? RouterLink : 'div'" :to="to" class="card relative flex h-full items-center gap-3 overflow-hidden p-3.5 transition" :class="to ? 'hover:-translate-y-0.5 hover:shadow-lift' : ''">
      <span class="grid size-12 shrink-0 place-items-center rounded-xl" :class="tone"><AppIcon :name="icon" class="size-6" /></span>
      <span class="min-w-0">
        <span class="block text-2xl font-extrabold leading-none tracking-tight" dir="ltr">{{ value }}<span v-if="unit" class="text-base font-bold text-slate-500">{{ unit }}</span></span>
        <span class="mt-1 line-clamp-2 block text-[0.8rem] font-semibold leading-tight text-slate-600">{{ label }}</span>
        <span v-if="hint" class="line-clamp-2 block text-xs leading-tight text-slate-500">{{ hint }}</span>
      </span>
      <svg v-if="path" viewBox="0 0 100 30" preserveAspectRatio="none" class="pointer-events-none absolute bottom-2 end-3 h-8 w-24 text-brand-500 opacity-60 rtl:-scale-x-100" aria-hidden="true">
        <path :d="path" fill="none" stroke="currentColor" stroke-width="2" vector-effect="non-scaling-stroke" stroke-linecap="round" stroke-linejoin="round" />
      </svg>
    </component>
  </li>
</template>
