<script setup lang="ts">
import AppIcon, { type IconName } from '../../components/AppIcon.vue'

/** Bloc vide d'un panneau : une icône, une phrase et, au besoin, l'action qui le remplit. */
defineProps<{ icon: IconName; text: string }>()
</script>

<template>
  <div class="flex flex-col items-center gap-3 px-5 py-8 text-center">
    <span class="grid size-12 place-items-center rounded-2xl bg-slate-100 text-slate-500"><AppIcon :name="icon" class="size-6" /></span>
    <p class="max-w-xs text-sm text-slate-600">{{ text }}</p>
    <slot />
  </div>
</template>
