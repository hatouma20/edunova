<script setup lang="ts">
import { useI18n } from 'vue-i18n'

defineProps<{ code: string }>()
const { t, te } = useI18n()
</script>

<template>
  <p v-if="code" role="alert" class="rounded-lg bg-red-50 p-3 text-red-800">
    {{ t(te(`errors.${code}`) ? `errors.${code}` : 'errors.generic') }}
  </p>
</template>
