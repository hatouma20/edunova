<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { TeacherDashboard } from '../../api/types'
import AppIcon, { type IconName } from '../../components/AppIcon.vue'
import AreaChart from '../../components/charts/AreaChart.vue'
import BarList, { type Bar } from '../../components/charts/BarList.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useFormat, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import DashEmpty from './DashEmpty.vue'
import DashHero from './DashHero.vue'
import DateBadge from './DateBadge.vue'
import HeroTile from './HeroTile.vue'
import DashPanel from './DashPanel.vue'
import StatCard from './StatCard.vue'

const { t, locale } = useI18n()
const auth = useAuthStore()
const { date, price } = useFormat()
const stats = useLoad(() => api<TeacherDashboard>('GET', '/dashboard/teacher'))
const firstName = computed(() => auth.user?.full_name.split(/\s+/)[0] ?? '')
/** Tant que le profil n'est pas validé, aucun cours ne peut être publié. */
const profileNotice = computed(() => {
  const status = stats.data.value?.profile_status
  return status === 'approved' ? '' : status ?? 'missing'
})

const shortDay = (daysAgo: number) =>
  new Intl.DateTimeFormat(locale.value, { day: 'numeric', month: 'short' }).format(new Date(Date.now() - daysAgo * 86_400_000))
const series = computed(() => stats.data.value?.enrollments_14d ?? [])

const bars = computed<Bar[]>(() =>
  (stats.data.value?.top_courses ?? []).map((course) => ({
    key: course.id,
    label: course.title,
    value: course.students,
    to: `/teacher/courses/${course.id}`,
    hint: t('dashboard.teacher.courseLine', { students: course.students, lessons: course.lessons }),
    tag: course.blocked ? t('dashboard.teacher.blocked') : course.status === 'published' ? undefined : t('dashboard.teacher.draft'),
    tagClass: course.blocked ? 'pill-warn' : 'pill-neutral',
  })),
)

/** Ce qui attend une réponse, dans l'ordre où l'on agit. */
const todo = computed<{ icon: IconName; label: string; count: number; to?: string }[]>(() => {
  const data = stats.data.value
  if (!data) return []
  return [
    { icon: 'exam', label: t('dashboard.teacher.toGrade'), count: data.copies_to_grade, to: data.grading[0] ? `/teacher/assessments/${data.grading[0].assessment_id}` : '/teacher/courses' },
    { icon: 'calendar', label: t('dashboard.teacher.pendingBookings'), count: data.pending_bookings, to: '/bookings' },
    { icon: 'shield', label: t('dashboard.teacher.openReports'), count: data.open_reports },
    { icon: 'check', label: t('dashboard.teacher.assessmentsOpen'), count: data.assessments_open },
  ]
})
</script>

<template>
  <DashHero :title="t('dashboard.hello', { name: firstName })" :subtitle="t('dashboard.teacher.intro')">
    <RouterLink to="/teacher/courses" class="inline-flex min-h-11 items-center justify-center gap-2 rounded-xl bg-white px-5 py-2 font-semibold text-ink shadow-sm transition hover:bg-white/90">{{ t('dashboard.teacher.newCourse') }}</RouterLink>
    <RouterLink to="/teacher/slots" class="inline-flex min-h-11 items-center justify-center gap-2 rounded-xl bg-white/10 px-5 py-2 font-semibold text-white ring-1 ring-white/25 transition hover:bg-white/20">{{ t('nav.slots') }}</RouterLink>
    <template v-if="stats.data.value" #tiles>
      <HeroTile icon="exam" :value="stats.data.value.copies_to_grade" :label="t('dashboard.teacher.toGrade')" :to="todo[0]?.to" :alert="stats.data.value.copies_to_grade > 0" />
      <HeroTile icon="calendar" :value="stats.data.value.pending_bookings" :label="t('dashboard.teacher.pendingBookings')" to="/bookings" :alert="stats.data.value.pending_bookings > 0" />
      <HeroTile icon="family" :value="stats.data.value.students" :label="t('dashboard.teacher.students')" />
    </template>
  </DashHero>

  <StateBlock :loading="stats.loading.value && !stats.data.value" :error="stats.error.value">
    <template v-if="stats.data.value">
      <div v-if="profileNotice" class="card mb-6 flex flex-col items-start gap-3 border-amber-300 bg-amber-50" role="status">
        <p class="font-semibold text-amber-900">{{ t(`dashboard.teacher.profile.${profileNotice}`) }}</p>
        <RouterLink to="/teacher/profile" class="btn-light">{{ t('dashboard.teacher.profile.open') }}</RouterLink>
      </div>

      <ul class="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard icon="book" tone="brand" :value="stats.data.value.courses_published" :label="t('dashboard.teacher.published')" :hint="`${t('dashboard.teacher.drafts')} : ${stats.data.value.courses_draft}`" to="/teacher/courses" />
        <StatCard icon="family" tone="sky" :value="stats.data.value.students" :label="t('dashboard.teacher.students')" :hint="t('dashboard.teacher.lessonsHint', { count: stats.data.value.lessons })" />
        <StatCard icon="star" tone="amber" :value="stats.data.value.rating === null ? '–' : `${stats.data.value.rating} / 5`" :label="t('dashboard.teacher.rating', { count: stats.data.value.reviews })" />
        <StatCard icon="coins" tone="emerald" :value="price(stats.data.value.income_month_millimes)" :label="t('dashboard.teacher.incomeLabel')" :hint="t('dashboard.teacher.sessionsHint', { count: stats.data.value.sessions_month })" to="/bookings" />
      </ul>

      <div class="mb-6 grid gap-6 lg:grid-cols-3">
        <DashPanel :title="t('dashboard.teacher.trend')" class="lg:col-span-2">
          <AreaChart :values="series" :label="t('dashboard.teacher.trend')" :from="shortDay(13)" :to="shortDay(0)" />
        </DashPanel>
        <DashPanel :title="t('dashboard.teacher.todo')" flush>
          <ul class="divide-y divide-slate-100">
            <li v-for="item in todo" :key="item.label">
              <component :is="item.to ? RouterLink : 'div'" :to="item.to" class="flex items-center gap-3 px-5 py-3 transition" :class="item.to ? 'hover:bg-slate-50' : ''">
                <span class="grid size-9 shrink-0 place-items-center rounded-lg" :class="item.count ? 'bg-amber-100 text-amber-700' : 'bg-slate-100 text-slate-500'"><AppIcon :name="item.icon" class="size-4" /></span>
                <span class="min-w-0 flex-1 text-sm font-medium">{{ item.label }}</span>
                <span class="pill" :class="item.count ? 'pill-warn' : 'pill-neutral'" dir="ltr">{{ item.count }}</span>
              </component>
            </li>
          </ul>
        </DashPanel>
      </div>

      <DashPanel v-if="stats.data.value.grading.length" :title="t('dashboard.teacher.grading')" class="mb-6" flush>
        <ul class="divide-y divide-slate-100">
          <li v-for="line in stats.data.value.grading" :key="line.assessment_id" class="flex flex-wrap items-center justify-between gap-3 px-5 py-3">
            <div class="min-w-0">
              <RouterLink :to="`/teacher/assessments/${line.assessment_id}`" class="font-semibold text-slate-900 hover:text-brand-700 hover:underline" dir="auto">{{ line.title }}</RouterLink>
              <p class="muted" dir="auto">{{ line.course_title }}</p>
            </div>
            <span class="pill pill-warn">{{ t('dashboard.teacher.copies', { count: line.copies }) }}</span>
          </li>
        </ul>
      </DashPanel>

      <div class="grid gap-6 lg:grid-cols-5">
        <DashPanel :title="t('dashboard.teacher.myCourses')" to="/teacher/courses" class="lg:col-span-3">
          <DashEmpty v-if="!bars.length" icon="book" :text="t('dashboard.teacher.noCourses')">
            <RouterLink to="/teacher/library" class="btn-light">{{ t('dashboard.teacher.library') }}</RouterLink>
          </DashEmpty>
          <BarList v-else :bars="bars" />
        </DashPanel>

        <DashPanel :title="t('dashboard.teacher.sessions')" to="/bookings" class="lg:col-span-2" flush>
          <DashEmpty v-if="!stats.data.value.next_sessions.length" icon="calendar" :text="t('dashboard.noSession')" />
          <ul v-else class="divide-y divide-slate-100">
            <li v-for="booking in stats.data.value.next_sessions" :key="booking.id" class="flex items-center gap-3 px-5 py-3">
              <DateBadge :iso="booking.starts_at" />
              <div class="min-w-0 flex-1">
                <p class="truncate font-semibold" dir="auto">{{ booking.student_name }}</p>
                <p class="muted">{{ date(booking.starts_at) }}</p>
              </div>
              <span class="pill" :class="booking.status === 'confirmed' ? 'pill-success' : 'pill-warn'">{{ t(`bookings.${booking.status}`) }}</span>
            </li>
          </ul>
        </DashPanel>
      </div>
    </template>
  </StateBlock>
</template>
