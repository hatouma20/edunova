<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { Course, Teacher } from '../../api/types'
import AppIcon, { type IconName } from '../../components/AppIcon.vue'
import RingProgress from '../../components/charts/RingProgress.vue'
import UserAvatar from '../../components/UserAvatar.vue'
import { useLoad } from '../../lib/use'
import { subjectStyle } from '../../lib/subjects'
import { homeOf, useAuthStore } from '../../stores/auth'
import { useCatalog } from '../../stores/catalog'
import { CYCLES } from '../levels/levels'

const { t } = useI18n()
const auth = useAuthStore()
const { label } = useCatalog()
const space = computed(() => (auth.user ? homeOf[auth.user.role] : null))

/** Une couleur par fonctionnalité ; les deux premières, plus larges, portent le produit. */
const features: readonly (readonly [IconName, string, string])[] = [
  ['book', 'courses', 'bg-brand-50 text-brand-700'],
  ['exam', 'exams', 'bg-amber-100 text-amber-700'],
  ['teacher', 'teachers', 'bg-emerald-100 text-emerald-700'],
  ['family', 'parents', 'bg-sky-100 text-sky-800'],
  ['star', 'games', 'bg-violet-100 text-violet-800'],
  ['inbox', 'library', 'bg-rose-100 text-rose-800'],
]

/** Univers à explorer : ceux qui existent ouvrent une page, les autres sont annoncés « bientôt ». */
const universes: { key: string; icon: IconName; tone: string; to?: string }[] = [
  { key: 'games', icon: 'trophy', tone: 'from-brand-600 to-sky-400', to: '/games' },
  { key: 'coding', icon: 'code', tone: 'from-violet-700 to-fuchsia-500', to: '/courses?subject=computing' },
  { key: 'robotics', icon: 'cog', tone: 'from-emerald-700 to-teal-400' },
  { key: 'web', icon: 'globe', tone: 'from-amber-500 to-orange-400' },
  { key: 'ai', icon: 'flask', tone: 'from-indigo-700 to-purple-500' },
]

/** Cours publiés et enseignants validés : des données réelles, aucune section si le catalogue est vide. */
const courses = useLoad(() => api<Course[]>('GET', '/courses'))
const teachers = useLoad(() => api<{ items: Teacher[]; total: number }>('GET', '/teachers?page_size=12'))
const popular = computed(() => (courses.data.value ?? []).slice(0, 4))
const best = computed(() =>
  [...(teachers.data.value?.items ?? [])].sort((a, b) => (b.rating ?? 0) - (a.rating ?? 0) || b.review_count - a.review_count).slice(0, 3),
)
const stats = computed(() => {
  const count = courses.data.value?.length ?? 0
  return [
    { value: '7', key: 'statLevels' },
    { value: '3', key: 'statLangs' },
    { value: '/20', key: 'statGrades' },
    count ? { value: String(count), key: 'statCourses' } : { value: '✓', key: 'trust4' },
  ]
})

/** Année du concours et année du baccalauréat. */
const examYear = (code: string) => code === 'b9' || code === 's4'

function scrollTo(id: string) {
  document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' })
}
</script>

<template>
  <div class="flex flex-col gap-20 pb-8">
    <!-- Bandeau : la promesse à gauche, à droite un aperçu et les univers en tuiles flottantes. -->
    <section class="relative isolate overflow-hidden rounded-3xl bg-gradient-to-br from-brand-50 via-surface to-brand-50 px-6 py-12 shadow-card ring-1 ring-brand-100 sm:px-12 sm:py-16">
      <div aria-hidden="true" class="absolute -end-24 -top-32 -z-10 size-96 rounded-full bg-brand-400/20 blur-3xl" />
      <div aria-hidden="true" class="absolute -bottom-40 start-1/4 -z-10 size-96 rounded-full bg-violet-400/15 blur-3xl" />
      <div aria-hidden="true" class="absolute inset-0 -z-10 opacity-[0.12] [background-image:radial-gradient(var(--color-brand-600)_1px,transparent_1px)] [background-size:22px_22px]" />
      <div class="grid items-center gap-12 lg:grid-cols-[1.1fr_1fr]">
        <div>
          <p class="inline-flex items-center gap-2 rounded-full bg-brand-100 px-4 py-1.5 text-sm font-semibold text-brand-800">
            <span class="size-2 rounded-full bg-amber-500" aria-hidden="true" />{{ t('home.kicker') }}
          </p>
          <h1 class="mt-6 text-4xl font-extrabold leading-[1.1] tracking-tight sm:text-5xl lg:text-6xl">
            <span class="sr-only">EduNova : </span>{{ t('home.heroLine1') }}
            <span class="block bg-gradient-to-r from-brand-600 to-violet-600 bg-clip-text text-transparent">{{ t('home.heroLine2') }}</span>
          </h1>
          <p class="mt-6 max-w-xl text-lg leading-relaxed text-slate-600">{{ t('home.intro') }}</p>
          <div class="mt-9 flex flex-wrap gap-3">
            <RouterLink :to="space ?? '/register'" class="btn min-h-12 px-7">
              {{ space ? t('home.mySpace') : t('home.start') }}
              <span class="rtl:rotate-180"><AppIcon name="arrow" class="size-5" /></span>
            </RouterLink>
            <button type="button" class="btn-light min-h-12 cursor-pointer px-7" @click="scrollTo('levels')">{{ t('home.chooseLevel') }}</button>
          </div>
        </div>

        <!-- Aperçu illustratif : une question corrigée, l'avancement, des points et les univers flottants. -->
        <div aria-hidden="true" class="relative mx-auto hidden h-[26rem] w-full max-w-md lg:block">
          <div class="absolute start-6 top-10 w-[78%] -rotate-2 rounded-3xl bg-surface p-6 text-slate-900 shadow-2xl ring-1 ring-black/5">
            <p class="text-sm font-semibold text-brand-700">{{ t('home.sampleSubject') }}</p>
            <p class="mt-1 text-lg font-bold leading-snug">{{ t('home.sampleQuestion') }}</p>
            <p class="mt-4 rounded-xl border border-slate-200 px-4 py-2.5 text-start" dir="ltr">4 cm</p>
            <p class="mt-2 flex items-center justify-between rounded-xl border-2 border-emerald-500 bg-emerald-50 px-4 py-2.5 text-start font-semibold text-slate-900" dir="ltr">5 cm <AppIcon name="check" class="size-5 text-emerald-600" /></p>
            <p class="mt-2 rounded-xl border border-slate-200 px-4 py-2.5 text-start" dir="ltr">7 cm</p>
          </div>
          <div class="absolute bottom-0 start-0 flex items-center gap-4 rounded-2xl bg-surface p-4 text-slate-900 shadow-2xl ring-1 ring-black/5">
            <RingProgress :value="3" :max="4" :label="t('nav.myCourses')" :size="64" />
            <div>
              <p class="text-sm font-bold">{{ t('nav.myCourses') }}</p>
              <p class="text-xs text-slate-500" dir="ltr">3 / 4</p>
            </div>
          </div>
          <span class="absolute -top-2 start-0 flex items-center gap-1.5 rounded-full bg-amber-400 px-4 py-2 text-sm font-extrabold text-slate-900 shadow-xl"><AppIcon name="star" class="size-4" /><span dir="ltr">+10</span></span>
          <span class="absolute end-0 top-0 flex rotate-6 items-center gap-2 rounded-2xl bg-gradient-to-br from-brand-600 to-sky-400 px-4 py-3 text-sm font-bold text-white shadow-xl"><AppIcon name="trophy" class="size-5" />{{ t('dashboard.student.games') }}</span>
          <span class="absolute end-2 top-[30%] flex -rotate-3 items-center gap-2 rounded-2xl bg-gradient-to-br from-violet-700 to-fuchsia-500 px-4 py-3 text-sm font-bold text-white shadow-xl"><AppIcon name="code" class="size-5" />{{ t('dashboard.student.coding') }}</span>
          <span class="absolute bottom-[26%] end-0 flex rotate-3 items-center gap-2 rounded-2xl bg-gradient-to-br from-amber-500 to-orange-400 px-4 py-3 text-sm font-bold text-white shadow-xl"><AppIcon name="globe" class="size-5" />{{ t('dashboard.student.web') }}</span>
          <span class="absolute bottom-4 end-6 flex -rotate-6 items-center gap-2 rounded-2xl bg-gradient-to-br from-indigo-700 to-purple-500 px-4 py-3 text-sm font-bold text-white shadow-xl"><AppIcon name="flask" class="size-5" />{{ t('dashboard.student.ai') }}</span>
        </div>
      </div>
    </section>

    <!-- Univers : ceux qui existent ouvrent une page, les autres sont annoncés. -->
    <section class="-mt-10">
      <div class="grid gap-5 rounded-3xl border border-slate-200 bg-surface p-5 shadow-card lg:grid-cols-[14rem_1fr] lg:items-center">
        <div>
          <h2 class="text-xl font-extrabold">{{ t('home.universesTitle') }}</h2>
          <p class="mt-1 text-sm text-slate-600">{{ t('home.universesText') }}</p>
        </div>
        <ul class="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5">
          <li v-for="item in universes" :key="item.key">
            <component :is="item.to ? RouterLink : 'div'" :to="item.to" class="flex h-full min-h-36 flex-col items-center justify-between gap-2 rounded-2xl bg-gradient-to-br p-4 text-center text-white shadow-sm transition" :class="[item.tone, item.to ? 'hover:-translate-y-0.5 hover:shadow-lift' : 'opacity-85']" :aria-disabled="item.to ? undefined : 'true'">
              <AppIcon :name="item.icon" class="size-8" />
              <span class="block font-extrabold leading-tight">{{ t(`dashboard.student.${item.key}`) }}</span>
              <span class="rounded-full bg-white/25 px-3 py-1 text-xs font-bold">{{ item.to ? t('dashboard.student.open') : t('dashboard.student.soon') }}</span>
            </component>
          </li>
        </ul>
      </div>
    </section>

    <!-- Chiffres : des faits de la plateforme et le nombre réel de cours publiés. -->
    <section class="-mt-12 grid gap-4 lg:grid-cols-[3fr_2fr]">
      <ul class="grid grid-cols-2 gap-px overflow-hidden rounded-2xl border border-slate-200 bg-slate-200 shadow-card sm:grid-cols-4">
        <li v-for="item in stats" :key="item.key" class="flex flex-col justify-center bg-surface px-5 py-4">
          <span class="text-2xl font-extrabold text-brand-700" dir="ltr">{{ item.value }}</span>
          <span class="text-sm text-slate-600">{{ t(`home.${item.key}`) }}</span>
        </li>
      </ul>
      <RouterLink to="/games" class="flex items-center gap-4 rounded-2xl bg-gradient-to-r from-brand-700 to-violet-600 p-5 text-white shadow-card transition hover:shadow-lift">
        <span class="grid size-12 shrink-0 place-items-center rounded-xl bg-white/20"><AppIcon name="trophy" class="size-6" /></span>
        <span class="min-w-0">
          <span class="block font-extrabold">{{ t('home.funTitle') }}</span>
          <span class="block text-sm text-white/85">{{ t('home.funText') }}</span>
        </span>
      </RouterLink>
    </section>

    <!-- Cours et enseignants : affichés seulement quand il y en a. -->
    <section v-if="popular.length || best.length" class="grid gap-6 lg:grid-cols-5">
      <div v-if="popular.length" class="card lg:col-span-3">
        <div class="mb-4 flex items-center justify-between gap-3">
          <h2 class="text-lg font-extrabold">{{ t('home.popularTitle') }}</h2>
          <RouterLink to="/courses" class="text-sm font-semibold text-brand-700 hover:underline">{{ t('dashboard.seeAll') }}</RouterLink>
        </div>
        <ul class="grid gap-3 sm:grid-cols-2">
          <li v-for="course in popular" :key="course.id">
            <RouterLink :to="`/courses/${course.id}`" class="flex h-full gap-3 rounded-2xl border border-slate-200 p-3 transition hover:border-brand-600 hover:shadow-card">
              <span class="grid size-14 shrink-0 place-items-center rounded-xl" :class="subjectStyle(course.subject).tint"><AppIcon :name="subjectStyle(course.subject).icon" class="size-6" /></span>
              <span class="min-w-0">
                <span class="block truncate font-bold" dir="auto">{{ course.title }}</span>
                <span class="block truncate text-sm text-slate-600">{{ label('subjects', course.subject) }} · {{ label('levels', course.level) }}</span>
                <span class="block truncate text-xs text-slate-500" dir="auto">{{ course.teacher_name }} · {{ t('home.lessonsCount', { count: course.lessons.length }) }}</span>
              </span>
            </RouterLink>
          </li>
        </ul>
      </div>
      <div v-if="best.length" class="card" :class="popular.length ? 'lg:col-span-2' : 'lg:col-span-5'">
        <div class="mb-4 flex items-center justify-between gap-3">
          <h2 class="text-lg font-extrabold">{{ t('home.bestTitle') }}</h2>
          <RouterLink to="/teachers" class="text-sm font-semibold text-brand-700 hover:underline">{{ t('dashboard.seeAll') }}</RouterLink>
        </div>
        <ul class="flex flex-col gap-3">
          <li v-for="teacher in best" :key="teacher.id">
            <RouterLink :to="`/teachers/${teacher.id}`" class="flex items-center gap-3 rounded-2xl border border-slate-200 p-3 transition hover:border-brand-600 hover:shadow-card">
              <UserAvatar :name="teacher.full_name" :src="teacher.photo_url" />
              <span class="min-w-0 flex-1">
                <span class="block truncate font-bold" dir="auto">{{ teacher.full_name }}</span>
                <span class="block truncate text-sm text-slate-600" dir="auto">{{ teacher.subjects.map((code) => label('subjects', code)).join(' · ') }}</span>
              </span>
              <span v-if="teacher.rating !== null" class="pill pill-warn" dir="ltr">★ {{ teacher.rating }}</span>
            </RouterLink>
          </li>
        </ul>
      </div>
    </section>

    <section id="levels" class="scroll-mt-28">
      <h2 class="section-title">{{ t('home.levelsTitle') }}</h2>
      <p class="section-intro">{{ t('home.levelsIntro') }}</p>
      <div v-for="cycle in CYCLES" :key="cycle.key" class="mt-10">
        <h3 class="mb-4 flex items-center gap-3 text-sm font-bold uppercase tracking-wide text-slate-500">
          {{ t(`home.${cycle.key}`) }}<span class="h-px flex-1 bg-slate-200" aria-hidden="true" />
        </h3>
        <ul class="grid gap-4 sm:grid-cols-2" :class="cycle.key === 'college' ? 'lg:grid-cols-3' : 'lg:grid-cols-4'">
          <li v-for="code in cycle.levels" :key="code">
            <RouterLink :to="`/levels/${code}`" class="card card-link group flex h-full flex-col gap-3 hover:border-brand-600">
              <span class="grid h-14 min-w-14 place-items-center self-start rounded-2xl px-3 text-xl font-extrabold text-white shadow-md" :class="examYear(code) ? 'bg-gradient-to-br from-amber-400 to-orange-500 shadow-amber-500/30' : 'bg-gradient-to-br from-brand-500 to-violet-600 shadow-brand-600/30'">
                {{ t(`badge.${code}`) }}
              </span>
              <span class="text-lg font-bold">{{ label('levels', code) }}</span>
              <span class="text-sm text-slate-600">{{ t(`levelHint.${code}`) }}</span>
              <span class="mt-auto flex items-center gap-1 pt-1 text-sm font-semibold text-brand-700">
                {{ t('home.seeProgram') }}
                <span class="transition group-hover:translate-x-1 rtl:rotate-180 rtl:group-hover:-translate-x-1"><AppIcon name="arrow" /></span>
              </span>
            </RouterLink>
          </li>
        </ul>
      </div>
      <RouterLink to="/courses" class="mt-6 inline-block text-sm font-semibold text-brand-700 underline">{{ t('home.primary') }}</RouterLink>
    </section>

    <section id="features" class="scroll-mt-28">
      <h2 class="section-title">{{ t('home.featuresTitle') }}</h2>
      <ul class="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <li v-for="[icon, key, tone] in features" :key="key" class="card p-6 transition hover:shadow-lift">
          <span class="grid size-12 place-items-center rounded-xl" :class="tone"><AppIcon :name="icon" /></span>
          <h3 class="mt-4 text-lg font-bold">{{ t(`features.${key}`) }}</h3>
          <p class="mt-2 text-sm leading-relaxed text-slate-600">{{ t(`features.${key}Text`) }}</p>
        </li>
      </ul>
    </section>

    <section>
      <h2 class="section-title">{{ t('home.stepsTitle') }}</h2>
      <ol class="relative mt-10 grid gap-8 md:grid-cols-3">
        <div aria-hidden="true" class="absolute inset-x-[16%] top-6 hidden h-px bg-gradient-to-r from-brand-300 via-violet-300 to-brand-300 md:block" />
        <li v-for="step in [1, 2, 3]" :key="step" class="relative flex flex-col items-center text-center">
          <span class="grid size-12 place-items-center rounded-full bg-gradient-to-br from-brand-500 to-violet-600 text-lg font-extrabold text-white shadow-lg shadow-brand-600/30 ring-4 ring-slate-50">{{ step }}</span>
          <h3 class="mt-5 text-lg font-bold">{{ t(`steps.title${step}`) }}</h3>
          <p class="mt-2 max-w-xs text-sm leading-relaxed text-slate-600">{{ t(`steps.text${step}`) }}</p>
        </li>
      </ol>
    </section>

    <section class="grid gap-6 rounded-3xl bg-ink p-6 text-white ring-1 ring-white/10 sm:p-10 md:grid-cols-[2fr_3fr]">
      <div>
        <span class="grid size-12 place-items-center rounded-xl bg-emerald-400/15 text-emerald-400"><AppIcon name="shield" /></span>
        <h2 class="mt-4 text-2xl font-extrabold">{{ t('home.safetyTitle') }}</h2>
      </div>
      <ul class="grid gap-3 text-white/85">
        <li v-for="item in [1, 2, 3, 4]" :key="item" class="flex gap-3">
          <span aria-hidden="true" class="text-emerald-400">✓</span>{{ t(`home.safety${item}`) }}
        </li>
      </ul>
    </section>

    <section class="relative isolate overflow-hidden rounded-3xl bg-gradient-to-br from-brand-700 to-violet-600 px-6 py-14 text-center text-white shadow-lift">
      <div aria-hidden="true" class="absolute -start-20 -top-20 -z-10 size-72 rounded-full bg-white/10 blur-2xl" />
      <h2 class="text-2xl font-extrabold sm:text-4xl">{{ t('home.finalTitle') }}</h2>
      <p class="mx-auto mt-3 max-w-xl text-white/80">{{ t('home.finalText') }}</p>
      <div class="mt-8 flex flex-wrap justify-center gap-3">
        <RouterLink :to="space ?? '/register'" class="inline-flex min-h-12 items-center rounded-xl bg-white px-7 py-3 font-bold text-ink shadow-lg transition hover:bg-white/90">{{ space ? t('home.mySpace') : t('nav.register') }}</RouterLink>
        <RouterLink to="/teachers" class="inline-flex min-h-12 items-center rounded-xl bg-white/10 px-7 py-3 font-semibold ring-1 ring-white/30 transition hover:bg-white/20">{{ t('nav.teachers') }}</RouterLink>
      </div>
    </section>
  </div>
</template>
