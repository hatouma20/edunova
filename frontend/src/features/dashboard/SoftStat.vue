<script setup lang="ts">
import { RouterLink } from 'vue-router'
import AppIcon, { type IconName } from '../../components/AppIcon.vue'

/** Carte de chiffre clé claire des maquettes : pastille colorée à gauche, grand nombre, libellé, indication. */
defineProps<{ icon: IconName; value: string | number; unit?: string; label: string; hint?: string; tone: string; to?: string }>()
</script>

<template>
  <li>
    <component :is="to ? RouterLink : 'div'" :to="to" class="card flex h-full items-center gap-4 p-4 transition" :class="to ? 'hover:-translate-y-0.5 hover:shadow-lift' : ''">
      <span class="grid size-14 shrink-0 place-items-center rounded-2xl" :class="tone"><AppIcon :name="icon" class="size-7" /></span>
      <span class="min-w-0">
        <span class="block text-3xl font-extrabold leading-none tracking-tight" dir="ltr">{{ value }}<span v-if="unit" class="text-base font-bold text-slate-500">{{ unit }}</span></span>
        <span class="mt-1 block truncate text-sm font-semibold text-slate-600">{{ label }}</span>
        <span v-if="hint" class="block truncate text-xs text-slate-500">{{ hint }}</span>
      </span>
    </component>
  </li>
</template>
