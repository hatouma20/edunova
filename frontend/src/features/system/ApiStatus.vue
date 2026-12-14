<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()
const state = ref<'loading' | 'ok' | 'unavailable'>('loading')

onMounted(async () => {
  try {
    const response = await fetch('/api/v1/health/ready', { signal: AbortSignal.timeout(5000) })
    state.value = response.ok ? 'ok' : 'unavailable'
  } catch {
    state.value = 'unavailable'
  }
})
</script>

<template>
  <p role="status" class="flex items-center gap-2 text-sm text-slate-600">
    <span
      aria-hidden="true"
      class="size-2 rounded-full"
      :class="{
        'bg-slate-400': state === 'loading',
        'bg-emerald-500': state === 'ok',
        'bg-red-500': state === 'unavailable',
      }"
    />
    {{ t(`status.${state}`) }}
  </p>
</template>
