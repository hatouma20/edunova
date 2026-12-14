<script setup lang="ts">
import { useI18n } from 'vue-i18n'

const { t } = useI18n()
</script>

<template>
  <h1 class="text-3xl font-bold">{{ t('home.title') }}</h1>
  <p class="mt-3 text-lg text-slate-600">{{ t('home.intro') }}</p>
  <p class="mt-6 rounded-lg bg-brand-50 p-4">{{ t('home.construction') }}</p>
</template>
