<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import ErrorMessage from './ErrorMessage.vue'

defineProps<{ loading: boolean; error: string; empty?: boolean; emptyText?: string }>()
const { t } = useI18n()
</script>

<template>
  <div v-if="loading" role="status" class="flex flex-col gap-3" aria-live="polite">
    <span class="sr-only">{{ t('common.loading') }}</span>
    <div v-for="n in 3" :key="n" aria-hidden="true" class="h-20 animate-pulse rounded-2xl bg-slate-200/70" />
  </div>
  <ErrorMessage v-else-if="error" :code="error" />
  <p v-else-if="empty" class="card text-center text-slate-600">{{ emptyText }}</p>
  <slot v-else />
</template>
