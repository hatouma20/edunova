<script setup lang="ts">
import { RouterLink } from 'vue-router'
import AppIcon, { type IconName } from '../../components/AppIcon.vue'
export type Hue = 'blue' | 'emerald' | 'violet' | 'amber' | 'rose' | 'sky'

/** Tuile de chiffre clé des maquettes : icône, grand nombre, libellé et une ligne d'indication. */
defineProps<{ icon: IconName; value: string | number; label: string; hint?: string; hue: Hue; to?: string }>()
const HUES: Record<Hue, string> = {
  blue: 'from-[#2f6bff] to-[#1d4ed8]',
  emerald: 'from-[#10b981] to-[#047857]',
  violet: 'from-[#8b5cf6] to-[#6d28d9]',
  amber: 'from-[#f59e0b] to-[#d97706]',
  rose: 'from-[#f43f5e] to-[#be123c]',
  sky: 'from-[#0ea5e9] to-[#0369a1]',
}
</script>

<template>
  <li>
    <component :is="to ? RouterLink : 'div'" :to="to" class="flex h-full flex-col items-center justify-center gap-0.5 rounded-2xl bg-gradient-to-b px-3 py-4 text-center text-white shadow-md ring-1 ring-white/30 transition" :class="[HUES[hue], to ? 'hover:-translate-y-0.5 hover:shadow-lg' : '']">
      <AppIcon :name="icon" class="size-6 text-white" />
      <span class="mt-1 text-3xl font-extrabold leading-none tracking-tight" dir="ltr">{{ value }}</span>
      <span class="text-sm font-semibold text-white">{{ label }}</span>
      <span v-if="hint" class="text-xs text-white/85">{{ hint }}</span>
    </component>
  </li>
</template>
