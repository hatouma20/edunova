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
import { useLoad } from '../../lib/use'
import { useCatalog } from '../../stores/catalog'
import { useAuthStore } from '../../stores/auth'
import ResourceRow from '../resources/ResourceRow.vue'
import DashEmpty from './DashEmpty.vue'
import DashPanel from './DashPanel.vue'
import TeacherStat from './TeacherStat.vue'

const HERO = '/dash/teacher-hero.jpg'
const { t, locale } = useI18n()
const auth = useAuthStore()
const { label } = useCatalog()
const stats = useLoad(() => api<TeacherDashboard>('GET', '/dashboard/teacher'))
/** Mes publications : les compteurs viennent de la même page que la liste de l'onglet choisi. */
const kind = ref<'' | ResourceKind>('')
const content = useLoad(() => api<ResourcePage>('GET', `/resources?mine=true&page_size=4${kind.value ? `&kind=${kind.value}` : ''}`))
watch(kind, () => void content.reload())
const tabs = ['', 'document', 'book', 'video'] as const
/** « Ma bibliothèque » : les derniers contenus de la bibliothèque publique, en défilement horizontal. */
const shelf = useLoad(() => api<ResourcePage>('GET', '/resources?page_size=8'))
const rail = ref<HTMLElement>()
const CLASS_ART = '/dash/class-art.jpg'
const ASSISTANT_ART = '/dash/assistant-art.jpg'
/** Une couverture de livre : la première page du PDF ; sans elle, la pastille de la matière reste. */
const noCover = ref(new Set<string>())
const scrollRail = (direction: 1 | -1) => rail.value?.scrollBy({ left: direction * 280, behavior: 'smooth' })
const tabCount = (tab: '' | ResourceKind) => {
  const counts = content.data.value?.counts
  return counts ? (tab ? counts[tab] : counts.document + counts.book + counts.video) : 0
}
/** Quelques-uns de ses élèves : inscrits à ses cours, ayant réservé, ou dont la demande a été acceptée. */
const pupils = computed(() => stats.data.value?.pupils ?? [])
/** Outils pédagogiques : ceux qui existent ouvrent une page, les autres sont annoncés « bientôt ». */
const tools: { key: string; icon: IconName; tone: string; to?: string }[] = [
  { key: 'games', icon: 'gamepad', tone: 'bg-[#ece7ff] text-[#5b3fd1]', to: '/games' },
  { key: 'coding', icon: 'code', tone: 'bg-[#e2efff] text-[#1d5fd6]', to: '/courses?subject=computer_science' },
  { key: 'robotics', icon: 'robot', tone: 'bg-[#e3f6ec] text-[#168a5b]' },
  { key: 'web', icon: 'globe', tone: 'bg-[#ffeedd] text-[#d9731a]' },
]
const firstName = computed(() => auth.user?.full_name.split(/\s+/)[0] ?? '')
/** Tant que le profil n'est pas validé, aucun cours ne peut être publié. */
const profileNotice = computed(() => {
  const status = stats.data.value?.profile_status
  return status === 'approved' ? '' : status ?? 'missing'
})

const series = computed(() => stats.data.value?.enrollments_14d ?? [])
const nextSession = computed(() => stats.data.value?.next_sessions[0])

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
    { icon: 'check', label: t('dashboard.teacher.assessmentsOpen'), count: data.assessments_open, to: '/teacher/assessments' },
  ]
})
const hours = (iso: string) => new Intl.DateTimeFormat(locale.value, { hour: '2-digit', minute: '2-digit' }).format(new Date(iso))
const longDate = (iso: string) => new Intl.DateTimeFormat(locale.value, { weekday: 'long', day: 'numeric', month: 'long' }).format(new Date(iso))
const isToday = (iso: string) => new Date(iso).toDateString() === new Date().toDateString()
/** « Aujourd'hui · 16:00 » ou « sam. 14 déc. · 16:00 ». */
const when = (iso: string) => `${isToday(iso) ? t('dashboard.teacher.today') : new Intl.DateTimeFormat(locale.value, { weekday: 'short', day: 'numeric', month: 'short' }).format(new Date(iso))} · ${hours(iso)}`
const others = computed(() => (stats.data.value?.next_sessions ?? []).slice(1, 3))
</script>

<template>
  <header class="relative isolate -mx-4 mb-4 min-h-[17.2rem] overflow-hidden bg-gradient-to-r from-[#dde5ff] via-[#e8ecff] to-[#edf0ff] text-[#0b1b4d] sm:-mx-7">
    <img :src="HERO" alt="" class="pointer-events-none absolute inset-y-0 end-0 -z-10 hidden h-full w-[62%] object-cover object-right [mask-image:linear-gradient(to_right,transparent,black_28%)] md:block rtl:[mask-image:linear-gradient(to_left,transparent,black_28%)]" />
    <div class="px-6 pb-8 pt-[7.6rem] sm:px-10">
      <h1 class="text-[clamp(2rem,2.9vw,3rem)] font-extrabold leading-tight tracking-tight">{{ `${t('dashboard.helloPlain', { name: firstName })} 👋` }}</h1>
      <p class="mt-1 max-w-[36rem] text-[1.05rem] font-semibold">{{ t('dashboard.teacher.lead') }}</p>
      <RouterLink to="/teacher/courses" class="mt-4 inline-flex min-h-12 items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-[#2b3fd1] to-[#3b2fd1] px-6 text-sm font-semibold text-white shadow-md transition hover:brightness-110">{{ t('dashboard.teacher.newCourse') }}<AppIcon name="arrow" class="size-4 rtl:-scale-x-100" /></RouterLink>
      <RouterLink to="/teacher/assessments" data-test="open-assessments" class="mt-4 ms-3 inline-flex min-h-12 items-center justify-center gap-2 rounded-xl bg-white px-6 text-sm font-semibold text-[#2b3fd1] shadow-md ring-1 ring-[#2b3fd1]/20 transition hover:bg-[#f4f6ff]">{{ t('assessments.teacherTitle') }}<AppIcon name="exam" class="size-4" /></RouterLink>
    </div>
  </header>

  <StateBlock :loading="stats.loading.value && !stats.data.value" :error="stats.error.value">
    <template v-if="stats.data.value">
      <div v-if="profileNotice" class="card mb-4 flex flex-col items-start gap-3 border-amber-300 bg-amber-50" role="status">
        <p class="font-semibold text-amber-900">{{ t(`dashboard.teacher.profile.${profileNotice}`) }}</p>
        <RouterLink to="/teacher/profile" class="btn-light">{{ t('dashboard.teacher.profile.open') }}</RouterLink>
      </div>

      <ul class="mb-4 grid grid-cols-2 gap-4 lg:grid-cols-5">
        <TeacherStat icon="teacher" hue="violet" :title="t('dashboard.teacher.kpiCourses')" :value="stats.data.value.courses_published" :caption="`${t('dashboard.teacher.published')} · ${t('dashboard.teacher.drafts').toLowerCase()} ${stats.data.value.courses_draft}`" to="/teacher/courses" />
        <TeacherStat icon="family" hue="blue" :title="t('dashboard.teacher.kpiPupils')" :value="stats.data.value.students" :caption="t('dashboard.teacher.students')" :spark="series" />
        <TeacherStat icon="exam" hue="green" :title="t('dashboard.teacher.kpiGrade')" :value="stats.data.value.copies_to_grade" :caption="`${t('dashboard.teacher.toGrade')} · ${t('dashboard.teacher.assessmentsOpen').toLowerCase()} ${stats.data.value.assessments_open}`" :to="todo[0]?.to" />
        <TeacherStat icon="star" hue="amber" :title="t('dashboard.teacher.kpiRating')" :value="stats.data.value.rating === null ? '–' : stats.data.value.rating" :unit="stats.data.value.rating === null ? '' : ' / 5'" :caption="t('dashboard.teacher.rating', { count: stats.data.value.reviews })" />
        <li>
          <div class="flex h-full min-h-[8.5rem] flex-col justify-between gap-1 rounded-2xl bg-white p-4 text-[#0f172a] shadow-sm ring-1 ring-slate-100">
            <p class="flex items-center gap-2.5 text-[0.85rem] font-bold"><AppIcon name="calendar" class="size-9 text-indigo-600" />{{ t('dashboard.teacher.nextSession') }}</p>
            <p v-if="nextSession" class="text-lg font-extrabold leading-tight text-[#2b3fd1]" dir="auto">{{ when(nextSession.starts_at) }}</p>
            <p v-else class="text-sm text-[#475569]">{{ t('dashboard.noSession') }}</p>
            <p v-if="nextSession" class="truncate text-sm font-semibold text-[#2b3fd1]" dir="auto">{{ nextSession.student_name }}</p>
            <p class="text-xs font-medium text-[#475569]">{{ t('dashboard.teacher.monthSessions', { count: stats.data.value.sessions_month }) }}</p>
            <RouterLink to="/bookings" class="inline-flex min-h-9 w-fit items-center gap-1.5 rounded-lg bg-[#1e2a6b] px-3 text-xs font-semibold text-white transition hover:brightness-125">{{ t('dashboard.teacher.details') }}<AppIcon name="arrow" class="size-3.5 rtl:-scale-x-100" /></RouterLink>
          </div>
        </li>
      </ul>

      <div class="mb-4 grid gap-4 lg:grid-cols-[1.37fr_1fr_1.16fr]">
        <DashPanel :title="t('dashboard.teacher.sessions')" icon="calendar" to="/bookings" :more="t('dashboard.teacher.pupilsAll')">
          <DashEmpty v-if="!nextSession" icon="calendar" :text="t('dashboard.noSession')" />
          <template v-else>
            <div class="relative isolate overflow-hidden rounded-2xl bg-gradient-to-br from-[#eceaff] to-[#dad6ff] p-4 text-[#0b1b4d]">
              <img :src="CLASS_ART" alt="" class="pointer-events-none absolute inset-y-0 end-0 -z-10 hidden h-full w-[42%] object-cover object-left [mask-image:linear-gradient(to_right,transparent,black_30%)] sm:block rtl:[mask-image:linear-gradient(to_left,transparent,black_30%)]" />
              <span class="pill" :class="nextSession.status === 'confirmed' ? 'pill-success' : 'pill-warn'">{{ t(`bookings.${nextSession.status}`) }}</span>
              <p class="mt-2 text-lg font-extrabold leading-tight" dir="auto">{{ t('dashboard.teacher.sessionWith', { name: nextSession.student_name }) }}</p>
              <p class="mt-1.5 flex items-center gap-2 text-sm font-medium"><AppIcon name="clock" class="size-4 text-indigo-600" /><span class="capitalize">{{ longDate(nextSession.starts_at) }}</span> · <span dir="ltr">{{ hours(nextSession.starts_at) }} – {{ hours(nextSession.ends_at) }}</span></p>
              <RouterLink to="/bookings" class="mt-3 inline-flex min-h-10 items-center gap-2 rounded-xl bg-gradient-to-r from-[#2b3fd1] to-[#3b2fd1] px-4 text-sm font-semibold text-white shadow-md transition hover:brightness-110">{{ t('dashboard.teacher.viewSession') }}<AppIcon name="arrow" class="size-4 rtl:-scale-x-100" /></RouterLink>
            </div>
            <ul v-if="others.length" class="mt-2 divide-y divide-slate-100">
              <li v-for="booking in others" :key="booking.id" class="flex items-center gap-3 py-1.5">
                <span class="min-w-0 flex-1 truncate text-sm font-semibold" dir="auto">{{ booking.student_name }}</span>
                <span class="muted shrink-0">{{ when(booking.starts_at) }}</span>
              </li>
            </ul>
          </template>
        </DashPanel>

        <DashPanel :title="t('dashboard.teacher.pupils')" icon="family" to="/teacher/students" :more="t('dashboard.teacher.pupilsAll')">
          <DashEmpty v-if="!pupils.length" icon="family" :text="t('dashboard.teacher.noPupils')" />
          <ul v-else class="flex flex-wrap justify-around gap-x-3 gap-y-4 pt-3">
            <li v-for="pupil in pupils.slice(0, 4)" :key="pupil.id" class="flex w-20 flex-col items-center gap-1.5 text-center">
              <UserAvatar :name="pupil.name" class="ring-4 ring-white shadow-md" />
              <span class="w-full truncate text-sm font-bold" dir="auto">{{ pupil.name }}</span>
            </li>
          </ul>
        </DashPanel>

        <DashPanel :title="t('dashboard.teacher.contents')" icon="book" to="/library" :more="t('dashboard.teacher.pupilsAll')">
          <div class="mb-2 flex flex-wrap items-center gap-1.5" role="tablist">
            <button v-for="tab in tabs" :key="tab" type="button" role="tab" :aria-selected="kind === tab" class="rounded-full px-3 py-1 text-xs font-semibold transition" :class="kind === tab ? 'bg-[#e4e9ff] text-[#2b3fd1] ring-1 ring-[#c9d2ff]' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'" @click="kind = tab">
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

      <div class="mb-4 grid gap-4 lg:grid-cols-[1.3fr_1.05fr_1fr]">
        <DashPanel :title="t('dashboard.teacher.shelf')" icon="book" to="/library" :more="t('dashboard.teacher.pupilsAll')">
          <DashEmpty v-if="shelf.data.value && !shelf.data.value.items.length" icon="inbox" :text="t('resources.empty')" />
          <div v-else class="relative">
            <button type="button" class="absolute -start-3 top-1/3 z-10 grid size-8 -translate-y-1/2 place-items-center rounded-full bg-surface shadow-lift ring-1 ring-slate-200 hover:bg-slate-50" :aria-label="t('common.previous')" @click="scrollRail(-1)"><AppIcon name="chevron" class="size-4 rotate-90 rtl:-rotate-90" /></button>
            <ul ref="rail" class="flex snap-x gap-3 overflow-x-auto scroll-smooth px-1 pb-1 [scrollbar-width:none]">
              <li v-for="item in shelf.data.value?.items ?? []" :key="item.id" class="w-[5.6rem] shrink-0 snap-start">
                <component :is="item.kind === 'video' ? 'a' : 'a'" :href="item.kind === 'video' ? item.url! : `/api/v1/resources/${item.id}/file?view=true`" target="_blank" rel="noopener noreferrer" class="flex flex-col items-center gap-1 text-center">
                  <span class="relative grid h-24 w-full place-items-center overflow-hidden rounded-lg bg-slate-100 shadow-md ring-1 ring-slate-200">
                    <AppIcon :name="item.kind === 'video' ? 'play' : 'book'" class="size-8 text-brand-600" />
                    <img v-if="item.kind !== 'video' && !noCover.has(item.id)" :src="`/api/v1/resources/${item.id}/cover`" alt="" loading="lazy" class="absolute inset-0 size-full bg-white object-cover object-top" @error="noCover.add(item.id)" />
                  </span>
                  <span class="line-clamp-2 w-full text-[0.72rem] font-bold leading-tight" dir="auto">{{ item.title }}</span>
                  <span class="muted truncate">{{ label('levels', item.level) }}</span>
                </component>
              </li>
            </ul>
            <button type="button" class="absolute -end-3 top-1/3 z-10 grid size-8 -translate-y-1/2 place-items-center rounded-full bg-surface shadow-lift ring-1 ring-slate-200 hover:bg-slate-50" :aria-label="t('common.next')" @click="scrollRail(1)"><AppIcon name="chevron" class="size-4 -rotate-90 rtl:rotate-90" /></button>
          </div>
        </DashPanel>

        <DashPanel :title="t('dashboard.teacher.tools')" icon="rocket">
          <ul class="grid grid-cols-4 gap-2.5">
            <li v-for="item in tools" :key="item.key">
              <component :is="item.to ? RouterLink : 'div'" :to="item.to" class="flex h-full min-h-28 flex-col items-center justify-center gap-1.5 rounded-2xl p-2 text-center shadow-sm ring-1 ring-white transition" :class="[item.tone, item.to ? 'hover:-translate-y-0.5 hover:shadow-lift' : 'opacity-80']" :aria-disabled="item.to ? undefined : 'true'">
                <AppIcon :name="item.icon" class="size-9" />
                <span class="block text-[0.78rem] font-extrabold leading-tight">{{ t(`dashboard.student.${item.key}`) }}</span>
                <span v-if="!item.to" class="rounded-full bg-white/70 px-2 py-0.5 text-[10px] font-bold">{{ t('dashboard.student.soon') }}</span>
              </component>
            </li>
          </ul>
        </DashPanel>

        <section class="relative isolate flex min-h-44 flex-col justify-center gap-2 overflow-hidden rounded-3xl bg-gradient-to-br from-[#4b3fd8] via-[#5b42e6] to-[#7a4df0] p-5 text-white shadow-card">
          <img :src="ASSISTANT_ART" alt="" class="pointer-events-none absolute inset-y-0 end-0 -z-10 hidden h-full w-[40%] object-cover object-[center_top] [mask-image:linear-gradient(to_right,transparent,black_35%)] sm:block rtl:[mask-image:linear-gradient(to_left,transparent,black_35%)]" />
          <h2 class="flex items-center gap-2 text-xl font-extrabold">{{ t('dashboard.teacher.assistant') }} <span class="rounded-full bg-white/20 px-2 py-0.5 text-xs font-bold">Beta</span></h2>
          <p class="max-w-[16rem] text-[0.82rem] text-white/90">{{ t('dashboard.teacher.assistantText') }}</p>
          <RouterLink to="/teacher/courses" class="inline-flex min-h-10 w-fit items-center gap-2 rounded-xl bg-white px-4 text-sm font-semibold text-[#3b2fd1] shadow-md transition hover:bg-white/90">{{ t('dashboard.teacher.assistantOpen') }}<AppIcon name="arrow" class="size-4 rtl:-scale-x-100" /></RouterLink>
        </section>
      </div>

      <div class="mb-4 grid gap-4 lg:grid-cols-5">
        <DashPanel :title="t('dashboard.teacher.myCourses')" to="/teacher/courses" class="lg:col-span-3">
          <DashEmpty v-if="!bars.length" icon="book" :text="t('dashboard.teacher.noCourses')">
            <RouterLink to="/teacher/library" class="btn-light">{{ t('dashboard.teacher.library') }}</RouterLink>
          </DashEmpty>
          <BarList v-else :bars="bars" />
        </DashPanel>

        <DashPanel v-if="stats.data.value.grading.length" :title="t('dashboard.teacher.grading')" class="lg:col-span-2" flush>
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
      </div>
    </template>
  </StateBlock>
</template>
