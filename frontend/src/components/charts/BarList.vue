<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

export interface Bar {
  key: string
  label: string
  value: number
  to?: string
  hint?: string
  tag?: string
  tagClass?: string
}
const props = defineProps<{ bars: Bar[]; unit?: string }>()
const top = computed(() => Math.max(1, ...props.bars.map((bar) => bar.value)))
</script>

<template>
  <ul class="flex flex-col gap-4">
    <li v-for="bar in bars" :key="bar.key">
      <div class="mb-1.5 flex items-baseline justify-between gap-3">
        <span class="flex min-w-0 items-center gap-2">
          <component :is="bar.to ? RouterLink : 'span'" :to="bar.to" class="min-w-0 truncate font-semibold text-slate-900" :class="bar.to ? 'hover:text-brand-700 hover:underline' : ''" dir="auto">{{ bar.label }}</component>
          <span v-if="bar.tag" class="pill shrink-0" :class="bar.tagClass">{{ bar.tag }}</span>
        </span>
        <span class="shrink-0 text-sm font-bold" dir="ltr">{{ bar.value }}<span v-if="unit" class="font-medium text-slate-500"> {{ unit }}</span></span>
      </div>
      <div class="h-2 overflow-hidden rounded-full bg-slate-100" aria-hidden="true">
        <div class="h-full rounded-full bg-gradient-to-r from-brand-500 to-violet-500 transition-[width] duration-500" :style="{ width: `${Math.max((bar.value / top) * 100, bar.value ? 4 : 0)}%` }" />
      </div>
      <p v-if="bar.hint" class="muted mt-1">{{ bar.hint }}</p>
    </li>
  </ul>
</template>
