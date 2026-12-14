<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import type { Rewards } from '../../api/types'
import { useLoad } from '../../lib/use'

const { t } = useI18n()
const { data } = useLoad(() => api<Rewards[]>('GET', '/my/rewards'))
</script>

<template>
  <section v-if="data?.length" class="mt-8">
    <h2 class="mb-1 text-xl font-semibold">{{ t('rewards.title') }}</h2>
    <p class="mb-3 text-sm text-slate-600">{{ t('rewards.rules') }}</p>
    <div v-for="entry in data" :key="entry.student_id" class="card mb-3">
      <p class="flex flex-wrap items-baseline justify-between gap-2">
        <span class="font-medium" dir="auto">{{ entry.student_name }}</span>
        <strong class="text-2xl text-brand-700">{{ t('rewards.points', { points: entry.points }) }}</strong>
      </p>
      <ul class="mt-3 grid gap-2 sm:grid-cols-2">
        <li
          v-for="badge in entry.badges"
          :key="badge.code"
          :data-test="`badge-${badge.code}`"
          class="rounded-lg border p-2"
          :class="badge.value >= badge.target ? 'border-brand-700 bg-brand-50' : 'border-slate-200 text-slate-600'"
        >
          <p class="font-medium">{{ t(`rewards.badges.${badge.code}`) }}</p>
          <p class="text-sm">
            {{ badge.value >= badge.target ? t('rewards.earned') : t('rewards.progress', { value: badge.value, target: badge.target }) }}
          </p>
        </li>
      </ul>
    </div>
  </section>
</template>
