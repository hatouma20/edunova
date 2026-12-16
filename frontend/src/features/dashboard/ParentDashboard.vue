<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { AssessmentSummary, Booking, Progress, ResourcePage, Rewards, User } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import RingProgress from '../../components/charts/RingProgress.vue'
import StateBlock from '../../components/StateBlock.vue'
import UserAvatar from '../../components/UserAvatar.vue'
import { subjectStyle } from '../../lib/subjects'
import { useFormat, useLoad } from '../../lib/use'
import { useCatalog } from '../../stores/catalog'
import { useAuthStore } from '../../stores/auth'
import ResourceRow from '../resources/ResourceRow.vue'
import DashEmpty from './DashEmpty.vue'
import DashHero from './DashHero.vue'
import DashPanel from './DashPanel.vue'
import PastelStat from './PastelStat.vue'

const HERO = '/dash/parent-hero.jpg'
const { t, locale } = useI18n()
const auth = useAuthStore()
const { date } = useFormat()
const { label } = useCatalog()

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
      handed: copies.filter((item) => item.status === 'submitted' || item.status === 'graded').length,
      missed: copies.filter((item) => item.status === 'missed').length,
    }
  }),
)
const sessions = computed(() =>
  (bookings.data.value ?? [])
    .filter((item) => item.status !== 'cancelled' && new Date(item.starts_at) > new Date())
    .sort((a, b) => a.starts_at.localeCompare(b.starts_at))
    .slice(0, 4),
)
/** L'enfant dont on regarde le détail ; le premier tant que le parent n'a pas choisi. */
const pick = ref('')
const current = computed(() => cards.value.find((card) => card.child.id === pick.value) ?? cards.value[0])
/** Rien n'est demandé tant que les enfants ne sont pas connus : une requête sans niveau pourrait arriver après la bonne. */
const library = useLoad(async () => {
  const child = current.value?.child
  return child ? api<ResourcePage>('GET', `/resources?page_size=4${child.level ? `&level=${child.level}` : ''}`) : undefined
})
watch(() => current.value?.child.id, () => void library.reload())
/** Les cours de l'enfant choisi, du plus avancé au moins avancé. */
const followedCourses = computed(() =>
  (courses.data.value ?? [])
    .filter((item) => item.student_id === current.value?.child.id)
    .sort((a, b) => b.completed / Math.max(b.lessons, 1) - a.completed / Math.max(a.lessons, 1))
    .slice(0, 3),
)
/** Les derniers devoirs et examens, rendus ou non, du plus récent au plus ancien. */
const recent = computed(() =>
  (assessments.data.value ?? [])
    .filter((item) => item.student_id === current.value?.child.id)
    .sort((a, b) => b.due_at.localeCompare(a.due_at))
    .slice(0, 3),
)
/** Avancement de chaque cours suivi, pour les barres à côté de l'anneau. */
const bars = computed(() =>
  (courses.data.value ?? [])
    .filter((item) => item.student_id === current.value?.child.id)
    .slice(0, 5)
    .map((item) => ({ id: item.course_id, title: item.title, percent: Math.round((item.completed / Math.max(item.lessons, 1)) * 100) })),
)
/** Mot d'encouragement tiré de l'avancement réel (leçons terminées sur leçons proposées). */
const praise = computed(() => {
  const card = current.value
  const percent = card && card.lessons ? (card.done / card.lessons) * 100 : 0
  const tier = percent >= 80 ? 'great' : percent >= 40 ? 'good' : percent > 0 ? 'start' : 'zero'
  return { title: t(`dashboard.parent.${tier}Title`), text: t(`dashboard.parent.${tier}Text`) }
})
const weekday = (iso: string) => new Intl.DateTimeFormat(locale.value, { weekday: 'short' }).format(new Date(iso))
const dayOf = (iso: string) => new Intl.DateTimeFormat(locale.value, { day: 'numeric' }).format(new Date(iso))
const monthOf = (iso: string) => new Intl.DateTimeFormat(locale.value, { month: 'short' }).format(new Date(iso))
const hours = (iso: string) => new Intl.DateTimeFormat(locale.value, { hour: '2-digit', minute: '2-digit' }).format(new Date(iso))
const childFirst = computed(() => current.value?.child.full_name.split(/\s+/)[0] ?? '')
</script>

<template>
  <DashHero flip :title="`${t('dashboard.helloPlain', { name: firstName })} 👋`" :subtitle="t('dashboard.parent.lead')">
    <template #art>
      <img :src="HERO" alt="" class="size-full object-cover object-top [mask-image:linear-gradient(to_right,black_70%,transparent)] rtl:[mask-image:linear-gradient(to_left,black_70%,transparent)]" />
    </template>
    <label v-if="cards.length" class="flex items-center gap-3 rounded-2xl bg-surface/90 py-2 pe-3 ps-2 shadow-sm ring-1 ring-white/70">
      <UserAvatar v-if="current" :name="current.child.full_name" size="sm" />
      <span class="sr-only">{{ t('nav.children') }}</span>
      <select :value="current?.child.id" class="min-w-44 cursor-pointer border-0 bg-transparent py-1 pe-6 text-sm font-semibold text-slate-900 focus:ring-0 focus:outline-none" :aria-label="t('nav.children')" @change="pick = ($event.target as HTMLSelectElement).value">
        <option v-for="card in cards" :key="card.child.id" :value="card.child.id">{{ card.child.full_name }}</option>
      </select>
    </label>
  </DashHero>

  <StateBlock :loading="loading" :error="error">
    <div v-if="!cards.length" class="card flex flex-col items-start gap-3">
      <p class="text-slate-600">{{ t('dashboard.parent.noChildren') }}</p>
      <RouterLink to="/children" class="btn">{{ t('children.add') }}</RouterLink>
    </div>
    <template v-else-if="current">
      <ul class="mb-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
        <PastelStat icon="trophy" hue="green" :value="current.average === null ? '–' : current.average" :unit="current.average === null ? '' : ' %'" :label="t('dashboard.parent.quizAverage')" />
        <PastelStat icon="calendar" hue="violet" :value="current.followed" :label="t('dashboard.coursesFollowed')" :hint="`${current.done} / ${current.lessons} ${t('dashboard.lessonsDone').toLowerCase()}`" to="/my/courses" />
        <PastelStat icon="check" hue="blue" :value="current.handed" :label="t('dashboard.parent.handed')" :hint="current.due ? t('dashboard.parent.due', { count: current.due }) : undefined" to="/my/assessments" />
        <PastelStat icon="star" hue="amber" :value="current.mark === null ? '–' : current.mark" :unit="current.mark === null ? '' : ' / 20'" :label="t('dashboard.parent.markLabel')" :hint="`${current.points} ${t('dashboard.points').toLowerCase()}`" />
      </ul>

      <div class="mb-4 grid gap-4 lg:grid-cols-5">
        <DashPanel :title="t('dashboard.parent.progressOf', { name: childFirst })" to="/my/courses" :more="t('dashboard.parent.details')" class="lg:col-span-3">
          <div class="flex flex-wrap items-center gap-5">
            <RingProgress :value="current.done" :max="current.lessons" :label="t('dashboard.lessonsDone')" :size="124" />
            <div class="min-w-0 flex-1">
              <p class="text-lg font-extrabold leading-tight">{{ praise.title }}</p>
              <p class="muted">{{ praise.text }}</p>
              <p class="mt-2 text-sm font-semibold"><span dir="ltr">{{ current.done }} / {{ current.lessons }}</span> {{ t('dashboard.lessonsDone').toLowerCase() }}</p>
              <div class="mt-2 flex flex-wrap gap-2">
                <span class="pill" :class="current.due ? 'pill-warn' : 'pill-neutral'">{{ t('dashboard.parent.due', { count: current.due }) }}</span>
                <span v-if="current.missed" class="pill pill-danger">{{ t('dashboard.parent.missed', { count: current.missed }) }}</span>
              </div>
            </div>
            <ul v-if="bars.length" class="flex h-24 items-end gap-2" role="img" :aria-label="t('dashboard.coursesFollowed')">
              <li v-for="bar in bars" :key="bar.id" :title="`${bar.title} : ${bar.percent} %`" class="flex h-full w-5 items-end rounded-md bg-brand-50">
                <span class="block w-full rounded-md bg-gradient-to-t from-brand-600 to-violet-400" :style="{ height: `${Math.max(bar.percent, 14)}%` }" />
              </li>
            </ul>
          </div>
        </DashPanel>

        <DashPanel :title="t('dashboard.parent.recent')" to="/my/assessments" :more="t('dashboard.parent.all')" class="lg:col-span-2" flush>
          <DashEmpty v-if="!recent.length" icon="check" :text="t('dashboard.parent.noActivity')" />
          <ul v-else class="divide-y divide-slate-100">
            <li v-for="item in recent" :key="`${item.id}-${item.student_id}`" class="flex items-center gap-3 px-5 py-2.5">
              <span class="grid size-8 shrink-0 place-items-center rounded-lg" :class="item.status === 'graded' ? 'bg-emerald-100 text-emerald-700' : 'bg-amber-100 text-amber-700'"><AppIcon :name="item.status === 'graded' ? 'check' : 'exam'" class="size-4" /></span>
              <div class="min-w-0">
                <p class="truncate text-[0.8rem] font-semibold" dir="auto">{{ t(`assessments.${item.kind}`) }} : {{ item.title }}</p>
                <p class="muted truncate" dir="auto">{{ t(`assessments.status_${item.status}`) }}<template v-if="item.mark !== null"> · {{ item.mark }} / 20</template> · {{ date(item.due_at) }}</p>
              </div>
            </li>
          </ul>
        </DashPanel>
      </div>

      <div class="mb-4 grid gap-4 lg:grid-cols-5">
        <DashPanel :title="t('dashboard.parent.favourites', { name: childFirst })" to="/my/courses" :more="t('dashboard.parent.more')" class="lg:col-span-3">
          <DashEmpty v-if="!followedCourses.length" icon="book" :text="t('dashboard.noCourses')" />
          <ul v-else class="grid grid-cols-3 gap-3">
            <li v-for="item in followedCourses" :key="item.course_id">
              <RouterLink :to="`/courses/${item.course_id}`" class="flex h-full flex-col items-center gap-1 text-center transition hover:-translate-y-0.5">
                <span class="grid h-20 w-full place-items-center rounded-2xl" :class="subjectStyle(item.subject).tint"><AppIcon :name="subjectStyle(item.subject).icon" class="size-10" /></span>
                <span class="line-clamp-1 w-full text-[0.8rem] font-bold" dir="auto">{{ item.title }}</span>
                <span class="muted">{{ label('subjects', item.subject) }}</span>
                <span class="block h-1.5 w-full overflow-hidden rounded-full bg-slate-100"><span class="block h-full rounded-full bg-emerald-500" :style="{ width: `${Math.round((item.completed / Math.max(item.lessons, 1)) * 100)}%` }" /></span>
              </RouterLink>
            </li>
          </ul>
        </DashPanel>

        <DashPanel :title="t('dashboard.parent.calendar')" to="/bookings" :more="t('dashboard.parent.planning')" class="lg:col-span-2" flush>
          <DashEmpty v-if="!sessions.length" icon="calendar" :text="t('dashboard.noSession')">
            <RouterLink to="/teachers" class="btn-light">{{ t('dashboard.findTeacher') }}</RouterLink>
          </DashEmpty>
          <ul v-else class="divide-y divide-slate-100">
            <li v-for="booking in sessions" :key="booking.id" class="flex items-center gap-3 px-5 py-3">
              <span class="grid size-14 shrink-0 place-content-center rounded-xl bg-sky-50 text-center text-sky-900 ring-1 ring-sky-100" aria-hidden="true">
                <span class="text-[0.65rem] font-semibold capitalize leading-none">{{ weekday(booking.starts_at) }}</span>
                <span class="text-xl font-extrabold leading-tight" dir="ltr">{{ dayOf(booking.starts_at) }}</span>
                <span class="text-[0.65rem] font-semibold capitalize leading-none">{{ monthOf(booking.starts_at) }}</span>
              </span>
              <div class="min-w-0 flex-1">
                <p class="truncate text-sm font-bold" dir="auto">{{ t('dashboard.parent.sessionWith', { name: booking.teacher_name }) }}</p>
                <p class="muted truncate" dir="auto">{{ booking.student_name }}</p>
                <p class="muted" dir="ltr">{{ hours(booking.starts_at) }} – {{ hours(booking.ends_at) }}</p>
              </div>
              <RouterLink to="/bookings" class="inline-flex min-h-8 shrink-0 items-center rounded-lg bg-[#3b3fd1] px-3 text-xs font-semibold text-white hover:brightness-110">{{ t('dashboard.parent.open') }}</RouterLink>
            </li>
          </ul>
          <p class="px-5 pb-3 pt-2">
            <RouterLink to="/teachers" class="inline-flex min-h-9 items-center gap-2 text-sm font-semibold text-[#3b3fd1] hover:underline" data-test="request-session"><AppIcon name="calendar" class="size-4" />{{ t('dashboard.parent.requestSession') }}</RouterLink>
          </p>
        </DashPanel>
      </div>

      <div class="grid gap-4 lg:grid-cols-5">
        <section class="relative isolate flex flex-col justify-center gap-3 overflow-hidden rounded-3xl bg-gradient-to-r from-[#c7d2fe] via-[#ddd6fe] to-[#fde7b0] p-6 text-[#0f172a] shadow-card lg:col-span-3">
          <span class="absolute end-4 top-1/2 flex -translate-y-1/2 items-end gap-1 text-7xl" aria-hidden="true"><span>🏆</span><span class="-mb-2 text-6xl">⭐</span></span>
          <h2 class="text-xl font-extrabold">{{ t('dashboard.parent.encourage', { name: childFirst }) }}</h2>
          <p class="max-w-[15rem] text-sm font-medium opacity-80">{{ t('dashboard.parent.encourageText', { n: current.points }) }}</p>
          <RouterLink to="/children" class="inline-flex min-h-10 w-fit items-center rounded-xl bg-[#1e2a6b] px-4 text-sm font-semibold text-white shadow-md transition hover:brightness-125">{{ t('dashboard.parent.achievements') }}</RouterLink>
        </section>

        <DashPanel :title="t('dashboard.parent.recommended')" to="/library" :more="t('dashboard.parent.all')" class="lg:col-span-2">
          <DashEmpty v-if="!library.data.value?.items.length" icon="inbox" :text="t('dashboard.parent.noResource')" />
          <ul v-else class="divide-y divide-slate-100">
            <li v-for="item in library.data.value.items.slice(0, 3)" :key="item.id"><ResourceRow :item="item" /></li>
          </ul>
        </DashPanel>
      </div>
    </template>
  </StateBlock>
</template>
