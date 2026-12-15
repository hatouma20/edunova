<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { ResourceKind, ResourcePage, TeacherDashboard } from '../../api/types'
import AppIcon, { type IconName } from '../../components/AppIcon.vue'
import BarList, { type Bar } from '../../components/charts/BarList.vue'
import StateBlock from '../../components/StateBlock.vue'
import UserAvatar from '../../components/UserAvatar.vue'
import { useFormat, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import ResourceCard from '../resources/ResourceCard.vue'
import ResourceRow from '../resources/ResourceRow.vue'
import DashEmpty from './DashEmpty.vue'
import DashHero from './DashHero.vue'
import DateBadge from './DateBadge.vue'
import DashPanel from './DashPanel.vue'
import SoftStat from './SoftStat.vue'

const HERO = '/dash/teacher-hero.jpg'
const { t, locale } = useI18n()
const auth = useAuthStore()
const { date } = useFormat()
const stats = useLoad(() => api<TeacherDashboard>('GET', '/dashboard/teacher'))
/** Mes publications : les compteurs viennent de la même page que la liste de l'onglet choisi. */
const kind = ref<'' | ResourceKind>('')
const content = useLoad(() => api<ResourcePage>('GET', `/resources?mine=true&page_size=4${kind.value ? `&kind=${kind.value}` : ''}`))
watch(kind, () => void content.reload())
const tabs = ['', 'document', 'book', 'video'] as const
/** « Ma bibliothèque » : les derniers contenus de la bibliothèque publique, en défilement horizontal. */
const shelf = useLoad(() => api<ResourcePage>('GET', '/resources?page_size=8'))
const rail = ref<HTMLElement>()
const scrollRail = (direction: 1 | -1) => rail.value?.scrollBy({ left: direction * 280, behavior: 'smooth' })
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

const series = computed(() => stats.data.value?.enrollments_14d ?? [])
const nextSession = computed(() => stats.data.value?.next_sessions[0])
const time = (iso: string) => new Intl.DateTimeFormat(locale.value, { weekday: 'short', hour: '2-digit', minute: '2-digit' }).format(new Date(iso))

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
  <DashHero wide :title="`${t('dashboard.hello', { name: firstName })} 👋`" :subtitle="t('dashboard.teacher.intro')">
    <template #art>
      <img :src="HERO" alt="" class="size-full object-cover object-[20%_center] [mask-image:linear-gradient(to_right,transparent,black_30%)] rtl:[mask-image:linear-gradient(to_left,transparent,black_30%)]" />
    </template>
    <RouterLink to="/teacher/courses" class="inline-flex min-h-12 items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-brand-600 to-violet-600 px-6 text-sm font-semibold text-white shadow-md transition hover:brightness-110">{{ t('dashboard.teacher.newCourse') }}<AppIcon name="arrow" class="size-4 rtl:-scale-x-100" /></RouterLink>
  </DashHero>

  <StateBlock :loading="stats.loading.value && !stats.data.value" :error="stats.error.value">
    <template v-if="stats.data.value">
      <div v-if="profileNotice" class="card mb-5 flex flex-col items-start gap-3 border-amber-300 bg-amber-50" role="status">
        <p class="font-semibold text-amber-900">{{ t(`dashboard.teacher.profile.${profileNotice}`) }}</p>
        <RouterLink to="/teacher/profile" class="btn-light">{{ t('dashboard.teacher.profile.open') }}</RouterLink>
      </div>

      <ul class="mb-5 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <SoftStat icon="teacher" tone="bg-violet-100 text-violet-800" :value="stats.data.value.courses_published" :label="t('dashboard.teacher.published')" :hint="`${t('dashboard.teacher.drafts')} : ${stats.data.value.courses_draft}`" to="/teacher/courses" />
        <SoftStat icon="family" tone="bg-sky-100 text-sky-800" :value="stats.data.value.students" :label="t('dashboard.teacher.students')" :hint="t('dashboard.teacher.lessonsHint', { count: stats.data.value.lessons })" :spark="series" />
        <SoftStat icon="exam" tone="bg-emerald-100 text-emerald-700" :value="stats.data.value.copies_to_grade" :label="t('dashboard.teacher.toGrade')" :hint="`${t('dashboard.teacher.assessmentsOpen')} : ${stats.data.value.assessments_open}`" :to="todo[0]?.to" />
        <SoftStat icon="star" tone="bg-amber-100 text-amber-700" :value="stats.data.value.rating === null ? '–' : stats.data.value.rating" :unit="stats.data.value.rating === null ? '' : ' / 5'" :label="t('dashboard.teacher.rating', { count: stats.data.value.reviews })" />
        <li>
          <div class="card flex h-full flex-col justify-between gap-2 p-4">
            <p class="flex items-center gap-2 text-sm font-semibold text-slate-600"><span class="grid size-8 place-items-center rounded-lg bg-brand-50 text-brand-700"><AppIcon name="calendar" class="size-4" /></span>{{ t('dashboard.teacher.nextSession') }}</p>
            <p v-if="nextSession" class="truncate text-lg font-extrabold capitalize" dir="auto">{{ time(nextSession.starts_at) }}</p>
            <p v-else class="text-sm text-slate-500">{{ t('dashboard.noSession') }}</p>
            <p class="muted">{{ t('dashboard.teacher.monthSessions', { count: stats.data.value.sessions_month }) }}</p>
            <RouterLink to="/bookings" class="inline-flex min-h-9 w-fit items-center gap-1.5 rounded-lg bg-[#1e2a6b] px-3 text-xs font-semibold text-white transition hover:brightness-125">{{ t('dashboard.teacher.details') }}<AppIcon name="arrow" class="size-3.5 rtl:-scale-x-100" /></RouterLink>
          </div>
        </li>
      </ul>

      <div class="mb-5 grid gap-5 lg:grid-cols-3">
        <DashPanel :title="t('dashboard.teacher.sessions')" to="/bookings" flush>
          <DashEmpty v-if="!stats.data.value.next_sessions.length" icon="calendar" :text="t('dashboard.noSession')" />
          <ul v-else class="divide-y divide-slate-100">
            <li v-for="booking in stats.data.value.next_sessions" :key="booking.id" class="flex items-center gap-3 px-5 py-3">
              <DateBadge :iso="booking.starts_at" />
              <div class="min-w-0 flex-1">
                <p class="truncate text-sm font-semibold" dir="auto">{{ booking.student_name }}</p>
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

        <DashPanel :title="t('dashboard.teacher.contents')" to="/library">
          <div class="mb-3 flex flex-wrap items-center gap-1.5" role="tablist">
            <button v-for="tab in tabs" :key="tab" type="button" role="tab" :aria-selected="kind === tab" class="rounded-full px-3 py-1 text-xs font-semibold transition" :class="kind === tab ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'" @click="kind = tab">
              {{ tab ? t(`resources.tab${tab === 'video' ? 'Video' : tab === 'book' ? 'Book' : 'Document'}`) : t('dashboard.student.all') }} <span dir="ltr">· {{ tabCount(tab) }}</span>
            </button>
          </div>
          <DashEmpty v-if="content.data.value && !content.data.value.items.length" icon="inbox" :text="t('dashboard.teacher.noContent')">
            <RouterLink to="/library/publish" class="btn-light">{{ t('resources.publish') }}</RouterLink>
          </DashEmpty>
          <ul v-else class="divide-y divide-slate-100">
            <li v-for="item in (content.data.value?.items ?? []).slice(0, 3)" :key="item.id"><ResourceRow :item="item" /></li>
          </ul>
        </DashPanel>
      </div>

      <div class="mb-5 grid gap-5 lg:grid-cols-5">
        <DashPanel :title="t('dashboard.teacher.shelf')" to="/library" class="lg:col-span-3">
          <DashEmpty v-if="shelf.data.value && !shelf.data.value.items.length" icon="inbox" :text="t('resources.empty')" />
          <div v-else class="relative">
            <button type="button" class="absolute -start-3 top-1/2 z-10 grid size-8 -translate-y-1/2 place-items-center rounded-full bg-surface shadow-lift ring-1 ring-slate-200 hover:bg-slate-50" :aria-label="t('common.previous')" @click="scrollRail(-1)"><AppIcon name="chevron" class="size-4 rotate-90 rtl:-rotate-90" /></button>
            <ul ref="rail" class="flex snap-x gap-3 overflow-x-auto scroll-smooth pb-1 [scrollbar-width:none]">
              <li v-for="item in shelf.data.value?.items ?? []" :key="item.id" class="w-56 shrink-0 snap-start"><ResourceCard :item="item" /></li>
            </ul>
            <button type="button" class="absolute -end-3 top-1/2 z-10 grid size-8 -translate-y-1/2 place-items-center rounded-full bg-surface shadow-lift ring-1 ring-slate-200 hover:bg-slate-50" :aria-label="t('common.next')" @click="scrollRail(1)"><AppIcon name="chevron" class="size-4 -rotate-90 rtl:rotate-90" /></button>
          </div>
        </DashPanel>

        <DashPanel :title="t('dashboard.teacher.tools')" class="lg:col-span-2">
          <ul class="grid grid-cols-2 gap-3">
            <li v-for="item in tools" :key="item.key">
              <component :is="item.to ? RouterLink : 'div'" :to="item.to" class="relative flex h-full min-h-24 flex-col justify-between overflow-hidden rounded-2xl bg-gradient-to-br p-3 text-white shadow-sm transition" :class="[item.tone, item.to ? 'hover:-translate-y-0.5 hover:shadow-lift' : 'opacity-80']" :aria-disabled="item.to ? undefined : 'true'">
                <AppIcon :name="item.icon" class="size-6" />
                <span class="block text-sm font-extrabold leading-tight">{{ t(`dashboard.student.${item.key}`) }}</span>
                <span class="self-start rounded-full bg-white/25 px-2.5 py-0.5 text-[11px] font-bold">{{ item.to ? t('dashboard.student.open') : t('dashboard.student.soon') }}</span>
              </component>
            </li>
          </ul>
        </DashPanel>
      </div>

      <div class="mb-5 grid gap-5 lg:grid-cols-5">
        <DashPanel :title="t('dashboard.teacher.myCourses')" to="/teacher/courses" class="lg:col-span-3">
          <DashEmpty v-if="!bars.length" icon="book" :text="t('dashboard.teacher.noCourses')">
            <RouterLink to="/teacher/library" class="btn-light">{{ t('dashboard.teacher.library') }}</RouterLink>
          </DashEmpty>
          <BarList v-else :bars="bars" />
        </DashPanel>

        <section class="relative isolate flex flex-col justify-center gap-3 overflow-hidden rounded-3xl bg-gradient-to-br from-[#312e81] via-[#4338ca] to-[#7c3aed] p-6 text-white shadow-card lg:col-span-2">
          <div aria-hidden="true" class="absolute -end-10 -top-10 -z-10 size-48 rounded-full bg-white/10 blur-2xl" />
          <h2 class="flex items-center gap-2 text-xl font-extrabold">{{ t('dashboard.teacher.assistant') }} <span class="rounded-full bg-white/20 px-2 py-0.5 text-xs font-bold">Beta</span></h2>
          <p class="text-sm text-white/85">{{ t('dashboard.teacher.assistantText') }}</p>
          <RouterLink to="/teacher/courses" class="inline-flex min-h-10 w-fit items-center gap-2 rounded-xl bg-white px-4 text-sm font-semibold text-[#312e81] shadow-md transition hover:bg-white/90">{{ t('dashboard.teacher.assistantOpen') }}<AppIcon name="arrow" class="size-4 rtl:-scale-x-100" /></RouterLink>
        </section>
      </div>

      <DashPanel v-if="stats.data.value.grading.length" :title="t('dashboard.teacher.grading')" flush>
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
    </template>
  </StateBlock>
</template>
