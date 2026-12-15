<script setup lang="ts">
import { reactive } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import ErrorMessage from '../../components/ErrorMessage.vue'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import { isolateMath } from '../../lib/format'
import { useAction, useFormat, useLoad } from '../../lib/use'

interface Report {
  id: string
  reason: string
  course_title: string
  lesson_id: string | null
  lesson_title: string
  teacher_name: string
  reporter_role: string
  created_at: string
}
interface Blocked {
  course_id: string
  title: string
  teacher_name: string
  note: string
}

const { t } = useI18n()
const { date } = useFormat()
const notes = reactive<Record<string, string>>({})
const { data, error, loading, reload } = useLoad(() => api<{ open: Report[]; blocked: Blocked[] }>('GET', '/admin/reports'))
const action = useAction()

async function send(method: string, path: string, body?: unknown) {
  if (await action.run(() => api(method, path, body))) await reload()
}
</script>

<template>
  <PageHeader :title="t('nav.reports')" :subtitle="t('reports.intro')" />
  <ErrorMessage :code="action.error.value" class="mb-4" />
  <StateBlock :loading="loading && !data" :error="error">
    <p v-if="!data?.open.length" class="card text-center text-slate-600">{{ t('reports.none') }}</p>
    <ul class="flex flex-col gap-3">
      <li v-for="item in data?.open" :key="item.id" class="card flex flex-col gap-3">
        <div class="flex flex-wrap items-start justify-between gap-2">
          <p class="font-bold" dir="auto">{{ item.course_title }} · {{ item.lesson_title }}</p>
          <span class="pill pill-warn">{{ t('reports.by', { role: t(`roles.${item.reporter_role}`) }) }}</span>
        </div>
        <p class="text-sm text-slate-600" dir="auto">{{ item.teacher_name }} · {{ date(item.created_at) }}</p>
        <p class="whitespace-pre-line rounded-lg bg-amber-50 p-3" dir="auto">{{ isolateMath(item.reason) }}</p>
        <div class="flex flex-wrap gap-3">
          <RouterLink v-if="item.lesson_id" :to="`/lessons/${item.lesson_id}`" class="text-brand-700 underline">{{ t('reports.open') }}</RouterLink>
          <button type="button" class="btn-light" :disabled="action.busy.value" @click="send('POST', `/admin/reports/${item.id}`, { block: false })">{{ t('reports.dismiss') }}</button>
        </div>
        <form class="flex flex-col gap-2" :data-test="`block-${item.id}`" @submit.prevent="send('POST', `/admin/reports/${item.id}`, { block: true, note: notes[item.id] })">
          <label class="field">{{ t('reports.note') }}<textarea v-model="notes[item.id]" class="input" dir="auto" rows="2" required minlength="3" maxlength="500" /></label>
          <button class="btn self-start" :disabled="action.busy.value">{{ t('reports.block') }}</button>
        </form>
      </li>
    </ul>

    <template v-if="data?.blocked.length">
      <h2 class="mt-8 mb-3 text-xl font-bold">{{ t('reports.blockedCourses') }}</h2>
      <ul class="flex flex-col gap-2">
        <li v-for="course in data.blocked" :key="course.course_id" class="card flex flex-wrap items-center justify-between gap-2">
          <span dir="auto">{{ course.title }} · {{ course.teacher_name }} — {{ isolateMath(course.note) }}</span>
          <button type="button" class="btn-light" :disabled="action.busy.value" @click="send('DELETE', `/admin/courses/${course.course_id}/block`)">{{ t('reports.lift') }}</button>
        </li>
      </ul>
    </template>
  </StateBlock>
</template>
