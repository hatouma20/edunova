<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { AssessmentSummary } from '../../api/types'
import StateBlock from '../../components/StateBlock.vue'
import { useFormat, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'

const { t } = useI18n()
const auth = useAuthStore()
const { date } = useFormat()
const { data, error, loading } = useLoad(() => api<AssessmentSummary[]>('GET', '/my/assessments'))
</script>

<template>
  <h1 class="title">{{ t('nav.assessments') }}</h1>
  <StateBlock :loading="loading" :error="error" :empty="!data?.length" :empty-text="t('assessments.empty')">
    <ul class="flex flex-col gap-2">
      <li v-for="item in data" :key="item.id + item.student_id" class="card flex flex-wrap items-center justify-between gap-2">
        <div>
          <RouterLink v-if="auth.user?.role === 'student'" :to="`/assessments/${item.id}`" class="font-semibold text-brand-700" dir="auto">{{ item.title }}</RouterLink>
          <p v-else class="font-semibold" dir="auto">{{ item.title }}</p>
          <p class="text-sm text-slate-500">
            {{ t(`assessments.${item.kind}`) }} · <bdi>{{ item.course_title }}</bdi>
            <span v-if="auth.user?.role === 'parent'"> · {{ item.student_name }}</span>
          </p>
          <p class="text-sm">{{ t('assessments.dueAt', { date: date(item.due_at) }) }}</p>
        </div>
        <p class="text-sm font-medium">
          <span v-if="item.mark !== null" dir="ltr">{{ item.mark }}/20</span>
          <span v-else>{{ t(`assessments.status_${item.status}`) }}</span>
        </p>
      </li>
    </ul>
  </StateBlock>
</template>
