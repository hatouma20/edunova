<script setup lang="ts">
import { RouterLink } from 'vue-router'
import AppIcon, { type IconName } from '../../components/AppIcon.vue'

/** Une pastille de verre du bandeau : un chiffre et ce qu'il compte, avec un point d'alerte s'il faut agir. */
defineProps<{ icon: IconName; value: string | number; label: string; to?: string; alert?: boolean }>()
</script>

<template>
  <li>
    <component :is="to ? RouterLink : 'div'" :to="to" class="flex h-full items-center gap-4 rounded-2xl bg-white/10 p-4 ring-1 ring-white/15 backdrop-blur transition" :class="to ? 'hover:bg-white/20' : ''">
      <span class="relative grid size-11 shrink-0 place-items-center rounded-xl bg-white/15">
        <AppIcon :name="icon" class="size-5" />
        <span v-if="alert" class="absolute -end-1 -top-1 size-3 rounded-full bg-amber-300 ring-2 ring-brand-700" aria-hidden="true" />
      </span>
      <span class="min-w-0">
        <span class="block text-2xl font-extrabold leading-tight" dir="ltr">{{ value }}</span>
        <span class="block truncate text-sm text-white/75">{{ label }}</span>
      </span>
    </component>
  </li>
</template>
