<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import AppIcon, { type IconName } from '../../components/AppIcon.vue'

/** Chiffre clé de la maquette enseignant : icône et titre, grand nombre, légende, courbe discrète en bas à droite. */
const props = defineProps<{ icon: IconName; title: string; value: string | number; unit?: string; caption: string; hue: 'violet' | 'blue' | 'green' | 'amber'; to?: string; spark?: number[] }>()
// Classes écrites en entier : Tailwind ne génère pas celles qu'on assemble. Couleurs fixes : la carte reste claire en mode sombre.
const HUES = {
  violet: { card: 'from-[#f3efff] to-[#e4dcff] ring-[#dcd2fb]', icon: 'text-violet-600', line: 'text-violet-500' },
  blue: { card: 'from-[#edf5ff] to-[#d9e9ff] ring-[#c9ddfa]', icon: 'text-blue-600', line: 'text-blue-500' },
  green: { card: 'from-[#ecfaf2] to-[#d6f4e3] ring-[#c4ecd5]', icon: 'text-emerald-600', line: 'text-emerald-500' },
  amber: { card: 'from-[#fff6ea] to-[#ffe8cf] ring-[#fbdcb8]', icon: 'text-amber-500', line: 'text-orange-400' },
} as const
const path = computed(() => {
  const values = props.spark ?? []
  if (values.length < 2 || !values.some(Boolean)) return ''
  const top = Math.max(1, ...values)
  return values.map((v, i) => `${i ? 'L' : 'M'}${(i * 100) / (values.length - 1)},${34 - (v / top) * 30}`).join(' ')
})
</script>

<template>
  <li>
    <component :is="to ? RouterLink : 'div'" :to="to" class="relative flex h-full min-h-[8.5rem] flex-col overflow-hidden rounded-2xl bg-gradient-to-br p-4 text-[#0f172a] shadow-sm ring-1 transition" :class="[HUES[hue].card, to ? 'hover:-translate-y-0.5 hover:shadow-lift' : '']">
      <span class="flex items-center gap-2.5">
        <AppIcon :name="icon" class="size-9 shrink-0" :class="HUES[hue].icon" />
        <span class="text-[0.85rem] font-bold leading-tight">{{ title }}</span>
      </span>
      <span class="mt-2 block text-[2rem] font-extrabold leading-none tracking-tight" dir="ltr">{{ value }}<span v-if="unit" class="text-lg font-bold text-[#475569]">{{ unit }}</span></span>
      <span class="mt-1 block text-[0.8rem] font-medium leading-tight text-[#475569]">{{ caption }}</span>
      <svg v-if="path" viewBox="0 0 100 38" preserveAspectRatio="none" class="pointer-events-none absolute bottom-3 end-3 h-12 w-28 rtl:-scale-x-100" :class="HUES[hue].line" aria-hidden="true">
        <path :d="path" fill="none" stroke="currentColor" stroke-width="2.5" vector-effect="non-scaling-stroke" stroke-linecap="round" stroke-linejoin="round" />
      </svg>
    </component>
  </li>
</template>
