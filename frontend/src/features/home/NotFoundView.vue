<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'

const { t } = useI18n()
</script>

<template>
  <h1 class="text-2xl font-bold">{{ t('notFound.title') }}</h1>
  <RouterLink to="/" class="mt-4 inline-block text-brand-700 underline">
    {{ t('notFound.back') }}
  </RouterLink>
</template>
