<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'

const { t } = useI18n()
</script>

<template>
  <h1 class="text-3xl font-bold">{{ t('home.title') }}</h1>
  <p class="mt-3 text-lg text-slate-600">{{ t('home.intro') }}</p>
  <RouterLink to="/teachers" class="btn mt-6 inline-block">{{ t('nav.teachers') }}</RouterLink>
  <div class="mt-8 grid gap-4 sm:grid-cols-2">
    <p class="card">{{ t('home.parents') }}</p>
    <p class="card">{{ t('home.teachers') }}</p>
  </div>
  <p class="mt-4 rounded-lg bg-brand-50 p-4">{{ t('home.available') }}</p>
</template>
