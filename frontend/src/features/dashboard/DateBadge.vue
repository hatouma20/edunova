<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

/** Jour et mois d'une date, en petit calendrier. */
const props = defineProps<{ iso: string }>()
const { locale } = useI18n()
const day = computed(() => new Intl.DateTimeFormat(locale.value, { day: 'numeric' }).format(new Date(props.iso)))
const month = computed(() => new Intl.DateTimeFormat(locale.value, { month: 'short' }).format(new Date(props.iso)))
</script>

<template>
  <span class="grid size-12 shrink-0 place-content-center rounded-xl bg-sky-100 text-center text-sky-800" aria-hidden="true">
    <span class="text-[0.65rem] font-bold uppercase leading-none tracking-wide">{{ month }}</span>
    <span class="text-lg font-extrabold leading-tight" dir="ltr">{{ day }}</span>
  </span>
</template>
