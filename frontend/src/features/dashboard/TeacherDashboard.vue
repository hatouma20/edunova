<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { ResourceKind, ResourcePage, TeacherDashboard } from '../../api/types'
import AppIcon, { type IconName } from '../../components/AppIcon.vue'
import AreaChart from '../../components/charts/AreaChart.vue'
import BarList, { type Bar } from '../../components/charts/BarList.vue'
import StateBlock from '../../components/StateBlock.vue'
import UserAvatar from '../../components/UserAvatar.vue'
import { useFormat, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import ResourceCard from '../resources/ResourceCard.vue'
import DashEmpty from './DashEmpty.vue'
import DashHero from './DashHero.vue'
import DateBadge from './DateBadge.vue'
import HeroTile from './HeroTile.vue'
import DashPanel from './DashPanel.vue'
import GradientStat from './GradientStat.vue'

const { t, locale } = useI18n()
const auth = useAuthStore()
const { date, price } = useFormat()
const stats = useLoad(() => api<TeacherDashboard>('GET', '/dashboard/teacher'))
/** Mes publications : les compteurs viennent de la même page que la liste de l'onglet choisi. */
const kind = ref<'' | ResourceKind>('')
const content = useLoad(() => api<ResourcePage>('GET', `/resources?mine=true&page_size=4${kind.value ? `&kind=${kind.value}` : ''}`))
watch(kind, () => void content.reload())
const tabs = ['', 'document', 'book', 'video'] as const
const tabCount = (tab: '' | ResourceKind) => {
  const counts = content.data.value?.counts
  return counts ? (tab ? counts[tab] : counts.document + counts.book + counts.video) : 0
}
/** Les élèves qui ont une séance à venir, une fois chacun. */
const pupils = computed(() => {
  const seen = new Map<string, string>()
  for (const booking of stats.data.value?.next_sessions ?? []) seen.set(booking.student_id, booking.student_name)
  return [...seen].map(([id, name]) => ({ id, name }))
})
/** Outils pédagogiques : ceux qui existent ouvrent une page, les autres sont annoncés « bientôt ». */
const tools: { key: string; icon: IconName; tone: string; to?: string }[] = [
  { key: 'games', icon: 'trophy', tone: 'from-violet-700 to-fuchsia-500', to: '/games' },
  { key: 'coding', icon: 'code', tone: 'from-emerald-700 to-teal-400', to: '/courses?subject=computing' },
  { key: 'robotics', icon: 'cog', tone: 'from-amber-600 to-orange-400' },
  { key: 'web', icon: 'globe', tone: 'from-sky-700 to-cyan-400' },
]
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
    <RouterLink to="/teacher/library" class="inline-flex min-h-11 items-center justify-center gap-2 rounded-xl bg-white/10 px-5 py-2 font-semibold text-white ring-1 ring-white/25 transition hover:bg-white/20">{{ t('dashboard.teacher.library') }}</RouterLink>
    <RouterLink to="/library/publish" class="inline-flex min-h-11 items-center justify-center gap-2 rounded-xl bg-white/10 px-5 py-2 font-semibold text-white ring-1 ring-white/25 transition hover:bg-white/20">{{ t('resources.publish') }}</RouterLink>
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
        <GradientStat icon="book" hue="blue" :value="stats.data.value.courses_published" :label="t('dashboard.teacher.published')" :hint="`${t('dashboard.teacher.drafts')} : ${stats.data.value.courses_draft}`" to="/teacher/courses" />
        <GradientStat icon="family" hue="emerald" :value="stats.data.value.students" :label="t('dashboard.teacher.students')" :hint="t('dashboard.teacher.lessonsHint', { count: stats.data.value.lessons })" :spark="series" />
        <GradientStat icon="star" hue="amber" :value="stats.data.value.rating === null ? '–' : `${stats.data.value.rating} / 5`" :label="t('dashboard.teacher.rating', { count: stats.data.value.reviews })" />
        <GradientStat icon="coins" hue="violet" :value="price(stats.data.value.income_month_millimes)" :label="t('dashboard.teacher.incomeLabel')" :hint="t('dashboard.teacher.sessionsHint', { count: stats.data.value.sessions_month })" to="/bookings" />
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

      <DashPanel :title="t('resources.mine')" to="/library" class="mb-6">
        <div class="mb-4 flex flex-wrap items-center gap-2" role="tablist">
          <button v-for="tab in tabs" :key="tab" type="button" role="tab" :aria-selected="kind === tab" class="rounded-full px-4 py-1.5 text-sm font-semibold transition" :class="kind === tab ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'" @click="kind = tab">
            {{ tab ? t(`resources.tab${tab === 'video' ? 'Video' : tab === 'book' ? 'Book' : 'Document'}`) : t('dashboard.student.all') }} <span dir="ltr">· {{ tabCount(tab) }}</span>
          </button>
          <RouterLink to="/library/publish" class="btn ms-auto">{{ t('resources.publish') }}</RouterLink>
        </div>
        <DashEmpty v-if="content.data.value && !content.data.value.items.length" icon="inbox" :text="t('dashboard.teacher.noContent')" />
        <ul v-else class="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <li v-for="item in content.data.value?.items ?? []" :key="item.id"><ResourceCard :item="item" /></li>
        </ul>
      </DashPanel>

      <div class="mb-6 grid gap-6 lg:grid-cols-5">
        <DashPanel :title="t('dashboard.teacher.tools')" class="lg:col-span-3">
          <ul class="grid grid-cols-2 gap-3 md:grid-cols-4">
            <li v-for="item in tools" :key="item.key">
              <component :is="item.to ? RouterLink : 'div'" :to="item.to" class="relative flex h-full min-h-32 flex-col justify-between overflow-hidden rounded-2xl bg-gradient-to-br p-4 text-white shadow-sm transition" :class="[item.tone, item.to ? 'hover:-translate-y-0.5 hover:shadow-lift' : 'opacity-80']" :aria-disabled="item.to ? undefined : 'true'">
                <AppIcon :name="item.icon" class="size-7" />
                <span class="block font-extrabold leading-tight">{{ t(`dashboard.student.${item.key}`) }}</span>
                <span class="self-start rounded-full bg-white/25 px-3 py-1 text-xs font-bold">{{ item.to ? t('dashboard.student.open') : t('dashboard.student.soon') }}</span>
              </component>
            </li>
          </ul>
        </DashPanel>
        <DashPanel :title="t('dashboard.teacher.assistant')" class="lg:col-span-2">
          <p class="text-slate-600">{{ t('dashboard.teacher.assistantText') }}</p>
          <RouterLink to="/teacher/courses" class="btn mt-4">{{ t('dashboard.teacher.assistantOpen') }}</RouterLink>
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

        <div class="flex flex-col gap-6 lg:col-span-2">
        <DashPanel :title="t('dashboard.teacher.sessions')" to="/bookings" flush>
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
        <DashPanel :title="t('dashboard.teacher.pupils')">
          <DashEmpty v-if="!pupils.length" icon="family" :text="t('dashboard.teacher.noPupils')" />
          <ul v-else class="flex flex-wrap gap-4">
            <li v-for="pupil in pupils" :key="pupil.id" class="flex w-20 flex-col items-center gap-1 text-center">
              <UserAvatar :name="pupil.name" />
              <span class="w-full truncate text-xs font-medium" dir="auto">{{ pupil.name }}</span>
            </li>
          </ul>
        </DashPanel>
        </div>
      </div>
    </template>
  </StateBlock>
</template>
