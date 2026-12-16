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
import { thumbOf } from '../../lib/subjectThumb'
import { useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import AdminArt from './AdminArt.vue'
import DashEmpty from './DashEmpty.vue'
import DashHero from './DashHero.vue'
import DashPanel from './DashPanel.vue'
import KpiTile from './KpiTile.vue'

const { t, te, locale } = useI18n()
const auth = useAuthStore()
const stats = useLoad(() => api<AdminDashboard>('GET', '/dashboard/admin'))
/** Les cinq dernières actions du journal d'activité ; sans lui, le tableau de bord reste utilisable. */
interface Entry { id: number; action: string; actor_name: string | null; target_name: string | null; created_at: string }
const audit = useLoad(() => api<{ items: Entry[] }>('GET', '/admin/audit?page=1'))
const activity = computed(() => (audit.data.value?.items ?? []).slice(0, 5))
const actionLabel = (action: string) => (te(`audit.actions.${action.replace(/\./g, '_')}`) ? t(`audit.actions.${action.replace(/\./g, '_')}`) : action)
/** « Il y a 5 min » : la date exacte n'aide pas à voir ce qui vient de se passer. */
function ago(iso: string) {
  const seconds = Math.round((new Date(iso).getTime() - Date.now()) / 1000)
  const rtf = new Intl.RelativeTimeFormat(locale.value, { numeric: 'auto', style: 'short' })
  for (const [unit, size] of [['day', 86_400], ['hour', 3_600], ['minute', 60]] as const) {
    if (Math.abs(seconds) >= size) return rtf.format(Math.trunc(seconds / size), unit)
  }
  return rtf.format(0, 'second')
}
/** Une icône et une teinte par famille d'action du journal. */
function kind(action: string): { icon: IconName; tone: string } {
  if (action.startsWith('resource')) return { icon: 'inbox', tone: 'bg-violet-100 text-violet-700' }
  if (action.includes('profile')) return { icon: 'teacher', tone: 'bg-emerald-100 text-emerald-700' }
  if (action.startsWith('admin_course') || action.includes('report')) return { icon: 'shield', tone: 'bg-rose-100 text-rose-700' }
  if (action.includes('user') || action.includes('password') || action.includes('created')) return { icon: 'user', tone: 'bg-sky-100 text-sky-700' }
  return { icon: 'clock', tone: 'bg-brand-50 text-brand-700' }
}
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
const quick = computed<{ icon: IconName; label: string; to: string }[]>(() => [
  { icon: 'teacher', label: t('dashboard.admin.quickProfiles'), to: '/admin/profiles' },
  { icon: 'book', label: t('dashboard.admin.quickPublish'), to: '/library/publish' },
  { icon: 'user', label: t('dashboard.admin.quickUsers'), to: '/admin/users' },
  { icon: 'trend', label: t('dashboard.admin.quickReports'), to: '/admin/reports' },
  { icon: 'cog', label: t('dashboard.admin.quickSettings'), to: '/account' },
  { icon: 'support', label: t('dashboard.admin.quickSupport'), to: '/help' },
])
const studentShare = computed(() => `${Math.round(((stats.data.value?.users.student ?? 0) / (total.value || 1)) * 100)}%`)
</script>

<template>
  <DashHero :title="`${t('dashboard.admin.hello', { name: firstName })} 👋`" :subtitle="t('dashboard.admin.overview')">
    <template #art>
      <AdminArt class="absolute bottom-3 end-6 h-[85%] w-auto" />
      <p class="absolute end-4 top-4 hidden max-w-[11rem] rounded-2xl bg-white/90 px-3 py-2 text-center text-[0.8rem] font-semibold leading-snug text-[#0b1b4d] shadow-md xl:block">{{ t('dashboard.admin.bubble') }}</p>
    </template>
    <template v-if="stats.data.value" #tiles>
      <KpiTile icon="user" hue="blue" :value="total" :label="t('dashboard.admin.users')" :hint="`+${stats.data.value.users_new_week} · ${t('dashboard.admin.week')}`" to="/admin/users" />
      <KpiTile icon="teacher" hue="violet" :value="stats.data.value.users.teacher ?? 0" :label="t('nav.tutors')" :hint="`${stats.data.value.profiles_pending} ${t('dashboard.admin.toValidate')}`" to="/admin/profiles" />
      <KpiTile icon="book" hue="sky" :value="stats.data.value.courses_published" :label="t('dashboard.admin.published')" :hint="`${stats.data.value.courses_draft} ${t('dashboard.admin.drafts').toLowerCase()}`" />
      <KpiTile icon="check" hue="violet" :value="stats.data.value.enrollments" :label="t('dashboard.admin.enrollments')" :hint="`${stats.data.value.quizzes_taken} ${t('dashboard.admin.quizzes').toLowerCase()}`" />
    </template>
  </DashHero>

  <StateBlock :loading="stats.loading.value && !stats.data.value" :error="stats.error.value">
    <template v-if="stats.data.value">
      <div class="mb-5 grid gap-5 lg:grid-cols-5">
        <DashPanel :title="t('dashboard.admin.growth')" icon="trend" class="lg:col-span-3">
          <template #aside><span class="rounded-lg border border-slate-200 px-3 py-1 text-xs font-semibold">{{ t('dashboard.admin.days') }}</span></template>
          <AreaChart :values="stats.data.value.signups_14d ?? []" :label="t('dashboard.admin.trend')" :legend="t('dashboard.admin.newAccounts')" :from="shortDay(13)" :to="shortDay(0)" />
        </DashPanel>
        <DashPanel :title="t('dashboard.admin.split')" to="/admin/users" :more="t('dashboard.admin.more')" class="lg:col-span-2">
          <DonutChart :slices="slices" :total="total" :caption="t('dashboard.admin.users')" :centre="studentShare" percent />
        </DashPanel>
      </div>

      <div class="mb-5 grid gap-5 lg:grid-cols-5">
        <DashPanel :title="t('dashboard.admin.activity')" icon="rocket" to="/admin/audit" :more="t('dashboard.admin.seeAll')" class="lg:col-span-3" flush>
          <ul v-if="activity.length" class="divide-y divide-slate-100">
            <li v-for="entry in activity" :key="entry.id" class="flex items-center gap-3 px-5 py-3">
              <span class="grid size-9 shrink-0 place-items-center rounded-lg" :class="kind(entry.action).tone"><AppIcon :name="kind(entry.action).icon" class="size-4" /></span>
              <span class="min-w-0 flex-1">
                <span class="block truncate text-sm font-semibold">{{ actionLabel(entry.action) }}</span>
                <span class="muted block truncate" dir="auto">{{ entry.actor_name ?? t('audit.system') }}<template v-if="entry.target_name"> · {{ entry.target_name }}</template></span>
              </span>
              <span class="muted shrink-0">{{ ago(entry.created_at) }}</span>
            </li>
          </ul>
          <DashEmpty v-else icon="clock" :text="t('audit.empty')" />
        </DashPanel>

        <DashPanel :title="t('dashboard.admin.quick')" icon="shield" class="lg:col-span-2">
          <ul class="grid grid-cols-2 gap-3 sm:grid-cols-3">
            <li v-for="item in quick" :key="item.to">
              <RouterLink :to="item.to" class="flex h-full flex-col items-center gap-2 rounded-2xl border border-slate-200 bg-surface p-3 text-center text-xs font-semibold leading-tight shadow-sm transition hover:-translate-y-0.5 hover:border-brand-300 hover:shadow-lift">
                <span class="grid size-10 place-items-center rounded-xl bg-brand-50 text-brand-700"><AppIcon :name="item.icon" class="size-6" /></span>
                {{ item.label }}
              </RouterLink>
            </li>
          </ul>
        </DashPanel>
      </div>

      <div class="grid gap-5 lg:grid-cols-5">
        <DashPanel :title="t('dashboard.admin.topCourses')" icon="book" to="/courses" :more="t('dashboard.admin.more')" class="lg:col-span-3">
          <ul v-if="stats.data.value.top_courses.length" class="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <li v-for="(course, index) in stats.data.value.top_courses" :key="course.id">
              <RouterLink :to="`/courses/${course.id}`" class="block h-full overflow-hidden rounded-2xl border border-slate-200 bg-surface shadow-sm transition hover:-translate-y-0.5 hover:border-brand-300 hover:shadow-lift">
                <span class="relative block h-20 overflow-hidden bg-slate-100">
                  <img :src="thumbOf(course.subject)" alt="" class="size-full object-cover" loading="lazy" />
                  <span class="absolute start-1.5 top-1.5 grid size-5 place-items-center rounded-full bg-brand-700 text-[0.7rem] font-bold text-white" aria-hidden="true">{{ index + 1 }}</span>
                </span>
                <span class="block p-2.5">
                  <span class="block truncate text-[0.8rem] font-bold" dir="auto">{{ course.title }}</span>
                  <span class="muted block truncate">{{ t('dashboard.admin.pupils', course.students) }}</span>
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
