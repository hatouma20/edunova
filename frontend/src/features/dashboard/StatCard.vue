<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import AppIcon, { type IconName } from '../../components/AppIcon.vue'

export type Tone = 'brand' | 'emerald' | 'amber' | 'sky' | 'rose' | 'violet'
const TONES: Record<Tone, string> = {
  brand: 'bg-brand-50 text-brand-700',
  emerald: 'bg-emerald-100 text-emerald-700',
  amber: 'bg-amber-100 text-amber-700',
  sky: 'bg-sky-100 text-sky-800',
  rose: 'bg-rose-100 text-rose-800',
  violet: 'bg-violet-100 text-violet-800',
}

/** Un chiffre clé ; lien vers la page concernée, souligné par un point (`alert`) quand il demande une action. */
const props = defineProps<{ icon: IconName; value: string | number; label: string; to?: string; alert?: boolean; tone?: Tone; hint?: string }>()
const chip = computed(() => TONES[props.alert ? 'amber' : (props.tone ?? 'brand')])
</script>

<template>
  <li>
    <component :is="to ? RouterLink : 'div'" :to="to" class="card group relative flex h-full flex-col gap-4 p-5" :class="[to ? 'card-link' : '', alert ? 'border-amber-300' : '']">
      <div class="flex items-start justify-between gap-3">
        <span class="text-sm font-medium leading-snug text-slate-500">{{ label }}</span>
        <span class="relative grid size-10 shrink-0 place-items-center rounded-xl" :class="chip">
          <AppIcon :name="icon" class="size-5" />
          <span v-if="alert" class="absolute -end-1 -top-1 size-3 rounded-full bg-amber-500 ring-2 ring-surface" aria-hidden="true" />
        </span>
      </div>
      <div>
        <span class="block text-3xl font-extrabold tracking-tight" dir="ltr">{{ value }}</span>
        <span v-if="hint" class="mt-1 block text-sm text-slate-500">{{ hint }}</span>
      </div>
    </component>
  </li>
</template>
