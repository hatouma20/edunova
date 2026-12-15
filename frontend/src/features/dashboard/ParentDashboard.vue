<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { AssessmentSummary, Booking, Progress, Rewards, User } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useFormat, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'

const { t } = useI18n()
const auth = useAuthStore()
const { date } = useFormat()

const children = useLoad(() => api<User[]>('GET', '/family/children'))
const courses = useLoad(() => api<Progress[]>('GET', '/my/courses'))
const rewards = useLoad(() => api<Rewards[]>('GET', '/my/rewards'))
const assessments = useLoad(() => api<AssessmentSummary[]>('GET', '/my/assessments'))
const bookings = useLoad(() => api<Booking[]>('GET', '/bookings'))
const loads = [children, courses, rewards, assessments, bookings]

const firstName = computed(() => auth.user?.full_name.split(/\s+/)[0] ?? '')
const loading = computed(() => loads.some((load) => load.loading.value && !load.data.value))
const error = computed(() => loads.map((load) => load.error.value).find(Boolean) ?? '')

const pending = (item: AssessmentSummary) => item.status === 'todo' || item.status === 'in_progress'
const mean = (values: number[]) => values.reduce((sum, value) => sum + value, 0) / values.length

/** Tout ce qui concerne un enfant, regroupé pour une carte. */
const cards = computed(() =>
  (children.data.value ?? []).map((child) => {
    const followed = (courses.data.value ?? []).filter((item) => item.student_id === child.id)
    const copies = (assessments.data.value ?? []).filter((item) => item.student_id === child.id)
    const averages = followed.flatMap((item) => (item.average === null ? [] : [item.average]))
    const marks = copies.flatMap((item) => (item.mark === null ? [] : [item.mark]))
    return {
      child,
      points: rewards.data.value?.find((item) => item.student_id === child.id)?.points ?? 0,
      followed: followed.length,
      done: followed.reduce((sum, item) => sum + item.completed, 0),
      lessons: followed.reduce((sum, item) => sum + item.lessons, 0),
      average: averages.length ? Math.round(mean(averages)) : null,
      mark: marks.length ? Math.round(mean(marks) * 10) / 10 : null,
      due: copies.filter(pending).length,
      missed: copies.filter((item) => item.status === 'missed').length,
    }
  }),
)
const todo = computed(() =>
  (assessments.data.value ?? [])
    .filter(pending)
    .sort((a, b) => a.due_at.localeCompare(b.due_at))
    .slice(0, 5),
)
const sessions = computed(() =>
  (bookings.data.value ?? [])
    .filter((item) => item.status !== 'cancelled' && new Date(item.starts_at) > new Date())
    .sort((a, b) => a.starts_at.localeCompare(b.starts_at))
    .slice(0, 4),
)
</script>

<template>
  <PageHeader :title="t('dashboard.hello', { name: firstName })" :subtitle="t('dashboard.parent.intro')">
    <RouterLink to="/children" class="btn-light">{{ t('nav.children') }}</RouterLink>
  </PageHeader>

  <StateBlock :loading="loading" :error="error">
    <div v-if="!cards.length" class="card flex flex-col items-start gap-3">
      <p class="text-slate-600">{{ t('dashboard.parent.noChildren') }}</p>
      <RouterLink to="/children" class="btn">{{ t('children.add') }}</RouterLink>
    </div>
    <template v-else>
      <ul class="mb-8 grid gap-4 md:grid-cols-2">
        <li v-for="card in cards" :key="card.child.id" class="card flex flex-col gap-4">
          <div class="flex items-center justify-between gap-2">
            <h2 class="text-lg font-bold" dir="auto">{{ card.child.full_name }}</h2>
            <span class="pill pill-brand">{{ card.points }} {{ t('dashboard.points') }}</span>
          </div>
          <dl class="grid grid-cols-3 gap-3 text-center">
            <div>
              <dt class="muted">{{ t('dashboard.coursesFollowed') }}</dt>
              <dd class="text-2xl font-extrabold" dir="ltr">{{ card.followed }}</dd>
            </div>
            <div>
              <dt class="muted">{{ t('dashboard.lessonsDone') }}</dt>
              <dd class="text-2xl font-extrabold" dir="ltr">{{ card.done }}<span class="text-base font-semibold text-slate-500"> / {{ card.lessons }}</span></dd>
            </div>
            <div>
              <dt class="muted">{{ t('dashboard.parent.quizAverage') }}</dt>
              <dd class="text-2xl font-extrabold" dir="ltr">{{ card.average === null ? '–' : `${card.average} %` }}</dd>
            </div>
          </dl>
          <div class="flex flex-wrap gap-2">
            <span class="pill" :class="card.due ? 'pill-warn' : 'pill-neutral'">{{ t('dashboard.parent.due', { count: card.due }) }}</span>
            <span v-if="card.missed" class="pill pill-warn">{{ t('dashboard.parent.missed', { count: card.missed }) }}</span>
            <span v-if="card.mark !== null" class="pill pill-success">{{ t('dashboard.parent.mark', { mark: card.mark }) }}</span>
          </div>
        </li>
      </ul>

      <div class="grid gap-8 lg:grid-cols-2">
        <section aria-labelledby="todo-title">
          <div class="mb-3 flex items-center justify-between gap-2">
            <h2 id="todo-title" class="text-xl font-bold">{{ t('dashboard.todo') }}</h2>
            <RouterLink to="/my/assessments" class="text-sm font-semibold text-brand-700 hover:underline">{{ t('dashboard.seeAll') }}</RouterLink>
          </div>
          <p v-if="!todo.length" class="card text-slate-600">{{ t('dashboard.noTodo') }}</p>
          <ul v-else class="flex flex-col gap-3">
            <li v-for="item in todo" :key="`${item.id}-${item.student_id}`" class="card flex items-start gap-3 p-4">
              <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-amber-100 text-amber-900"><AppIcon name="exam" class="size-5" /></span>
              <div class="min-w-0">
                <p class="font-semibold" dir="auto">{{ item.title }}</p>
                <p class="muted" dir="auto">{{ item.student_name }} · {{ t('assessments.dueAt', { date: date(item.due_at) }) }}</p>
              </div>
            </li>
          </ul>
        </section>

        <section aria-labelledby="session-title">
          <div class="mb-3 flex items-center justify-between gap-2">
            <h2 id="session-title" class="text-xl font-bold">{{ t('dashboard.nextSession') }}</h2>
            <RouterLink to="/bookings" class="text-sm font-semibold text-brand-700 hover:underline">{{ t('dashboard.seeAll') }}</RouterLink>
          </div>
          <div v-if="!sessions.length" class="card flex flex-col items-start gap-3">
            <p class="text-slate-600">{{ t('dashboard.noSession') }}</p>
            <RouterLink to="/teachers" class="btn-light">{{ t('dashboard.findTeacher') }}</RouterLink>
          </div>
          <ul v-else class="flex flex-col gap-3">
            <li v-for="booking in sessions" :key="booking.id" class="card flex items-start gap-3 p-4">
              <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-sky-100 text-sky-800"><AppIcon name="calendar" class="size-5" /></span>
              <div>
                <p class="font-semibold" dir="auto">{{ booking.teacher_name }}</p>
                <p class="muted" dir="auto">{{ booking.student_name }} · {{ date(booking.starts_at) }}</p>
                <span class="pill mt-2" :class="booking.status === 'confirmed' ? 'pill-success' : 'pill-warn'">{{ t(`bookings.${booking.status}`) }}</span>
              </div>
            </li>
          </ul>
        </section>
      </div>
    </template>
  </StateBlock>
</template>
