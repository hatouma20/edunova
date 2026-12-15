<script setup lang="ts">
import { RouterLink } from 'vue-router'
import AppIcon, { type IconName } from '../../components/AppIcon.vue'

/** Un chiffre clé ; lien vers la page concernée, mis en avant (`alert`) quand il demande une action. */
defineProps<{ icon: IconName; value: string | number; label: string; to?: string; alert?: boolean }>()
</script>

<template>
  <li>
    <component
      :is="to ? RouterLink : 'div'"
      :to="to"
      class="card flex h-full flex-col items-start gap-2 p-4"
      :class="[to ? 'card-link' : '', alert ? 'border-amber-300 bg-amber-50' : '']"
    >
      <span class="grid size-10 place-items-center rounded-xl" :class="alert ? 'bg-amber-100 text-amber-900' : 'bg-brand-50 text-brand-700'">
        <AppIcon :name="icon" class="size-5" />
      </span>
      <span class="text-2xl font-extrabold sm:text-3xl" dir="ltr">{{ value }}</span>
      <span class="text-xs font-medium text-slate-600 sm:text-sm">{{ label }}</span>
    </component>
  </li>
</template>
