<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import type { Rewards } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import ProgressBar from '../../components/ProgressBar.vue'
import { useLoad } from '../../lib/use'

const { t } = useI18n()
const { data } = useLoad(() => api<Rewards[]>('GET', '/my/rewards'))
</script>

<template>
  <section v-if="data?.length" class="mt-10">
    <h2 class="mb-1 text-xl font-bold">{{ t('rewards.title') }}</h2>
    <p class="muted mb-4">{{ t('rewards.rules') }}</p>
    <div v-for="entry in data" :key="entry.student_id" class="card mb-4">
      <p class="flex flex-wrap items-center justify-between gap-2">
        <span class="font-semibold" dir="auto">{{ entry.student_name }}</span>
        <strong class="flex items-center gap-2 rounded-full bg-amber-100 px-4 py-1 text-xl text-amber-900">
          <AppIcon name="star" class="size-5!" />{{ t('rewards.points', { points: entry.points }) }}
        </strong>
      </p>
      <ul class="mt-4 grid gap-3 sm:grid-cols-2">
        <li
          v-for="badge in entry.badges"
          :key="badge.code"
          :data-test="`badge-${badge.code}`"
          class="flex items-start gap-3 rounded-xl border p-3"
          :class="badge.value >= badge.target ? 'border-amber-300 bg-amber-50' : 'border-slate-200 bg-slate-50'"
        >
          <span
            aria-hidden="true"
            class="grid size-10 shrink-0 place-items-center rounded-full"
            :class="badge.value >= badge.target ? 'bg-amber-400 text-slate-900' : 'bg-slate-200 text-slate-500'"
          >
            <AppIcon :name="badge.value >= badge.target ? 'trophy' : 'star'" class="size-5!" />
          </span>
          <div class="min-w-0 flex-1">
            <p class="font-semibold" :class="badge.value < badge.target && 'text-slate-700'">{{ t(`rewards.badges.${badge.code}`) }}</p>
            <p v-if="badge.value >= badge.target" class="text-sm font-medium text-amber-900">{{ t('rewards.earned') }}</p>
            <template v-else>
              <p class="mb-1.5 text-sm text-slate-600">{{ t('rewards.progress', { value: badge.value, target: badge.target }) }}</p>
              <ProgressBar :value="badge.value" :max="badge.target" :label="t(`rewards.badges.${badge.code}`)" />
            </template>
          </div>
        </li>
      </ul>
    </div>
  </section>
</template>
