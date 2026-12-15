<script setup lang="ts">
import { useId } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'

/** Un bloc du tableau de bord : titre, lien « Tout voir » éventuel, puis le contenu (liste sans marge avec `flush`). */
defineProps<{ title: string; to?: string; flush?: boolean }>()
const { t } = useI18n()
const id = useId()
</script>

<template>
  <section :aria-labelledby="id" class="card flex flex-col p-0">
    <div class="flex items-center justify-between gap-3 px-5 pb-3 pt-5">
      <h2 :id="id" class="text-base font-bold">{{ title }}</h2>
      <RouterLink v-if="to" :to="to" class="text-sm font-semibold text-brand-700 hover:underline">{{ t('dashboard.seeAll') }}</RouterLink>
      <slot name="aside" />
    </div>
    <div class="flex-1" :class="flush ? 'pb-2' : 'px-5 pb-5'"><slot /></div>
  </section>
</template>
