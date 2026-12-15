<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { AssessmentSummary, Booking, Progress, Rewards } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import PageHeader from '../../components/PageHeader.vue'
import ProgressBar from '../../components/ProgressBar.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useFormat, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'

const { t } = useI18n()
const auth = useAuthStore()
const { date } = useFormat()

const courses = useLoad(() => api<Progress[]>('GET', '/my/courses'))
const rewards = useLoad(() => api<Rewards[]>('GET', '/my/rewards'))
const assessments = useLoad(() => api<AssessmentSummary[]>('GET', '/my/assessments'))
const bookings = useLoad(() => api<Booking[]>('GET', '/bookings'))

const firstName = computed(() => auth.user?.full_name.split(/\s+/)[0] ?? '')
const finished = (item: Progress) => item.lessons > 0 && item.completed >= item.lessons
/** Les cours en cours d'abord : on reprend là où l'on s'est arrêté. */
const inProgress = computed(() =>
  [...(courses.data.value ?? [])].sort((a, b) => Number(finished(a)) - Number(finished(b))).slice(0, 4),
)
const lessonsDone = computed(() => (courses.data.value ?? []).reduce((sum, item) => sum + item.completed, 0))
const todo = computed(() =>
  (assessments.data.value ?? [])
    .filter((item) => item.status === 'todo' || item.status === 'in_progress')
    .sort((a, b) => a.due_at.localeCompare(b.due_at))
    .slice(0, 3),
)
const nextSession = computed(() =>
  (bookings.data.value ?? [])
    .filter((item) => item.status !== 'cancelled' && new Date(item.starts_at) > new Date())
    .sort((a, b) => a.starts_at.localeCompare(b.starts_at))[0],
)
const points = computed(() => rewards.data.value?.[0]?.points ?? 0)
</script>

<template>
  <PageHeader :title="t('dashboard.hello', { name: firstName })" :subtitle="t('dashboard.intro')" />

  <ul class="mb-8 grid grid-cols-3 gap-3">
    <li v-for="[icon, value, label] in ([['star', points, 'dashboard.points'], ['check', lessonsDone, 'dashboard.lessonsDone'], ['book', courses.data.value?.length ?? 0, 'dashboard.coursesFollowed']] as const)" :key="label" class="card flex flex-col items-start gap-2 p-4">
      <span class="grid size-10 place-items-center rounded-xl bg-brand-50 text-brand-700"><AppIcon :name="icon" class="size-5" /></span>
      <span class="text-2xl font-extrabold sm:text-3xl" dir="ltr">{{ value }}</span>
      <span class="text-xs font-medium text-slate-600 sm:text-sm">{{ t(label) }}</span>
    </li>
  </ul>

  <div class="grid gap-8 lg:grid-cols-[3fr_2fr]">
    <section aria-labelledby="continue-title">
      <div class="mb-3 flex items-center justify-between gap-2">
        <h2 id="continue-title" class="text-xl font-bold">{{ t('dashboard.continue') }}</h2>
        <RouterLink to="/my/courses" class="text-sm font-semibold text-brand-700 hover:underline">{{ t('dashboard.seeAll') }}</RouterLink>
      </div>
      <StateBlock :loading="courses.loading.value" :error="courses.error.value">
        <div v-if="!inProgress.length" class="card flex flex-col items-start gap-3">
          <p class="text-slate-600">{{ t('dashboard.noCourses') }}</p>
          <RouterLink to="/courses" class="btn">{{ t('dashboard.chooseCourse') }}</RouterLink>
        </div>
        <ul v-else class="flex flex-col gap-3">
          <li v-for="item in inProgress" :key="item.course_id" class="card card-link flex flex-col gap-3 sm:flex-row sm:items-center">
            <div class="min-w-0 flex-1">
              <div class="flex items-center justify-between gap-2">
                <RouterLink :to="`/courses/${item.course_id}`" class="font-bold text-slate-900 hover:text-brand-700 hover:underline" dir="auto">{{ item.title }}</RouterLink>
                <span v-if="finished(item)" class="pill pill-success">{{ t('dashboard.finished') }}</span>
              </div>
              <div class="mt-2"><ProgressBar :value="item.completed" :max="item.lessons" :label="item.title" /></div>
              <p class="muted mt-1.5">{{ t('courses.done', { completed: item.completed, lessons: item.lessons }) }}</p>
            </div>
            <RouterLink :to="`/courses/${item.course_id}`" class="btn-light shrink-0">{{ finished(item) ? t('dashboard.review') : item.completed ? t('dashboard.resume') : t('dashboard.start') }}</RouterLink>
          </li>
        </ul>
      </StateBlock>
    </section>

    <div class="flex flex-col gap-8">
      <section aria-labelledby="todo-title">
        <div class="mb-3 flex items-center justify-between gap-2">
          <h2 id="todo-title" class="text-xl font-bold">{{ t('dashboard.todo') }}</h2>
          <RouterLink to="/my/assessments" class="text-sm font-semibold text-brand-700 hover:underline">{{ t('dashboard.seeAll') }}</RouterLink>
        </div>
        <StateBlock :loading="assessments.loading.value" :error="assessments.error.value" :empty="!todo.length" :empty-text="t('dashboard.noTodo')">
          <ul class="flex flex-col gap-3">
            <li v-for="item in todo" :key="item.id" class="card card-link flex items-start gap-3 p-4">
              <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-amber-100 text-amber-900"><AppIcon name="exam" class="size-5" /></span>
              <div class="min-w-0">
                <RouterLink :to="`/assessments/${item.id}`" class="font-semibold hover:text-brand-700 hover:underline" dir="auto">{{ item.title }}</RouterLink>
                <p class="muted">{{ t('assessments.dueAt', { date: date(item.due_at) }) }}</p>
              </div>
            </li>
          </ul>
        </StateBlock>
      </section>

      <section aria-labelledby="session-title">
        <h2 id="session-title" class="mb-3 text-xl font-bold">{{ t('dashboard.nextSession') }}</h2>
        <StateBlock :loading="bookings.loading.value" :error="bookings.error.value">
          <div v-if="nextSession" class="card flex items-start gap-3 p-4">
            <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-sky-100 text-sky-800"><AppIcon name="calendar" class="size-5" /></span>
            <div>
              <p class="font-semibold" dir="auto">{{ nextSession.teacher_name }}</p>
              <p class="muted">{{ date(nextSession.starts_at) }}</p>
              <span class="pill mt-2" :class="nextSession.status === 'confirmed' ? 'pill-success' : 'pill-warn'">{{ t(`bookings.${nextSession.status}`) }}</span>
            </div>
          </div>
          <div v-else class="card flex flex-col items-start gap-3">
            <p class="text-slate-600">{{ t('dashboard.noSession') }}</p>
            <RouterLink to="/teachers" class="btn-light">{{ t('dashboard.findTeacher') }}</RouterLink>
          </div>
        </StateBlock>
      </section>
    </div>
  </div>
</template>
