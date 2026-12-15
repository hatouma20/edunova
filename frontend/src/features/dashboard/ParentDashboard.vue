<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { AssessmentSummary, Booking, Progress, Rewards, User } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import RingProgress from '../../components/charts/RingProgress.vue'
import StateBlock from '../../components/StateBlock.vue'
import UserAvatar from '../../components/UserAvatar.vue'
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
const dueTotal = computed(() => cards.value.reduce((sum, card) => sum + card.due, 0))
const pointsTotal = computed(() => cards.value.reduce((sum, card) => sum + card.points, 0))
</script>

<template>
  <DashHero :title="t('dashboard.hello', { name: firstName })" :subtitle="t('dashboard.parent.intro')">
    <RouterLink to="/children" class="inline-flex min-h-11 items-center justify-center gap-2 rounded-xl bg-white px-5 py-2 font-semibold text-ink shadow-sm transition hover:bg-white/90">{{ t('nav.children') }}</RouterLink>
    <RouterLink to="/teachers" class="inline-flex min-h-11 items-center justify-center gap-2 rounded-xl bg-white/10 px-5 py-2 font-semibold text-white ring-1 ring-white/25 transition hover:bg-white/20">{{ t('dashboard.findTeacher') }}</RouterLink>
    <template v-if="cards.length" #tiles>
      <HeroTile icon="family" :value="cards.length" :label="t('nav.children')" to="/children" />
      <HeroTile icon="exam" :value="dueTotal" :label="t('dashboard.todo')" to="/my/assessments" :alert="dueTotal > 0" />
      <HeroTile icon="star" :value="pointsTotal" :label="t('dashboard.points')" />
    </template>
  </DashHero>

  <StateBlock :loading="loading" :error="error">
    <div v-if="!cards.length" class="card flex flex-col items-start gap-3">
      <p class="text-slate-600">{{ t('dashboard.parent.noChildren') }}</p>
      <RouterLink to="/children" class="btn">{{ t('children.add') }}</RouterLink>
    </div>
    <template v-else>
      <ul class="mb-6 grid gap-6" :class="cards.length > 1 ? 'md:grid-cols-2' : ''">
        <li v-for="card in cards" :key="card.child.id" class="card flex flex-col gap-5">
          <div class="flex items-center gap-4">
            <UserAvatar :name="card.child.full_name" />
            <div class="min-w-0 flex-1">
              <h2 class="truncate text-lg font-bold" dir="auto">{{ card.child.full_name }}</h2>
              <span class="pill pill-brand mt-1">{{ card.points }} {{ t('dashboard.points') }}</span>
            </div>
            <RingProgress :value="card.done" :max="card.lessons" :label="t('dashboard.lessonsDone')" :size="72" />
          </div>
          <dl class="grid grid-cols-3 divide-x divide-slate-100 rounded-xl bg-slate-50 py-3 text-center">
            <div>
              <dt class="muted">{{ t('dashboard.coursesFollowed') }}</dt>
              <dd class="text-xl font-extrabold" dir="ltr">{{ card.followed }}</dd>
            </div>
            <div>
              <dt class="muted">{{ t('dashboard.lessonsDone') }}</dt>
              <dd class="text-xl font-extrabold" dir="ltr">{{ card.done }}<span class="text-base font-semibold text-slate-500"> / {{ card.lessons }}</span></dd>
            </div>
            <div>
              <dt class="muted">{{ t('dashboard.parent.quizAverage') }}</dt>
              <dd class="text-xl font-extrabold" dir="ltr">{{ card.average === null ? '–' : `${card.average} %` }}</dd>
            </div>
          </dl>
          <div class="flex flex-wrap gap-2">
            <span class="pill" :class="card.due ? 'pill-warn' : 'pill-neutral'">{{ t('dashboard.parent.due', { count: card.due }) }}</span>
            <span v-if="card.missed" class="pill pill-danger">{{ t('dashboard.parent.missed', { count: card.missed }) }}</span>
            <span v-if="card.mark !== null" class="pill pill-success">{{ t('dashboard.parent.mark', { mark: card.mark }) }}</span>
          </div>
        </li>
      </ul>

      <div class="grid gap-6 lg:grid-cols-2">
        <DashPanel :title="t('dashboard.todo')" to="/my/assessments" flush>
          <DashEmpty v-if="!todo.length" icon="check" :text="t('dashboard.noTodo')" />
          <ul v-else class="divide-y divide-slate-100">
            <li v-for="item in todo" :key="`${item.id}-${item.student_id}`" class="flex items-center gap-3 px-5 py-3">
              <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-amber-100 text-amber-700"><AppIcon name="exam" class="size-5" /></span>
              <div class="min-w-0">
                <p class="font-semibold" dir="auto">{{ item.title }}</p>
                <p class="muted" dir="auto">{{ item.student_name }} · {{ t('assessments.dueAt', { date: date(item.due_at) }) }}</p>
              </div>
            </li>
          </ul>
        </DashPanel>

        <DashPanel :title="t('dashboard.nextSession')" to="/bookings" flush>
          <DashEmpty v-if="!sessions.length" icon="calendar" :text="t('dashboard.noSession')">
            <RouterLink to="/teachers" class="btn-light">{{ t('dashboard.findTeacher') }}</RouterLink>
          </DashEmpty>
          <ul v-else class="divide-y divide-slate-100">
            <li v-for="booking in sessions" :key="booking.id" class="flex items-center gap-3 px-5 py-3">
              <DateBadge :iso="booking.starts_at" />
              <div class="min-w-0 flex-1">
                <p class="truncate font-semibold" dir="auto">{{ booking.teacher_name }}</p>
                <p class="muted" dir="auto">{{ booking.student_name }} · {{ date(booking.starts_at) }}</p>
              </div>
              <span class="pill" :class="booking.status === 'confirmed' ? 'pill-success' : 'pill-warn'">{{ t(`bookings.${booking.status}`) }}</span>
            </li>
          </ul>
        </DashPanel>
      </div>
    </template>
  </StateBlock>
</template>
