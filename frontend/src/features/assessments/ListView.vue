<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { AssessmentSummary } from '../../api/types'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useFormat, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'

const { t } = useI18n()
const auth = useAuthStore()
const { date } = useFormat()
const { data, error, loading } = useLoad(() => api<AssessmentSummary[]>('GET', '/my/assessments'))
const tone = { todo: 'pill-warn', in_progress: 'pill-warn', submitted: 'pill-brand', graded: 'pill-success', missed: 'pill-danger' } as const
</script>

<template>
  <PageHeader :title="t('nav.assessments')" />
  <StateBlock :loading="loading" :error="error" :empty="!data?.length" :empty-text="t('assessments.empty')">
    <ul class="flex flex-col gap-2">
      <li v-for="item in data" :key="item.id + item.student_id" class="card flex flex-wrap items-center justify-between gap-3 p-4">
        <div>
          <RouterLink v-if="auth.user?.role === 'student'" :to="`/assessments/${item.id}`" class="font-bold text-slate-900 hover:text-brand-700 hover:underline" dir="auto">{{ item.title }}</RouterLink>
          <p v-else class="font-semibold" dir="auto">{{ item.title }}</p>
          <p class="muted">
            {{ t(`assessments.${item.kind}`) }} · <bdi>{{ item.course_title }}</bdi>
            <span v-if="auth.user?.role === 'parent'"> · {{ item.student_name }}</span>
          </p>
          <p class="muted">{{ t('assessments.dueAt', { date: date(item.due_at) }) }}</p>
        </div>
        <p class="flex items-center gap-2">
          <span v-if="item.mark !== null" class="text-xl font-extrabold text-emerald-700" dir="ltr">{{ item.mark }}/20</span>
          <span v-else class="pill" :class="tone[item.status]">{{ t(`assessments.status_${item.status}`) }}</span>
        </p>
      </li>
    </ul>
  </StateBlock>
</template>
