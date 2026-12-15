<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{ value: number; max: number; label: string }>()

const percent = computed(() => (props.max > 0 ? Math.min(100, Math.round((props.value / props.max) * 100)) : 0))
</script>

<template>
  <div
    role="progressbar"
    :aria-label="label"
    aria-valuemin="0"
    :aria-valuemax="max"
    :aria-valuenow="value"
    class="h-2.5 w-full overflow-hidden rounded-full bg-slate-200"
  >
    <div class="h-full rounded-full transition-[width] duration-500" :class="percent === 100 ? 'bg-emerald-500' : 'bg-brand-600'" :style="{ width: `${percent}%` }" />
  </div>
</template>
