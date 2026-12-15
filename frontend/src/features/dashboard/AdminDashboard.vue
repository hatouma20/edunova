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
import UserAvatar from '../../components/UserAvatar.vue'
import { useFormat, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import DashHero from './DashHero.vue'
import HeroTile from './HeroTile.vue'
import DashPanel from './DashPanel.vue'
import GradientStat from './GradientStat.vue'

const { t, locale } = useI18n()
const auth = useAuthStore()
const { date } = useFormat()
const stats = useLoad(() => api<AdminDashboard>('GET', '/dashboard/admin'))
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
  <DashHero :title="t('dashboard.hello', { name: firstName })" :subtitle="t('dashboard.admin.intro')">
    <RouterLink to="/admin/users" class="inline-flex min-h-11 items-center justify-center gap-2 rounded-xl bg-white px-5 py-2 font-semibold text-ink shadow-sm transition hover:bg-white/90">{{ t('nav.users') }}</RouterLink>
    <RouterLink to="/admin/audit" class="inline-flex min-h-11 items-center justify-center gap-2 rounded-xl bg-white/10 px-5 py-2 font-semibold text-white ring-1 ring-white/25 transition hover:bg-white/20">{{ t('nav.audit') }}</RouterLink>
    <RouterLink to="/library" class="inline-flex min-h-11 items-center justify-center gap-2 rounded-xl bg-white/10 px-5 py-2 font-semibold text-white ring-1 ring-white/25 transition hover:bg-white/20">{{ t('nav.library') }}</RouterLink>
    <template v-if="stats.data.value" #tiles>
      <HeroTile icon="teacher" :value="stats.data.value.profiles_pending" :label="t('dashboard.admin.profiles')" to="/admin/profiles" :alert="stats.data.value.profiles_pending > 0" />
      <HeroTile icon="shield" :value="stats.data.value.open_reports" :label="t('dashboard.admin.reports')" to="/admin/reports" :alert="stats.data.value.open_reports > 0" />
      <HeroTile icon="trend" :value="stats.data.value.users_new_week" :label="t('dashboard.admin.newWeek')" />
    </template>
  </DashHero>

  <StateBlock :loading="stats.loading.value && !stats.data.value" :error="stats.error.value">
    <template v-if="stats.data.value">
      <ul class="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <GradientStat icon="user" hue="blue" :value="total" :label="t('dashboard.admin.users')" :hint="`${t('dashboard.admin.newWeek')} : ${stats.data.value.users_new_week}`" to="/admin/users" :spark="stats.data.value.signups_14d" />
        <GradientStat icon="teacher" hue="emerald" :value="stats.data.value.users.teacher ?? 0" :label="t('roles.teacher')" :hint="`${t('dashboard.admin.profiles')} : ${stats.data.value.profiles_pending}`" to="/admin/profiles" :alert="stats.data.value.profiles_pending > 0" />
        <GradientStat icon="book" hue="violet" :value="stats.data.value.courses_published" :label="t('dashboard.admin.published')" :hint="`${t('dashboard.admin.drafts')} : ${stats.data.value.courses_draft} · ${t('dashboard.admin.lessons')} : ${stats.data.value.lessons}`" />
        <GradientStat icon="check" hue="amber" :value="stats.data.value.enrollments" :label="t('dashboard.admin.enrollments')" :hint="`${t('dashboard.admin.quizzes')} : ${stats.data.value.quizzes_taken} · ${t('dashboard.admin.bookings')} : ${stats.data.value.bookings_upcoming}`" />
      </ul>

      <div class="mb-6 grid gap-6 lg:grid-cols-3">
        <DashPanel :title="t('dashboard.admin.trend')" class="lg:col-span-2">
          <AreaChart :values="stats.data.value.signups_14d ?? []" :label="t('dashboard.admin.trend')" :from="shortDay(13)" :to="shortDay(0)" />
        </DashPanel>
        <DashPanel :title="t('dashboard.admin.split')">
          <DonutChart :slices="slices" :total="total" :caption="t('dashboard.admin.users')" />
        </DashPanel>
      </div>

      <div class="grid gap-6 lg:grid-cols-5">
        <DashPanel :title="t('dashboard.admin.attention')" class="lg:col-span-2" flush>
          <ul class="divide-y divide-slate-100">
            <li v-for="item in todo" :key="item.label">
              <RouterLink :to="item.to" class="flex items-center gap-3 px-5 py-3 transition hover:bg-slate-50">
                <span class="grid size-9 shrink-0 place-items-center rounded-lg" :class="item.count ? 'bg-amber-100 text-amber-700' : 'bg-slate-100 text-slate-500'"><AppIcon :name="item.icon" class="size-4" /></span>
                <span class="min-w-0 flex-1 text-sm font-medium">{{ item.label }}</span>
                <span class="pill" :class="item.count ? 'pill-warn' : 'pill-neutral'" dir="ltr">{{ item.count }}</span>
              </RouterLink>
            </li>
          </ul>
        </DashPanel>

        <DashPanel :title="t('dashboard.admin.recent')" to="/admin/users" class="lg:col-span-3" flush>
          <ul class="divide-y divide-slate-100">
            <li v-for="user in stats.data.value.recent_users" :key="user.id" class="flex items-center gap-3 px-5 py-3">
              <UserAvatar :name="user.full_name" size="sm" />
              <span class="min-w-0 flex-1 truncate font-semibold" dir="auto">{{ user.full_name }}</span>
              <span class="pill pill-neutral">{{ t(`roles.${user.role}`) }}</span>
              <span class="muted hidden sm:inline">{{ date(user.created_at) }}</span>
            </li>
          </ul>
        </DashPanel>
      </div>

      <DashPanel :title="t('dashboard.admin.quick')" class="mt-6">
        <ul class="grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-6">
          <li v-for="item in quick" :key="item.to">
            <RouterLink :to="item.to" class="flex h-full flex-col items-center gap-2 rounded-2xl border border-slate-200 bg-surface p-4 text-center text-sm font-semibold transition hover:-translate-y-0.5 hover:border-brand-300 hover:shadow-lift">
              <span class="grid size-11 place-items-center rounded-xl" :class="item.tone"><AppIcon :name="item.icon" class="size-5" /></span>
              {{ item.label }}
            </RouterLink>
          </li>
        </ul>
      </DashPanel>
    </template>
  </StateBlock>
</template>
