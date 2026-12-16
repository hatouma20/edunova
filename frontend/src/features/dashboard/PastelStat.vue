<script setup lang="ts">
import { RouterLink } from 'vue-router'
import AppIcon, { type IconName } from '../../components/AppIcon.vue'

/** Chiffre clé en carte pastel (maquette parent) : icône et grand nombre sur une ligne, libellé et indication dessous. */
defineProps<{ icon: IconName; value: string | number; unit?: string; label: string; hint?: string; hue: 'green' | 'violet' | 'blue' | 'amber'; to?: string }>()
// Classes écrites en entier : Tailwind ne génère pas celles qu'on assemble. Couleurs fixes : la carte reste claire en mode sombre.
const HUES = {
  green: { card: 'from-[#e6f9ee] to-[#cdf3dd] ring-[#bdeacf]', icon: 'text-emerald-600' },
  violet: { card: 'from-[#efeaff] to-[#ddd6fe] ring-[#d4ccfb]', icon: 'text-violet-600' },
  blue: { card: 'from-[#e5f0ff] to-[#cfe3ff] ring-[#bcd6fb]', icon: 'text-blue-600' },
  amber: { card: 'from-[#fff6df] to-[#ffe9b4] ring-[#fbdc98]', icon: 'text-amber-500' },
} as const
</script>

<template>
  <li>
    <component :is="to ? RouterLink : 'div'" :to="to" class="flex h-full flex-col items-center justify-center gap-0.5 rounded-2xl bg-gradient-to-br px-2 py-3 text-center text-[#0f172a] shadow-sm ring-1 transition" :class="[HUES[hue].card, to ? 'hover:-translate-y-0.5 hover:shadow-lift' : '']">
      <span class="flex items-center justify-center gap-2.5">
        <AppIcon :name="icon" class="size-8 shrink-0" :class="HUES[hue].icon" />
        <span class="text-[1.7rem] font-extrabold leading-none tracking-tight" dir="ltr">{{ value }}<span v-if="unit" class="text-base font-bold text-[#475569]">{{ unit }}</span></span>
      </span>
      <span class="mt-1 line-clamp-2 text-[0.78rem] font-medium leading-tight text-[#475569]">{{ label }}</span>
      <span v-if="hint" class="line-clamp-2 text-[0.72rem] font-semibold leading-tight text-emerald-700">{{ hint }}</span>
    </component>
  </li>
</template>
