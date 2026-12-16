<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRouter } from 'vue-router'
import { api } from '../../api/client'
import type { AssessmentSummary, Booking, Progress, ResourceKind, ResourcePage, Rewards, Teacher } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import ProgressBar from '../../components/ProgressBar.vue'
import RingProgress from '../../components/charts/RingProgress.vue'
import { formatKilobytes } from '../../lib/format'
import { thumbOf } from '../../lib/subjectThumb'
import StateBlock from '../../components/StateBlock.vue'
import UserAvatar from '../../components/UserAvatar.vue'
import { useFormat, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import { useCatalog } from '../../stores/catalog'
import LevelPicker from '../resources/LevelPicker.vue'
import DashEmpty from './DashEmpty.vue'
import DashPanel from './DashPanel.vue'

const HERO = '/dash/student-hero.jpg'
const { t, locale } = useI18n()
const auth = useAuthStore()
const router = useRouter()
const { date } = useFormat()
const { store: catalog, text, label } = useCatalog()

const courses = useLoad(() => api<Progress[]>('GET', '/my/courses'))
const rewards = useLoad(() => api<Rewards[]>('GET', '/my/rewards'))
const assessments = useLoad(() => api<AssessmentSummary[]>('GET', '/my/assessments'))
const bookings = useLoad(() => api<Booking[]>('GET', '/bookings'))
/** Les enseignants du niveau de l'élève (tous niveaux tant qu'il n'a pas choisi sa classe). */
const teachers = useLoad(() => api<{ items: Teacher[] }>('GET', `/teachers?page_size=4${auth.user?.level ? `&level=${auth.user.level}` : ''}`))
/** Bibliothèque : le serveur impose la classe de l'élève ; l'onglet choisit le type. */
const libraryKind = ref<ResourceKind | ''>('')
const library = useLoad(() => api<ResourcePage>('GET', `/resources?page_size=4${libraryKind.value ? `&kind=${libraryKind.value}` : ''}`))
watch(libraryKind, () => library.reload())
const libraryTabs = computed(() => {
  const counts = library.data.value?.counts
  return [
    { value: '' as const, label: t('resources.tabAll'), count: counts ? counts.document + counts.book + counts.video : 0 },
    { value: 'document' as const, label: t('resources.tabDocument'), count: counts?.document ?? 0 },
    { value: 'book' as const, label: t('resources.tabBook'), count: counts?.book ?? 0 },
    { value: 'video' as const, label: t('resources.tabVideo'), count: counts?.video ?? 0 },
  ]
})

/** Le cours à reprendre en premier : celui qui n'est pas terminé. */
const current = computed(() => inProgress.value.find((item) => !finished(item)) ?? inProgress.value[0])
const firstName = computed(() => auth.user?.full_name.split(/\s+/)[0] ?? '')
const finished = (item: Progress) => item.lessons > 0 && item.completed >= item.lessons
/** Les cours en cours d'abord : on reprend là où l'on s'est arrêté. */
const inProgress = computed(() =>
  [...(courses.data.value ?? [])].sort((a, b) => Number(finished(a)) - Number(finished(b))).slice(0, 4),
)
const lessonsDone = computed(() => (courses.data.value ?? []).reduce((sum, item) => sum + item.completed, 0))
const lessonsTotal = computed(() => (courses.data.value ?? []).reduce((sum, item) => sum + item.lessons, 0))
const percent = computed(() => (lessonsTotal.value ? Math.round((lessonsDone.value / lessonsTotal.value) * 100) : 0))
const resumeTo = computed(() => {
  const next = inProgress.value.find((item) => !finished(item)) ?? inProgress.value[0]
  return next ? `/courses/${next.course_id}` : '/courses'
})

const pending = computed(() =>
  (assessments.data.value ?? [])
    .filter((item) => item.status === 'todo' || item.status === 'in_progress')
    .sort((a, b) => a.due_at.localeCompare(b.due_at)),
)
const dueCount = computed(() => pending.value.length)
const assessmentKind = ref<'homework' | 'exam'>('homework')
const todo = computed(() => pending.value.filter((item) => item.kind === assessmentKind.value).slice(0, 3))

const nextSession = computed(() =>
  (bookings.data.value ?? [])
    .filter((item) => item.status !== 'cancelled' && new Date(item.starts_at) > new Date())
    .sort((a, b) => a.starts_at.localeCompare(b.starts_at))[0],
)
const reward = computed(() => rewards.data.value?.[0])
const points = computed(() => reward.value?.points ?? 0)
const earned = computed(() => (reward.value?.badges ?? []).filter((badge) => badge.value >= badge.target).length)
/** Le badge le plus avancé qui n'est pas encore gagné. */
const nextBadge = computed(() =>
  [...(reward.value?.badges ?? [])]
    .filter((badge) => badge.value < badge.target)
    .sort((a, b) => b.value / b.target - a.value / a.target)[0],
)

const finder = reactive({ level: auth.user?.level ?? '', subject: '', max: '' })
/** La recherche d'enseignants reprend les filtres choisis ici. */
function findTeachers() {
  const query = Object.fromEntries(Object.entries(finder).filter(([, value]) => value))
  void router.push({ path: '/teachers', query })
}

/** Univers à explorer : ceux qui existent déjà ouvrent une page, les autres sont annoncés « bientôt ». */
const universes: { key: string; art: string; tone: string; to?: string }[] = [
  { key: 'games', art: '/dash/universe-1.jpg', tone: 'from-[#a16afc] to-[#4d2fb8]', to: '/games' },
  { key: 'coding', art: '/dash/universe-2.jpg', tone: 'from-[#22d88f] to-[#0f6d5a]', to: '/courses?subject=computer_science' },
  { key: 'robotics', art: '/dash/universe-3.jpg', tone: 'from-[#ffa726] to-[#d4561a]' },
  { key: 'web', art: '/dash/universe-4.jpg', tone: 'from-[#4daffd] to-[#1f58dc]' },
  { key: 'ai', art: '/dash/universe-5.jpg', tone: 'from-[#8e98fb] to-[#3d58de]' },
]
const KIND_TONES: Record<string, string> = { document: 'bg-rose-100 text-rose-700', book: 'bg-sky-100 text-sky-700', video: 'bg-violet-100 text-violet-700' }
const ROBOT = '/dash/tutor-art.jpg'
const TROPHY = '/dash/trophy.jpg'
const MEDAL = '/dash/medal.jpg'
const hours = (iso: string) => new Intl.DateTimeFormat(locale.value, { hour: '2-digit', minute: '2-digit' }).format(new Date(iso))
const dayOf = (iso: string) => new Intl.DateTimeFormat(locale.value, { day: 'numeric' }).format(new Date(iso))
const monthOf = (iso: string) => new Intl.DateTimeFormat(locale.value, { month: 'short' }).format(new Date(iso))
</script>

<template>
  <div class="mb-4 grid gap-4 pt-[4.7rem] lg:grid-cols-[1110fr_320fr]">
    <section class="relative isolate min-h-[13.2rem] rounded-3xl bg-[linear-gradient(90deg,#03226f_0%,#0a3aa8_30%,#4496fe_47%,#bcd3fb_75%,#d7e2fc_100%)] p-6 text-white shadow-card sm:px-7" aria-labelledby="student-hello">
      <img :src="HERO" alt="" class="pointer-events-none absolute bottom-0 end-0 -z-10 hidden h-[17.3rem] w-auto max-w-none rounded-ee-3xl md:block [mask-image:linear-gradient(to_right,transparent,black_22%)] rtl:[mask-image:linear-gradient(to_left,transparent,black_22%)]" />
      <h1 id="student-hello" class="text-[clamp(1.8rem,2.4vw,2.4rem)] font-extrabold leading-tight tracking-tight">{{ `${t('dashboard.helloPlain', { name: firstName })} 👋` }}</h1>
      <p class="mt-0.5 text-[1.15rem] font-semibold">{{ t('dashboard.student.lead') }}</p>
      <div class="mt-4 flex flex-wrap items-center gap-4">
        <div class="flex min-w-[17.8rem] items-center gap-3 rounded-2xl bg-[#e9f0ff]/95 p-3 text-[#0b1b4d] shadow-md ring-1 ring-white/70">
          <span class="grid size-12 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-[#6d5cf6] to-[#3f2fd0] text-white"><AppIcon name="shield" class="size-7" /></span>
          <div class="min-w-0 flex-1">
            <p class="text-sm font-semibold text-[#475569]">{{ t('dashboard.student.currentLevel') }}</p>
            <p v-if="auth.user?.level" class="truncate text-base font-extrabold leading-tight" dir="auto">{{ label('levels', auth.user.level) }}</p>
            <RouterLink v-else to="/account" class="block text-base font-extrabold underline">{{ t('dashboard.student.pickLevel') }}</RouterLink>
            <div v-if="lessonsTotal" class="mt-1.5 flex items-center gap-2">
              <span class="h-2 flex-1 overflow-hidden rounded-full bg-white" aria-hidden="true"><span class="block h-full rounded-full bg-emerald-500" :style="{ width: `${percent}%` }" /></span>
              <span class="text-xs font-bold" dir="ltr">{{ percent }}%</span>
            </div>
          </div>
        </div>
        <RouterLink :to="resumeTo" class="inline-flex min-h-12 items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-[#2b5be6] to-[#3b3fe0] px-5 text-sm font-semibold text-white shadow-md ring-1 ring-white/30 transition hover:brightness-110">{{ t('dashboard.student.continuePath') }}<AppIcon name="arrow" class="size-4 rtl:-scale-x-100" /></RouterLink>
      </div>
    </section>

    <section class="relative isolate flex min-h-[13.2rem] flex-col justify-center gap-2 overflow-hidden rounded-3xl bg-gradient-to-br from-[#2c64ec] to-[#1634b8] p-5 text-white shadow-card" aria-labelledby="help-title">
      <img :src="ROBOT" alt="" class="pointer-events-none absolute bottom-0 end-0 -z-10 hidden h-[92%] w-auto max-w-none [mask-image:linear-gradient(to_right,transparent,black_35%)] sm:block rtl:[mask-image:linear-gradient(to_left,transparent,black_35%)]" />
      <h2 id="help-title" class="max-w-[9.5rem] text-lg font-extrabold leading-tight">{{ t('dashboard.student.helpTitle') }} ✨</h2>
      <p class="max-w-[9rem] text-[0.82rem] font-medium text-white/95">{{ t('dashboard.student.helpText') }}</p>
      <RouterLink to="/teachers" class="inline-flex min-h-10 w-fit items-center gap-2 rounded-xl bg-white px-4 text-sm font-semibold text-[#1d3fc7] shadow-md transition hover:bg-white/90">{{ t('dashboard.student.helpCta') }}<AppIcon name="arrow" class="size-4 rtl:-scale-x-100" /></RouterLink>
    </section>
  </div>

  <div class="mb-4 grid gap-4 lg:grid-cols-[406fr_692fr_318fr]">
    <DashPanel :title="t('dashboard.student.liveTitle')" icon="play">
      <template #aside><span class="pill bg-rose-500 text-white">{{ t('dashboard.student.inProgress') }}</span></template>
      <StateBlock :loading="courses.loading.value" :error="courses.error.value">
        <DashEmpty v-if="!current" icon="book" :text="t('dashboard.noCourses')">
          <RouterLink to="/courses" class="btn">{{ t('dashboard.chooseCourse') }}</RouterLink>
        </DashEmpty>
        <div v-else class="flex gap-4">
          <img :src="thumbOf(current.subject)" alt="" class="hidden h-[7.6rem] w-[10.4rem] shrink-0 rounded-xl object-cover shadow-md sm:block" />
          <div class="flex min-w-0 flex-1 flex-col gap-1">
            <RouterLink :to="`/courses/${current.course_id}`" class="line-clamp-2 text-lg font-extrabold leading-tight hover:text-brand-700 hover:underline" dir="auto">{{ current.title }}</RouterLink>
            <p class="muted" dir="auto">{{ label('subjects', current.subject) }}</p>
            <div class="mt-1"><ProgressBar :value="current.completed" :max="current.lessons" :label="current.title" /></div>
            <p class="muted">{{ t('courses.done', { completed: current.completed, lessons: current.lessons }) }}</p>
            <RouterLink :to="`/courses/${current.course_id}`" class="mt-auto inline-flex min-h-10 items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-[#2b5be6] to-[#3b3fe0] px-4 text-sm font-semibold text-white shadow-md transition hover:brightness-110">{{ t('dashboard.student.resumeCourse') }}<AppIcon name="arrow" class="size-4 rtl:-scale-x-100" /></RouterLink>
          </div>
        </div>
      </StateBlock>
    </DashPanel>

    <DashPanel :title="t('dashboard.student.universes')" icon="gamepad" to="/games" :more="t('dashboard.seeAll')">
      <ul class="grid grid-cols-2 gap-2.5 sm:grid-cols-3 xl:grid-cols-5">
        <li v-for="item in universes" :key="item.key">
          <component :is="item.to ? RouterLink : 'div'" :to="item.to" class="relative flex h-full min-h-[10.6rem] flex-col items-center justify-between gap-1 overflow-hidden rounded-2xl bg-gradient-to-b p-2 pb-2.5 text-center text-white shadow-md ring-1 ring-white/30 transition" :class="[item.tone, item.to ? 'hover:-translate-y-0.5 hover:shadow-lift' : '']" :aria-disabled="item.to ? undefined : 'true'">
            <img :src="item.art" alt="" class="h-[3.6rem] w-auto [mask-image:radial-gradient(closest-side,black_72%,transparent)]" />
            <span>
              <span class="block text-[0.82rem] font-extrabold leading-tight">{{ t(`dashboard.student.${item.key}`) }}</span>
              <span class="mt-0.5 block text-[0.66rem] leading-tight text-white/90">{{ t(`dashboard.student.${item.key}Text`) }}</span>
            </span>
            <span class="w-full rounded-full bg-white/90 px-2 py-1 text-[0.72rem] font-bold text-[#1e293b]">{{ item.to ? t('dashboard.student.open') : t('dashboard.student.soon') }}</span>
          </component>
        </li>
      </ul>
    </DashPanel>

    <DashPanel :title="t('dashboard.student.progress')" icon="trend">
      <div class="flex items-center gap-4">
        <div class="flex flex-col items-center gap-1">
          <RingProgress :value="lessonsDone" :max="lessonsTotal" :label="t('dashboard.lessonsDone')" :size="112" />
          <span class="text-xs font-semibold text-slate-600">{{ t('dashboard.student.overall') }}</span>
        </div>
        <dl class="flex flex-1 flex-col gap-2.5">
          <div class="flex items-center gap-2.5"><AppIcon name="trophy" class="size-7 text-amber-500" /><dd class="text-xl font-extrabold leading-none" dir="ltr">{{ earned }}</dd><dt class="muted">{{ t('dashboard.student.badges') }}</dt></div>
          <div class="flex items-center gap-2.5"><AppIcon name="star" class="size-7 text-amber-500" /><dd class="text-xl font-extrabold leading-none" dir="ltr">{{ points }}</dd><dt class="muted">{{ t('dashboard.points') }}</dt></div>
          <div class="flex items-center gap-2.5"><AppIcon name="exam" class="size-7 text-brand-600" /><dd class="text-xl font-extrabold leading-none" dir="ltr">{{ dueCount }}</dd><dt class="muted">{{ t('dashboard.todo') }}</dt></div>
        </dl>
      </div>
    </DashPanel>
  </div>

  <div class="mb-4 grid gap-4 lg:grid-cols-[630fr_378fr_408fr]">
    <DashPanel :title="t('dashboard.student.teachers')" icon="family" to="/teachers">
      <StateBlock :loading="teachers.loading.value && !teachers.data.value" :error="teachers.error.value" :empty="!teachers.data.value?.items.length" :empty-text="t('dashboard.student.teachersEmpty')">
        <ul class="grid grid-cols-2 gap-3 xl:grid-cols-4">
          <li v-for="teacher in teachers.data.value!.items" :key="teacher.id" class="flex flex-col items-center gap-1 rounded-2xl bg-white p-2.5 text-center shadow-md ring-1 ring-slate-100">
            <UserAvatar :name="teacher.full_name" :src="teacher.photo_url" :alt="teacher.full_name" size="xl" />
            <p class="line-clamp-2 min-h-[2.2em] text-[0.8rem] font-bold leading-tight" dir="auto">{{ teacher.full_name }}</p>
            <p class="muted truncate" dir="auto">{{ teacher.subjects[0] ? label('subjects', teacher.subjects[0]) : '' }}</p>
            <p v-if="teacher.rating" class="text-xs font-semibold"><span class="text-amber-500" aria-hidden="true">★</span> {{ teacher.rating }} <span class="muted">({{ t('dashboard.student.reviews', { count: teacher.review_count }) }})</span></p>
            <RouterLink :to="`/teachers/${teacher.id}`" class="mt-auto inline-flex min-h-8 items-center rounded-full bg-gradient-to-r from-[#2b5be6] to-[#4a3fe0] px-4 text-xs font-semibold text-white transition hover:brightness-110">{{ t('dashboard.student.viewProfile') }}</RouterLink>
          </li>
        </ul>
      </StateBlock>
    </DashPanel>

    <DashPanel :title="t('resources.dashTitle')" icon="book" to="/library">
      <LevelPicker v-if="!auth.user?.level" />
      <template v-else>
        <div class="mb-2 flex flex-wrap gap-1.5" role="tablist">
          <button v-for="tab in libraryTabs" :key="tab.value" type="button" role="tab" :aria-selected="libraryKind === tab.value" class="rounded-full px-3 py-1 text-xs font-semibold transition" :class="libraryKind === tab.value ? 'bg-gradient-to-r from-[#2b5be6] to-[#4a3fe0] text-white' : 'bg-[#eef2ff] text-slate-700 hover:bg-[#e2e8ff]'" @click="libraryKind = tab.value">
            {{ tab.label }} <span dir="ltr">· {{ tab.count }}</span>
          </button>
        </div>
        <StateBlock :loading="library.loading.value && !library.data.value" :error="library.error.value" :empty="!library.data.value?.items.length" :empty-text="t('resources.dashNone')">
          <ul class="divide-y divide-slate-100">
            <li v-for="item in library.data.value!.items.slice(0, 4)" :key="item.id" class="flex items-center gap-2.5 py-1.5">
              <span class="grid size-9 shrink-0 place-items-center rounded-lg" :class="KIND_TONES[item.kind]" aria-hidden="true"><AppIcon :name="item.kind === 'video' ? 'play' : 'book'" class="size-5" /></span>
              <div class="min-w-0 flex-1">
                <p class="truncate text-[0.8rem] font-bold" dir="auto">{{ item.title }}</p>
                <p class="muted truncate text-[0.7rem]">{{ t(`resources.kind${item.kind === 'video' ? 'Video' : item.kind === 'book' ? 'Book' : 'Document'}`) }}<template v-if="item.size"> · {{ formatKilobytes(item.size, locale) }}</template></p>
              </div>
              <a v-if="item.kind === 'video'" :href="item.url!" target="_blank" rel="noopener noreferrer" class="shrink-0 rounded-lg bg-[#e6edff] px-3 py-1.5 text-xs font-bold text-[#2b4fd1] transition hover:bg-[#d6e0ff]">{{ t('resources.watch') }}</a>
              <a v-else :href="`/api/v1/resources/${item.id}/file`" class="shrink-0 rounded-lg bg-[#e6edff] px-3 py-1.5 text-xs font-bold text-[#2b4fd1] transition hover:bg-[#d6e0ff]">{{ t('dashboard.student.download') }}</a>
            </li>
          </ul>
        </StateBlock>
      </template>
    </DashPanel>

    <DashPanel :title="t('dashboard.student.assessmentsTitle')" icon="exam" to="/my/assessments">
      <div class="mb-2 flex gap-2" role="tablist">
        <button v-for="kind in (['homework', 'exam'] as const)" :key="kind" type="button" role="tab" :aria-selected="assessmentKind === kind" class="rounded-full px-3 py-1 text-xs font-semibold transition" :class="assessmentKind === kind ? 'bg-gradient-to-r from-[#2b5be6] to-[#4a3fe0] text-white' : 'bg-[#eef2ff] text-slate-700 hover:bg-[#e2e8ff]'" @click="assessmentKind = kind">
          {{ t(kind === 'homework' ? 'dashboard.student.tabHomework' : 'dashboard.student.tabExam') }}
        </button>
      </div>
      <StateBlock :loading="assessments.loading.value" :error="assessments.error.value">
        <DashEmpty v-if="!todo.length" icon="check" :text="t('dashboard.noTodo')" />
        <ul v-else class="divide-y divide-slate-100">
          <li v-for="item in todo" :key="item.id" class="flex items-center gap-2.5 py-1.5">
            <span class="grid size-9 shrink-0 place-items-center rounded-lg bg-amber-100 text-amber-700" aria-hidden="true"><AppIcon name="exam" class="size-5" /></span>
            <div class="min-w-0 flex-1">
              <RouterLink :to="`/assessments/${item.id}`" class="block truncate text-[0.8rem] font-bold hover:text-brand-700 hover:underline" dir="auto">{{ item.title }}</RouterLink>
              <p class="muted truncate text-[0.7rem]">{{ t('assessments.dueAt', { date: date(item.due_at) }) }}</p>
            </div>
            <RouterLink :to="`/assessments/${item.id}`" class="inline-flex min-h-8 shrink-0 items-center gap-1 rounded-full bg-gradient-to-r from-[#2b5be6] to-[#4a3fe0] px-3 text-xs font-semibold text-white transition hover:brightness-110">{{ t('dashboard.student.openIt') }}<AppIcon name="arrow" class="size-3.5 rtl:-scale-x-100" /></RouterLink>
          </li>
        </ul>
      </StateBlock>
    </DashPanel>
  </div>

  <div class="grid gap-4 lg:grid-cols-[444fr_500fr_474fr]">
    <DashPanel :title="t('dashboard.student.meetings')" icon="calendar" to="/bookings">
      <StateBlock :loading="bookings.loading.value" :error="bookings.error.value">
        <div v-if="nextSession" class="flex items-center gap-3">
          <span class="grid size-16 shrink-0 place-content-center rounded-xl bg-[#eef2ff] text-center text-[#1d3fc7] ring-1 ring-[#dbe3ff]" aria-hidden="true">
            <span class="text-2xl font-extrabold leading-none" dir="ltr">{{ dayOf(nextSession.starts_at) }}</span>
            <span class="text-xs font-bold capitalize">{{ monthOf(nextSession.starts_at) }}</span>
          </span>
          <div class="min-w-0 flex-1">
            <p class="truncate text-sm font-bold" dir="auto">{{ t('dashboard.student.sessionWith', { name: nextSession.teacher_name }) }}</p>
            <p class="muted flex items-center gap-1.5" dir="ltr"><AppIcon name="clock" class="size-3.5" />{{ hours(nextSession.starts_at) }} – {{ hours(nextSession.ends_at) }}</p>
            <span class="pill mt-1" :class="nextSession.status === 'confirmed' ? 'pill-success' : 'pill-warn'">{{ t(`bookings.${nextSession.status}`) }}</span>
          </div>
          <RouterLink to="/bookings" class="inline-flex min-h-10 shrink-0 items-center gap-2 rounded-xl bg-gradient-to-r from-[#2b5be6] to-[#3b3fe0] px-4 text-sm font-semibold text-white shadow-md transition hover:brightness-110">{{ t('dashboard.student.viewSession') }}<AppIcon name="arrow" class="size-4 rtl:-scale-x-100" /></RouterLink>
        </div>
        <DashEmpty v-else icon="calendar" :text="t('dashboard.noSession')">
          <RouterLink to="/teachers" class="btn-light">{{ t('dashboard.findTeacher') }}</RouterLink>
        </DashEmpty>
      </StateBlock>
    </DashPanel>

    <section class="relative isolate flex items-center gap-4 overflow-hidden rounded-3xl bg-gradient-to-r from-[#6d7cf9] via-[#4b2fc2] to-[#371c9f] p-5 text-white shadow-card" aria-labelledby="rewards-title">
      <img :src="TROPHY" alt="" class="h-24 w-auto shrink-0 [mask-image:radial-gradient(closest-side,black_75%,transparent)]" />
      <div class="min-w-0 flex-1">
        <h2 id="rewards-title" class="text-base font-extrabold">{{ t('dashboard.student.rewards') }}</h2>
        <template v-if="nextBadge">
          <p class="mt-0.5 text-sm font-semibold text-white/95">{{ earned ? t('dashboard.student.rewardsEarned', { count: earned }) : t('dashboard.student.rewardsNext', { name: t(`rewards.badges.${nextBadge.code}`) }) }}</p>
          <div class="mt-2 max-w-xs"><ProgressBar :value="nextBadge.value" :max="nextBadge.target" :label="t(`rewards.badges.${nextBadge.code}`)" /></div>
          <p class="mt-1 text-xs text-white/85" dir="ltr">{{ t('rewards.progress', { value: nextBadge.value, target: nextBadge.target }) }}</p>
        </template>
        <p v-else class="mt-0.5 text-sm text-white/90">{{ earned ? t('dashboard.student.rewardsEarned', { count: earned }) : t('dashboard.student.rewardsNone') }}</p>
        <RouterLink to="/my/courses" class="mt-2 inline-flex min-h-9 items-center gap-2 rounded-xl bg-amber-300 px-4 text-sm font-bold text-[#312e81] shadow-md transition hover:bg-amber-200">{{ t('dashboard.student.rewardsCta') }}<AppIcon name="arrow" class="size-4 rtl:-scale-x-100" /></RouterLink>
      </div>
      <img :src="MEDAL" alt="" class="hidden h-20 w-auto shrink-0 [mask-image:radial-gradient(closest-side,black_75%,transparent)] sm:block" />
    </section>

    <DashPanel :title="t('dashboard.finder.title')" icon="search" to="/teachers">
      <form class="grid grid-cols-2 items-end gap-2" @submit.prevent="findTeachers">
        <label class="field text-xs">
          {{ t('teachers.level') }}
          <select v-model="finder.level" class="input">
            <option value="">{{ t('common.all') }}</option>
            <option v-for="item in catalog.data.levels" :key="item.code" :value="item.code">{{ text(item) }}</option>
          </select>
        </label>
        <label class="field text-xs">
          {{ t('teachers.subject') }}
          <select v-model="finder.subject" class="input">
            <option value="">{{ t('common.all') }}</option>
            <option v-for="item in catalog.data.subjects" :key="item.code" :value="item.code">{{ text(item) }}</option>
          </select>
        </label>
        <label class="field text-xs">
          {{ t('dashboard.finder.price') }}
          <input v-model="finder.max" type="number" min="0" step="1" class="input" />
        </label>
        <button class="btn">{{ t('common.search') }}</button>
      </form>
    </DashPanel>
  </div>
</template>
