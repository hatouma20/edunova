<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { AssessmentSummary, Booking, Progress, Rewards } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import ProgressBar from '../../components/ProgressBar.vue'
import RingProgress from '../../components/charts/RingProgress.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useFormat, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import DashEmpty from './DashEmpty.vue'
import DashHero from './DashHero.vue'
import DateBadge from './DateBadge.vue'
import HeroTile from './HeroTile.vue'
import DashPanel from './DashPanel.vue'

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
const lessonsTotal = computed(() => (courses.data.value ?? []).reduce((sum, item) => sum + item.lessons, 0))
const pending = computed(() =>
  (assessments.data.value ?? [])
    .filter((item) => item.status === 'todo' || item.status === 'in_progress')
    .sort((a, b) => a.due_at.localeCompare(b.due_at)),
)
const todo = computed(() => pending.value.slice(0, 3))
const dueCount = computed(() => pending.value.length)
const nextSession = computed(() =>
  (bookings.data.value ?? [])
    .filter((item) => item.status !== 'cancelled' && new Date(item.starts_at) > new Date())
    .sort((a, b) => a.starts_at.localeCompare(b.starts_at))[0],
)
const points = computed(() => rewards.data.value?.[0]?.points ?? 0)
</script>

<template>
  <DashHero :title="t('dashboard.hello', { name: firstName })" :subtitle="t('dashboard.intro')">
    <RouterLink to="/courses" class="inline-flex min-h-11 items-center justify-center gap-2 rounded-xl bg-white px-5 py-2 font-semibold text-ink shadow-sm transition hover:bg-white/90">{{ t('dashboard.chooseCourse') }}</RouterLink>
    <template v-if="lessonsTotal" #aside>
      <div class="flex items-center gap-4 rounded-2xl bg-white/10 p-4 ring-1 ring-white/15 backdrop-blur">
        <RingProgress :value="lessonsDone" :max="lessonsTotal" :label="t('dashboard.lessonsDone')" :size="88" light />
        <div>
          <p class="text-2xl font-extrabold leading-tight" dir="ltr">{{ lessonsDone }} / {{ lessonsTotal }}</p>
          <p class="text-sm text-white/75">{{ t('dashboard.lessonsDone') }}</p>
        </div>
      </div>
    </template>
    <template #tiles>
      <HeroTile icon="star" :value="points" :label="t('dashboard.points')" />
      <HeroTile icon="exam" :value="dueCount" :label="t('dashboard.todo')" to="/my/assessments" :alert="dueCount > 0" />
      <HeroTile icon="book" :value="courses.data.value?.length ?? 0" :label="t('dashboard.coursesFollowed')" to="/my/courses" />
    </template>
  </DashHero>

  <div class="grid gap-6 lg:grid-cols-5">
    <DashPanel :title="t('dashboard.continue')" to="/my/courses" class="lg:col-span-3" flush>
      <StateBlock :loading="courses.loading.value" :error="courses.error.value">
        <DashEmpty v-if="!inProgress.length" icon="book" :text="t('dashboard.noCourses')">
          <RouterLink to="/courses" class="btn">{{ t('dashboard.chooseCourse') }}</RouterLink>
        </DashEmpty>
        <ul v-else class="divide-y divide-slate-100">
          <li v-for="item in inProgress" :key="item.course_id" class="flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-center">
            <span class="grid size-11 shrink-0 place-items-center rounded-xl" :class="finished(item) ? 'bg-emerald-100 text-emerald-700' : 'bg-brand-50 text-brand-700'"><AppIcon :name="finished(item) ? 'check' : 'book'" class="size-5" /></span>
            <div class="min-w-0 flex-1">
              <div class="flex items-center justify-between gap-2">
                <RouterLink :to="`/courses/${item.course_id}`" class="truncate font-bold text-slate-900 hover:text-brand-700 hover:underline" dir="auto">{{ item.title }}</RouterLink>
                <span v-if="finished(item)" class="pill pill-success">{{ t('dashboard.finished') }}</span>
              </div>
              <div class="mt-2"><ProgressBar :value="item.completed" :max="item.lessons" :label="item.title" /></div>
              <p class="muted mt-1.5">{{ t('courses.done', { completed: item.completed, lessons: item.lessons }) }}</p>
            </div>
            <RouterLink :to="`/courses/${item.course_id}`" class="btn-light shrink-0">{{ finished(item) ? t('dashboard.review') : item.completed ? t('dashboard.resume') : t('dashboard.start') }}</RouterLink>
          </li>
        </ul>
      </StateBlock>
    </DashPanel>

    <div class="flex flex-col gap-6 lg:col-span-2">
      <DashPanel :title="t('dashboard.todo')" to="/my/assessments" flush>
        <StateBlock :loading="assessments.loading.value" :error="assessments.error.value">
          <DashEmpty v-if="!todo.length" icon="check" :text="t('dashboard.noTodo')" />
          <ul v-else class="divide-y divide-slate-100">
            <li v-for="item in todo" :key="item.id" class="flex items-center gap-3 px-5 py-3">
              <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-amber-100 text-amber-700"><AppIcon name="exam" class="size-5" /></span>
              <div class="min-w-0">
                <RouterLink :to="`/assessments/${item.id}`" class="font-semibold hover:text-brand-700 hover:underline" dir="auto">{{ item.title }}</RouterLink>
                <p class="muted">{{ t('assessments.dueAt', { date: date(item.due_at) }) }}</p>
              </div>
            </li>
          </ul>
        </StateBlock>
      </DashPanel>

      <DashPanel :title="t('dashboard.nextSession')" to="/bookings" flush>
        <StateBlock :loading="bookings.loading.value" :error="bookings.error.value">
          <div v-if="nextSession" class="flex items-center gap-3 px-5 py-3">
            <DateBadge :iso="nextSession.starts_at" />
            <div class="min-w-0 flex-1">
              <p class="truncate font-semibold" dir="auto">{{ nextSession.teacher_name }}</p>
              <p class="muted">{{ date(nextSession.starts_at) }}</p>
            </div>
            <span class="pill" :class="nextSession.status === 'confirmed' ? 'pill-success' : 'pill-warn'">{{ t(`bookings.${nextSession.status}`) }}</span>
          </div>
          <DashEmpty v-else icon="calendar" :text="t('dashboard.noSession')">
            <RouterLink to="/teachers" class="btn-light">{{ t('dashboard.findTeacher') }}</RouterLink>
          </DashEmpty>
        </StateBlock>
      </DashPanel>
    </div>
  </div>
</template>
