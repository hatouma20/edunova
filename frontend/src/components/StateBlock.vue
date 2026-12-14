<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import ErrorMessage from './ErrorMessage.vue'

defineProps<{ loading: boolean; error: string; empty?: boolean; emptyText?: string }>()
const { t } = useI18n()
</script>

<template>
  <p v-if="loading" role="status" class="text-slate-500">{{ t('common.loading') }}</p>
  <ErrorMessage v-else-if="error" :code="error" />
  <p v-else-if="empty" class="card text-slate-500">{{ emptyText }}</p>
  <slot v-else />
</template>
