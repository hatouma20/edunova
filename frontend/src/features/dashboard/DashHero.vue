<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

/** Bandeau d'accueil : salutation, date du jour, actions, et en bas les chiffres qui demandent l'attention. */
defineProps<{ title: string; subtitle: string }>()
const { locale } = useI18n()
const today = computed(() => new Intl.DateTimeFormat(locale.value, { weekday: 'long', day: 'numeric', month: 'long' }).format(new Date()))
</script>

<template>
  <header class="relative isolate mb-6 overflow-hidden rounded-3xl bg-gradient-to-br from-brand-900 via-brand-700 to-violet-600 p-6 text-white shadow-lift sm:p-8">
    <div aria-hidden="true" class="pointer-events-none absolute -end-16 -top-24 -z-10 size-72 rounded-full bg-white/10 blur-2xl" />
    <div aria-hidden="true" class="pointer-events-none absolute -bottom-28 start-1/3 -z-10 size-64 rounded-full bg-violet-400/20 blur-3xl" />
    <div class="flex flex-wrap items-start justify-between gap-x-8 gap-y-5">
      <div class="min-w-0 max-w-2xl">
        <p class="text-sm font-medium capitalize text-white/70">{{ today }}</p>
        <h1 class="mt-1 text-3xl font-extrabold tracking-tight sm:text-4xl">{{ title }}</h1>
        <p class="mt-2 text-white/80">{{ subtitle }}</p>
        <div v-if="$slots.default" class="mt-5 flex flex-wrap gap-2"><slot /></div>
      </div>
      <div v-if="$slots.aside" class="shrink-0"><slot name="aside" /></div>
    </div>
    <ul v-if="$slots.tiles" class="mt-7 grid grid-cols-1 gap-3 sm:grid-cols-3"><slot name="tiles" /></ul>
  </header>
</template>
