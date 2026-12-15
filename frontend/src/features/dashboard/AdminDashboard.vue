<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { AdminDashboard } from '../../api/types'
import AppIcon, { type IconName } from '../../components/AppIcon.vue'
import AreaChart from '../../components/charts/AreaChart.vue'
import DonutChart, { type Slice } from '../../components/charts/DonutChart.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useFormat, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import AdminArt from './AdminArt.vue'
import DashEmpty from './DashEmpty.vue'
import DashHero from './DashHero.vue'
import DashPanel from './DashPanel.vue'
import KpiTile from './KpiTile.vue'

const { t, te, locale } = useI18n()
const auth = useAuthStore()
const { date } = useFormat()
const stats = useLoad(() => api<AdminDashboard>('GET', '/dashboard/admin'))
/** Les cinq dernières actions du journal d'activité ; sans lui, le tableau de bord reste utilisable. */
interface Entry { id: number; action: string; actor_name: string | null; target_name: string | null; created_at: string }
const audit = useLoad(() => api<{ items: Entry[] }>('GET', '/admin/audit?page=1'))
const activity = computed(() => (audit.data.value?.items ?? []).slice(0, 5))
const actionLabel = (action: string) => (te(`audit.actions.${action.replace(/\./g, '_')}`) ? t(`audit.actions.${action.replace(/\./g, '_')}`) : action)
const firstName = computed(() => auth.user?.full_name.split(/\s+/)[0] ?? '')
const total = computed(() => Object.values(stats.data.value?.users ?? {}).reduce((sum, n) => sum + n, 0))

const shortDay = (daysAgo: number) =>
  new Intl.DateTimeFormat(locale.value, { day: 'numeric', month: 'short' }).format(new Date(Date.now() - daysAgo * 86_400_000))

const slices = computed<Slice[]>(() => {
  const users = stats.data.value?.users ?? {}
  return [
    { label: t('roles.student'), value: users.student ?? 0, stroke: 'stroke-brand-600', dot: 'bg-brand-600' },
    { label: t('roles.parent'), value: users.parent ?? 0, stroke: 'stroke-sky-500', dot: 'bg-sky-500' },
    { label: t('roles.teacher'), value: users.teacher ?? 0, stroke: 'stroke-emerald-500', dot: 'bg-emerald-500' },
    { label: t('dashboard.admin.team'), value: (users.admin ?? 0) + (users.super_admin ?? 0), stroke: 'stroke-violet-500', dot: 'bg-violet-500' },
  ]
})

/** Les décisions en attente, dans l'ordre où l'on agit. */
const todo = computed<{ icon: IconName; label: string; count: number; to: string }[]>(() => {
  const data = stats.data.value
  if (!data) return []
  return [
    { icon: 'teacher', label: t('dashboard.admin.profiles'), count: data.profiles_pending, to: '/admin/profiles' },
    { icon: 'shield', label: t('dashboard.admin.reports'), count: data.open_reports, to: '/admin/reports' },
    { icon: 'lock', label: t('dashboard.admin.blocked'), count: data.courses_blocked, to: '/admin/reports' },
    { icon: 'user', label: t('dashboard.admin.suspended'), count: data.users_suspended, to: '/admin/users' },
    { icon: 'clock', label: t('dashboard.admin.bookingsPending'), count: data.bookings_pending, to: '/bookings' },
  ]
})

/** Raccourcis vers les pages d'administration qui existent. */
const quick = computed<{ icon: IconName; label: string; to: string; tone: string }[]>(() => [
  { icon: 'user', label: t('nav.users'), to: '/admin/users', tone: 'bg-brand-50 text-brand-700' },
  { icon: 'teacher', label: t('dashboard.admin.profiles'), to: '/admin/profiles', tone: 'bg-emerald-100 text-emerald-700' },
  { icon: 'shield', label: t('dashboard.admin.reports'), to: '/admin/reports', tone: 'bg-rose-100 text-rose-800' },
  { icon: 'inbox', label: t('nav.library'), to: '/library', tone: 'bg-violet-100 text-violet-800' },
  { icon: 'book', label: t('resources.publish'), to: '/library/publish', tone: 'bg-sky-100 text-sky-800' },
  { icon: 'clock', label: t('nav.audit'), to: '/admin/audit', tone: 'bg-amber-100 text-amber-700' },
])
</script>

<template>
  <DashHero soft :title="`${t('dashboard.hello', { name: firstName })} 👋`" :subtitle="t('dashboard.admin.intro')">
    <template #art><AdminArt class="absolute bottom-3 end-6 h-[85%] w-auto" /></template>
    <template v-if="stats.data.value" #tiles>
      <KpiTile icon="user" hue="blue" :value="total" :label="t('dashboard.admin.users')" :hint="`+${stats.data.value.users_new_week} · ${t('dashboard.admin.week')}`" to="/admin/users" />
      <KpiTile icon="teacher" hue="violet" :value="stats.data.value.users.teacher ?? 0" :label="t('roles.teacher')" :hint="`${stats.data.value.profiles_pending} ${t('dashboard.admin.toValidate')}`" to="/admin/profiles" />
      <KpiTile icon="book" hue="sky" :value="stats.data.value.courses_published" :label="t('dashboard.admin.published')" :hint="`${stats.data.value.courses_draft} ${t('dashboard.admin.drafts').toLowerCase()}`" />
      <KpiTile icon="check" hue="violet" :value="stats.data.value.enrollments" :label="t('dashboard.admin.enrollments')" :hint="`${stats.data.value.quizzes_taken} ${t('dashboard.admin.quizzes').toLowerCase()}`" />
    </template>
  </DashHero>

  <StateBlock :loading="stats.loading.value && !stats.data.value" :error="stats.error.value">
    <template v-if="stats.data.value">
      <div class="mb-5 grid gap-5 lg:grid-cols-5">
        <DashPanel :title="t('dashboard.admin.trend')" class="lg:col-span-3">
          <AreaChart :values="stats.data.value.signups_14d ?? []" :label="t('dashboard.admin.trend')" :from="shortDay(13)" :to="shortDay(0)" />
        </DashPanel>
        <DashPanel :title="t('dashboard.admin.split')" to="/admin/users" class="lg:col-span-2">
          <DonutChart :slices="slices" :total="total" :caption="t('dashboard.admin.users')" />
        </DashPanel>
      </div>

      <div class="mb-5 grid gap-5 lg:grid-cols-5">
        <DashPanel :title="t('dashboard.admin.activity')" to="/admin/audit" class="lg:col-span-3" flush>
          <ul v-if="activity.length" class="divide-y divide-slate-100">
            <li v-for="entry in activity" :key="entry.id" class="flex items-center gap-3 px-5 py-3">
              <span class="grid size-9 shrink-0 place-items-center rounded-lg bg-brand-50 text-brand-700"><AppIcon name="clock" class="size-4" /></span>
              <span class="min-w-0 flex-1">
                <span class="block truncate text-sm font-semibold">{{ actionLabel(entry.action) }}</span>
                <span class="muted block truncate" dir="auto">{{ entry.actor_name ?? t('audit.system') }}<template v-if="entry.target_name"> · {{ entry.target_name }}</template></span>
              </span>
              <span class="muted shrink-0">{{ date(entry.created_at) }}</span>
            </li>
          </ul>
          <DashEmpty v-else icon="clock" :text="t('audit.empty')" />
        </DashPanel>

        <DashPanel :title="t('dashboard.admin.quick')" class="lg:col-span-2">
          <ul class="grid grid-cols-2 gap-3 sm:grid-cols-3">
            <li v-for="item in quick" :key="item.to">
              <RouterLink :to="item.to" class="flex h-full flex-col items-center gap-2 rounded-2xl border border-slate-200 bg-surface p-3 text-center text-xs font-semibold leading-tight transition hover:-translate-y-0.5 hover:border-brand-300 hover:shadow-lift">
                <span class="grid size-10 place-items-center rounded-xl" :class="item.tone"><AppIcon :name="item.icon" class="size-5" /></span>
                {{ item.label }}
              </RouterLink>
            </li>
          </ul>
        </DashPanel>
      </div>

      <div class="grid gap-5 lg:grid-cols-5">
        <DashPanel :title="t('dashboard.admin.topCourses')" to="/courses" class="lg:col-span-3">
          <ul v-if="stats.data.value.top_courses.length" class="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <li v-for="(course, index) in stats.data.value.top_courses" :key="course.id">
              <RouterLink :to="`/courses/${course.id}`" class="flex h-full items-center gap-3 rounded-2xl border border-slate-200 bg-surface p-3 transition hover:-translate-y-0.5 hover:border-brand-300 hover:shadow-lift">
                <span class="grid size-12 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-brand-700 to-violet-500 text-lg font-extrabold text-white" aria-hidden="true">{{ index + 1 }}</span>
                <span class="min-w-0">
                  <span class="block truncate text-sm font-bold" dir="auto">{{ course.title }}</span>
                  <span class="muted block">{{ t('dashboard.admin.pupils', course.students) }} · {{ t('dashboard.admin.lessonsCount', course.lessons) }}</span>
                </span>
              </RouterLink>
            </li>
          </ul>
          <DashEmpty v-else icon="book" :text="t('dashboard.noCourses')" />
        </DashPanel>

        <DashPanel :title="t('dashboard.admin.attention')" class="lg:col-span-2" flush>
          <ul class="divide-y divide-slate-100">
            <li v-for="item in todo" :key="item.label">
              <RouterLink :to="item.to" class="flex items-center gap-3 px-5 py-2.5 transition hover:bg-slate-50">
                <span class="grid size-8 shrink-0 place-items-center rounded-lg" :class="item.count ? 'bg-amber-100 text-amber-700' : 'bg-slate-100 text-slate-500'"><AppIcon :name="item.icon" class="size-4" /></span>
                <span class="min-w-0 flex-1 text-sm font-medium">{{ item.label }}</span>
                <span class="pill" :class="item.count ? 'pill-warn' : 'pill-neutral'" dir="ltr">{{ item.count }}</span>
              </RouterLink>
            </li>
          </ul>
        </DashPanel>
      </div>
    </template>
  </StateBlock>
</template>
