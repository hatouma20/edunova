<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRouter } from 'vue-router'
import { api } from '../../api/client'
import type { AssessmentSummary, Booking, Progress, ResourceKind, ResourcePage, Rewards, Teacher } from '../../api/types'
import AppIcon, { type IconName } from '../../components/AppIcon.vue'
import ProgressBar from '../../components/ProgressBar.vue'
import RingProgress from '../../components/charts/RingProgress.vue'
import StateBlock from '../../components/StateBlock.vue'
import UserAvatar from '../../components/UserAvatar.vue'
import { useFormat, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import { useCatalog } from '../../stores/catalog'
import LevelPicker from '../resources/LevelPicker.vue'
import ResourceRow from '../resources/ResourceRow.vue'
import DashEmpty from './DashEmpty.vue'
import DashHero from './DashHero.vue'
import DashPanel from './DashPanel.vue'
import DateBadge from './DateBadge.vue'

const HERO = '/dash/student-hero.jpg'
const { t } = useI18n()
const auth = useAuthStore()
const router = useRouter()
const { date, price } = useFormat()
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
const universes: { key: string; icon: IconName; tone: string; to?: string }[] = [
  { key: 'games', icon: 'trophy', tone: 'from-violet-700 to-fuchsia-500', to: '/games' },
  { key: 'coding', icon: 'code', tone: 'from-emerald-700 to-teal-400', to: '/courses?subject=computing' },
  { key: 'robotics', icon: 'cog', tone: 'from-amber-600 to-orange-400' },
  { key: 'web', icon: 'globe', tone: 'from-sky-700 to-cyan-400' },
  { key: 'ai', icon: 'flask', tone: 'from-indigo-700 to-purple-500' },
]
</script>

<template>
  <DashHero :title="`${t('dashboard.hello', { name: firstName })} 👋`" :subtitle="t('dashboard.intro')">
    <template #art>
      <img :src="HERO" alt="" class="size-full object-cover object-[60%_center] [mask-image:linear-gradient(to_right,transparent,black_30%)] rtl:[mask-image:linear-gradient(to_left,transparent,black_30%)]" />
    </template>
    <div class="flex min-w-64 items-center gap-3 rounded-2xl bg-surface/90 p-3 shadow-sm ring-1 ring-white/70">
      <span class="grid size-11 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-brand-600 to-violet-600 text-white"><AppIcon name="trophy" class="size-6" /></span>
      <div class="min-w-0 flex-1">
        <p class="text-xs font-semibold text-slate-500">{{ t('dashboard.student.currentLevel') }}</p>
        <p v-if="auth.user?.level" class="truncate font-extrabold" dir="auto">{{ label('levels', auth.user.level) }}</p>
        <RouterLink v-else to="/account" class="block font-extrabold underline">{{ t('dashboard.student.pickLevel') }}</RouterLink>
        <div v-if="lessonsTotal" class="mt-1.5 flex items-center gap-2">
          <span class="h-2 flex-1 overflow-hidden rounded-full bg-slate-200" aria-hidden="true"><span class="block h-full rounded-full bg-emerald-500" :style="{ width: `${percent}%` }" /></span>
          <span class="text-xs font-bold" dir="ltr">{{ percent }}%</span>
        </div>
      </div>
    </div>
    <RouterLink :to="resumeTo" class="inline-flex min-h-12 items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-brand-600 to-violet-600 px-5 text-sm font-semibold text-white shadow-md transition hover:brightness-110">{{ t('dashboard.student.continuePath') }}<AppIcon name="arrow" class="size-4 rtl:-scale-x-100" /></RouterLink>
  </DashHero>

  <div class="mb-5 grid gap-5 lg:grid-cols-5">
    <DashPanel :title="t('dashboard.student.universes')" class="lg:col-span-3">
      <ul class="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5">
        <li v-for="item in universes" :key="item.key">
          <component :is="item.to ? RouterLink : 'div'" :to="item.to" class="relative flex h-full min-h-40 flex-col items-center justify-between gap-2 overflow-hidden rounded-2xl bg-gradient-to-b p-3 text-center text-white shadow-sm transition" :class="[item.tone, item.to ? 'hover:-translate-y-0.5 hover:shadow-lift' : 'opacity-80']" :aria-disabled="item.to ? undefined : 'true'">
            <AppIcon :name="item.icon" class="mt-1 size-9" />
            <span>
              <span class="block text-sm font-extrabold leading-tight">{{ t(`dashboard.student.${item.key}`) }}</span>
              <span class="block text-[11px] leading-tight text-white/85">{{ t(`dashboard.student.${item.key}Text`) }}</span>
            </span>
            <span class="rounded-full bg-white px-3 py-1 text-xs font-bold text-[#1e293b]">{{ item.to ? t('dashboard.student.open') : t('dashboard.student.soon') }}</span>
          </component>
        </li>
      </ul>
    </DashPanel>

    <DashPanel :title="t('dashboard.student.progress')" to="/my/courses" class="lg:col-span-2">
      <div class="flex flex-wrap items-center gap-6">
        <RingProgress :value="lessonsDone" :max="lessonsTotal" :label="t('dashboard.lessonsDone')" :size="124" />
        <dl class="flex flex-1 flex-col gap-3">
          <div class="flex items-center gap-3"><AppIcon name="trophy" class="size-6 text-amber-500" /><dd class="text-xl font-extrabold" dir="ltr">{{ earned }}</dd><dt class="muted">{{ t('dashboard.student.badges') }}</dt></div>
          <div class="flex items-center gap-3"><AppIcon name="star" class="size-6 text-amber-500" /><dd class="text-xl font-extrabold" dir="ltr">{{ points }}</dd><dt class="muted">{{ t('dashboard.points') }}</dt></div>
          <div class="flex items-center gap-3"><AppIcon name="exam" class="size-6 text-brand-600" /><dd class="text-xl font-extrabold" dir="ltr">{{ dueCount }}</dd><dt class="muted">{{ t('dashboard.todo') }}</dt></div>
        </dl>
      </div>
    </DashPanel>
  </div>

  <div class="mb-5 grid gap-5 lg:grid-cols-5">
    <DashPanel :title="t('dashboard.continue')" to="/my/courses" class="lg:col-span-3" flush>
      <StateBlock :loading="courses.loading.value" :error="courses.error.value">
        <DashEmpty v-if="!inProgress.length" icon="book" :text="t('dashboard.noCourses')">
          <RouterLink to="/courses" class="btn">{{ t('dashboard.chooseCourse') }}</RouterLink>
        </DashEmpty>
        <ul v-else class="divide-y divide-slate-100">
          <li v-for="item in inProgress" :key="item.course_id" class="flex flex-col gap-3 px-5 py-3 sm:flex-row sm:items-center">
            <span class="grid size-11 shrink-0 place-items-center rounded-xl" :class="finished(item) ? 'bg-emerald-100 text-emerald-700' : 'bg-brand-50 text-brand-700'"><AppIcon :name="finished(item) ? 'check' : 'book'" class="size-5" /></span>
            <div class="min-w-0 flex-1">
              <div class="flex items-center justify-between gap-2">
                <RouterLink :to="`/courses/${item.course_id}`" class="truncate font-bold text-slate-900 hover:text-brand-700 hover:underline" dir="auto">{{ item.title }}</RouterLink>
                <span v-if="finished(item)" class="pill pill-success">{{ t('dashboard.finished') }}</span>
              </div>
              <div class="mt-1.5"><ProgressBar :value="item.completed" :max="item.lessons" :label="item.title" /></div>
              <p class="muted mt-1">{{ t('courses.done', { completed: item.completed, lessons: item.lessons }) }}</p>
            </div>
            <RouterLink :to="`/courses/${item.course_id}`" class="btn-light shrink-0">{{ finished(item) ? t('dashboard.review') : item.completed ? t('dashboard.resume') : t('dashboard.start') }}</RouterLink>
          </li>
        </ul>
      </StateBlock>
    </DashPanel>

    <DashPanel :title="t('dashboard.finder.title')" to="/teachers" class="lg:col-span-2">
      <form class="grid gap-3 sm:grid-cols-2 lg:items-end" @submit.prevent="findTeachers">
        <label class="field">
          {{ t('teachers.level') }}
          <select v-model="finder.level" class="input">
            <option value="">{{ t('common.all') }}</option>
            <option v-for="item in catalog.data.levels" :key="item.code" :value="item.code">{{ text(item) }}</option>
          </select>
        </label>
        <label class="field">
          {{ t('teachers.subject') }}
          <select v-model="finder.subject" class="input">
            <option value="">{{ t('common.all') }}</option>
            <option v-for="item in catalog.data.subjects" :key="item.code" :value="item.code">{{ text(item) }}</option>
          </select>
        </label>
        <label class="field">
          {{ t('dashboard.finder.price') }}
          <input v-model="finder.max" type="number" min="0" step="1" class="input" />
        </label>
        <button class="btn">{{ t('common.search') }}</button>
      </form>
    </DashPanel>
  </div>

  <div class="mb-5 grid gap-5 lg:grid-cols-12">
    <DashPanel :title="t('dashboard.student.teachers')" to="/teachers" class="lg:col-span-5">
      <StateBlock :loading="teachers.loading.value && !teachers.data.value" :error="teachers.error.value" :empty="!teachers.data.value?.items.length" :empty-text="t('dashboard.student.teachersEmpty')">
        <ul class="grid grid-cols-2 gap-3 xl:grid-cols-4">
          <li v-for="teacher in teachers.data.value!.items" :key="teacher.id" class="flex flex-col items-center gap-1.5 rounded-2xl border border-slate-200 bg-surface p-3 text-center">
            <UserAvatar :name="teacher.full_name" :src="teacher.photo_url" :alt="teacher.full_name" />
            <p class="line-clamp-2 text-sm font-bold leading-tight" dir="auto">{{ teacher.full_name }}</p>
            <p class="muted" dir="auto">{{ teacher.subjects[0] ? label('subjects', teacher.subjects[0]) : '' }}</p>
            <p v-if="teacher.rating" class="text-xs"><span class="text-amber-500" aria-hidden="true">★</span> {{ teacher.rating }} <span class="muted">({{ t('dashboard.student.reviews', { count: teacher.review_count }) }})</span></p>
            <p class="text-xs font-semibold text-brand-700">{{ t('dashboard.student.perHour', { price: price(teacher.price_millimes) }) }}</p>
            <RouterLink :to="`/teachers/${teacher.id}`" class="mt-auto inline-flex min-h-8 items-center rounded-lg bg-brand-600 px-3 text-xs font-semibold text-white transition hover:bg-brand-700">{{ t('dashboard.student.viewProfile') }}</RouterLink>
          </li>
        </ul>
      </StateBlock>
    </DashPanel>

    <DashPanel :title="t('resources.dashTitle')" to="/library" class="lg:col-span-4">
      <LevelPicker v-if="!auth.user?.level" />
      <template v-else>
        <div class="mb-3 flex flex-wrap gap-1.5" role="tablist">
          <button v-for="tab in libraryTabs" :key="tab.value" type="button" role="tab" :aria-selected="libraryKind === tab.value" class="rounded-full px-3 py-1 text-xs font-semibold transition" :class="libraryKind === tab.value ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'" @click="libraryKind = tab.value">
            {{ tab.label }} <span dir="ltr">· {{ tab.count }}</span>
          </button>
        </div>
        <StateBlock :loading="library.loading.value && !library.data.value" :error="library.error.value" :empty="!library.data.value?.items.length" :empty-text="t('resources.dashNone')">
          <ul class="divide-y divide-slate-100">
            <li v-for="item in library.data.value!.items.slice(0, 4)" :key="item.id"><ResourceRow :item="item" /></li>
          </ul>
        </StateBlock>
      </template>
    </DashPanel>

    <DashPanel :title="t('dashboard.student.assessmentsTitle')" to="/my/assessments" class="lg:col-span-3" flush>
      <div class="flex gap-2 px-5 pb-3" role="tablist">
        <button v-for="kind in (['homework', 'exam'] as const)" :key="kind" type="button" role="tab" :aria-selected="assessmentKind === kind" class="rounded-full px-3 py-1 text-xs font-semibold transition" :class="assessmentKind === kind ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'" @click="assessmentKind = kind">
          {{ t(kind === 'homework' ? 'dashboard.student.tabHomework' : 'dashboard.student.tabExam') }}
        </button>
      </div>
      <StateBlock :loading="assessments.loading.value" :error="assessments.error.value">
        <DashEmpty v-if="!todo.length" icon="check" :text="t('dashboard.noTodo')" />
        <ul v-else class="divide-y divide-slate-100">
          <li v-for="item in todo" :key="item.id" class="flex items-center gap-3 px-5 py-3">
            <span class="grid size-9 shrink-0 place-items-center rounded-lg bg-amber-100 text-amber-700"><AppIcon name="exam" class="size-4" /></span>
            <div class="min-w-0 flex-1">
              <RouterLink :to="`/assessments/${item.id}`" class="block truncate text-sm font-semibold hover:text-brand-700 hover:underline" dir="auto">{{ item.title }}</RouterLink>
              <p class="muted truncate">{{ t('assessments.dueAt', { date: date(item.due_at) }) }}</p>
            </div>
            <RouterLink :to="`/assessments/${item.id}`" class="inline-flex min-h-8 shrink-0 items-center rounded-lg bg-brand-600 px-3 text-xs font-semibold text-white transition hover:bg-brand-700">{{ t('dashboard.student.openIt') }}</RouterLink>
          </li>
        </ul>
      </StateBlock>
    </DashPanel>
  </div>

  <div class="grid gap-5 lg:grid-cols-12">
    <DashPanel :title="t('dashboard.student.meetings')" to="/bookings" class="lg:col-span-4" flush>
      <StateBlock :loading="bookings.loading.value" :error="bookings.error.value">
        <div v-if="nextSession" class="flex items-center gap-3 px-5 py-3">
          <DateBadge :iso="nextSession.starts_at" />
          <div class="min-w-0 flex-1">
            <p class="truncate font-semibold" dir="auto">{{ nextSession.teacher_name }}</p>
            <p class="muted">{{ date(nextSession.starts_at) }}</p>
          </div>
          <span class="pill" :class="nextSession.status === 'confirmed' ? 'pill-success' : 'pill-warn'">{{ t(`bookings.${nextSession.status}`) }}</span>
        </div>
        <DashEmpty v-else icon="calendar" :text="t('dashboard.noSession')">
          <RouterLink to="/teachers" class="btn-light">{{ t('dashboard.findTeacher') }}</RouterLink>
        </DashEmpty>
      </StateBlock>
    </DashPanel>

    <section class="relative isolate flex items-center gap-5 overflow-hidden rounded-3xl bg-gradient-to-r from-[#4338ca] via-[#6d28d9] to-[#9333ea] p-6 text-white shadow-card lg:col-span-8" aria-labelledby="rewards-title">
      <span class="shrink-0 text-6xl" aria-hidden="true">🏆</span>
      <div class="min-w-0 flex-1">
        <h2 id="rewards-title" class="text-lg font-extrabold">{{ t('dashboard.student.rewards') }}</h2>
        <template v-if="nextBadge">
          <p class="mt-1 text-sm font-semibold text-white/90">{{ t('dashboard.student.rewardsNext', { name: t(`rewards.badges.${nextBadge.code}`) }) }}</p>
          <div class="mt-3 max-w-md"><ProgressBar :value="nextBadge.value" :max="nextBadge.target" :label="t(`rewards.badges.${nextBadge.code}`)" /></div>
          <p class="mt-1 text-xs text-white/80" dir="ltr">{{ t('rewards.progress', { value: nextBadge.value, target: nextBadge.target }) }}</p>
        </template>
        <p v-else class="mt-1 text-sm text-white/90">{{ earned ? t('dashboard.student.rewardsAll') : t('dashboard.student.rewardsNone') }}</p>
        <RouterLink to="/my/courses" class="mt-3 inline-flex min-h-9 items-center gap-2 rounded-xl bg-amber-300 px-4 text-sm font-bold text-[#312e81] transition hover:bg-amber-200">{{ t('dashboard.student.rewardsAll') }}<AppIcon name="arrow" class="size-4 rtl:-scale-x-100" /></RouterLink>
      </div>
    </section>
  </div>
</template>
