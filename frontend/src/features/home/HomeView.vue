<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { Course, Teacher } from '../../api/types'
import AppIcon, { type IconName } from '../../components/AppIcon.vue'
import UserAvatar from '../../components/UserAvatar.vue'
import { useLoad } from '../../lib/use'
import { subjectStyle } from '../../lib/subjects'
import { homeOf, useAuthStore } from '../../stores/auth'
import { useCatalog } from '../../stores/catalog'
import { CYCLES } from '../levels/levels'

/** Illustrations du dossier public, liées par code pour que Vite les serve telles quelles. */
const HERO = '/home/hero.jpg'
const JOIN = '/home/join.jpg'
const { t } = useI18n()
const auth = useAuthStore()
const { label } = useCatalog()
const space = computed(() => (auth.user ? homeOf[auth.user.role] : null))
/** Visiteur : la page occupe toute la largeur (le gabarit ne limite pas la colonne) ; connecté : elle reste dans la colonne. */
const wide = computed(() => !auth.user)
const box = computed(() => (wide.value ? 'mx-auto w-full max-w-7xl px-4 sm:px-8' : ''))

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
  { key: 'games', icon: 'trophy', tone: 'from-[#1f6fe5] to-[#38b6ff]', to: '/games' },
  { key: 'coding', icon: 'code', tone: 'from-[#5b3be0] to-[#a855f7]', to: '/courses?subject=computing' },
  { key: 'robotics', icon: 'cog', tone: 'from-[#0f9d8a] to-[#34d3b0]' },
  { key: 'web', icon: 'globe', tone: 'from-[#f59e0b] to-[#fbbf24]' },
  { key: 'ai', icon: 'flask', tone: 'from-[#6d3fd6] to-[#8b5cf6]' },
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
  const people = teachers.data.value?.total ?? 0
  return [
    { icon: 'exam' as IconName, value: '7', key: 'statLevels' },
    people ? { icon: 'teacher' as IconName, value: String(people), key: 'statTeachers' } : { icon: 'shield' as IconName, value: '✓', key: 'trust4' },
    count ? { icon: 'play' as IconName, value: String(count), key: 'statCourses' } : { icon: 'globe' as IconName, value: '3', key: 'statLangs' },
    { icon: 'star' as IconName, value: '/20', key: 'statGrades' },
  ]
})

/** Année du concours et année du baccalauréat. */
const examYear = (code: string) => code === 'b9' || code === 's4'

function scrollTo(id: string) {
  document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' })
}
</script>

<template>
  <div class="flex flex-col gap-12 pb-8">
    <!-- Bandeau : le texte à gauche, l'illustration à droite, comme sur la maquette. -->
    <section class="relative isolate overflow-hidden bg-gradient-to-r from-[#f4f8ff] via-[#e8f0ff] to-[#c6dafd] text-[#0b1b4d] xl:grid xl:grid-cols-[40%_1fr]" :class="wide ? '' : 'rounded-3xl'">
      <div class="px-4 py-10 sm:px-8 xl:flex xl:flex-col xl:justify-center xl:py-6 xl:pe-4 xl:ps-[max(2rem,5vw)]">
        <h1 class="text-[clamp(2.25rem,2.75vw,3.25rem)] font-extrabold leading-[1.1] tracking-tight">
          <span class="sr-only">EduNova : </span>{{ t('home.heroLine1') }}
          <span class="relative inline-block text-[#1f5be0]">
            {{ t('home.heroLine2') }}
            <svg viewBox="0 0 200 12" preserveAspectRatio="none" class="absolute -bottom-2 start-0 h-3 w-full text-[#5b3be0]" aria-hidden="true"><path d="M2 8C50 2 120 2 198 6" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" /></svg>
          </span>
        </h1>
        <p class="mt-4 max-w-lg text-lg leading-relaxed text-[#1e2a55]">{{ t('home.heroText') }}</p>
        <div class="mt-6 flex flex-wrap gap-3">
          <RouterLink :to="space ?? '/register'" class="inline-flex min-h-12 items-center gap-2 rounded-full bg-[#1f5be0] px-6 py-3 font-bold text-white shadow-lg shadow-[#1f5be0]/30 transition hover:bg-[#1648b8]">
            {{ space ? t('home.mySpace') : t('home.start') }}
            <span class="rtl:rotate-180"><AppIcon name="arrow" class="size-5" /></span>
          </RouterLink>
          <button type="button" class="inline-flex min-h-12 cursor-pointer items-center gap-2 rounded-full border-2 border-[#1f5be0] bg-white/70 px-6 py-3 font-bold text-[#1f5be0] transition hover:bg-white" @click="scrollTo('levels')">
            <AppIcon name="play" class="size-5" />{{ t('home.discover') }}
          </button>
        </div>
      </div>
      <div class="relative aspect-[937/326]">
        <img :src="HERO" alt="" aria-hidden="true" width="937" height="326" class="pointer-events-none absolute inset-0 h-full w-full object-cover object-right [mask-image:linear-gradient(to_right,transparent,black_7%)] rtl:[mask-image:linear-gradient(to_left,transparent,black_7%)]" />
      </div>
    </section>

    <div class="flex flex-col gap-12" :class="box">
      <!-- Univers à explorer : ceux qui existent ouvrent une page, les autres sont annoncés. -->
      <section class="relative z-10 -mt-8 grid gap-4 rounded-3xl bg-white/90 p-4 shadow-lift ring-1 ring-brand-100 backdrop-blur lg:grid-cols-[15rem_1fr] lg:items-stretch">
        <div class="flex flex-col justify-center gap-2 border-brand-100 p-2 lg:border-e">
          <h2 class="text-xl font-extrabold text-[#0b1b4d]">{{ t('home.universesTitle') }}</h2>
          <p class="text-sm text-slate-600">{{ t('home.universesText') }}</p>
          <RouterLink to="/games" class="mt-1 inline-flex min-h-9 items-center gap-2 self-start rounded-full bg-[#1f5be0] px-4 py-1.5 text-sm font-bold text-white hover:bg-[#1648b8]">
            {{ t('home.exploreAll') }}<span class="rtl:rotate-180"><AppIcon name="arrow" class="size-4" /></span>
          </RouterLink>
        </div>
        <ul class="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5">
          <li v-for="item in universes" :key="item.key">
            <component :is="item.to ? RouterLink : 'div'" :to="item.to" class="relative flex h-full min-h-40 flex-col items-center justify-between gap-1 overflow-hidden rounded-2xl bg-gradient-to-br p-4 text-center text-white shadow-md ring-1 ring-white/30 transition" :class="[item.tone, item.to ? 'hover:-translate-y-0.5 hover:shadow-lift' : '']" :aria-disabled="item.to ? undefined : 'true'">
              <AppIcon :name="item.icon" class="size-9" />
              <span class="block font-extrabold leading-tight">{{ t(`home.u.${item.key}`) }}</span>
              <span class="block text-xs leading-snug text-white/90">{{ t(`home.u.${item.key}Text`) }}</span>
              <span v-if="item.to" class="rtl:rotate-180"><AppIcon name="arrow" class="size-5" /></span>
              <span v-else class="rounded-full bg-white/25 px-3 py-0.5 text-xs font-bold">{{ t('dashboard.student.soon') }}</span>
            </component>
          </li>
        </ul>
      </section>

      <!-- Chiffres réels de la plateforme et invitation aux jeux. -->
      <section class="grid gap-4 lg:grid-cols-[1.25fr_1fr]">
        <ul class="grid grid-cols-2 gap-4 rounded-2xl border border-brand-100 bg-white/90 p-4 shadow-card sm:grid-cols-4">
          <li v-for="item in stats" :key="item.key" class="flex items-center gap-3">
            <span class="grid size-12 shrink-0 place-items-center rounded-2xl bg-[#e4edff] text-[#1f5be0]"><AppIcon :name="item.icon" class="size-6" /></span>
            <span class="min-w-0 leading-tight">
              <span class="block text-2xl font-extrabold text-[#0b1b4d]" dir="ltr">{{ item.value }}</span>
              <span class="block text-xs text-slate-600">{{ t(`home.${item.key}`) }}</span>
            </span>
          </li>
        </ul>
        <div class="flex flex-wrap items-center gap-4 rounded-2xl bg-gradient-to-r from-[#1f3fd1] to-[#7c3aed] p-5 text-white shadow-card">
          <span class="grid size-14 shrink-0 place-items-center rounded-2xl bg-white/20"><AppIcon name="trophy" class="size-8 text-amber-300" /></span>
          <span class="min-w-0 flex-1">
            <span class="block text-lg font-extrabold">{{ t('home.funTitle') }}</span>
            <span class="block text-sm text-white/85">{{ t('home.funText') }}</span>
          </span>
          <RouterLink to="/games" class="inline-flex min-h-10 items-center gap-2 rounded-full bg-white px-5 py-2 text-sm font-bold text-[#1f3fd1] hover:bg-white/90">
            {{ t('home.discoverGames') }}<span class="rtl:rotate-180"><AppIcon name="arrow" class="size-4" /></span>
          </RouterLink>
        </div>
      </section>

      <!-- Cours, enseignants et invitation à s'inscrire : les cours et enseignants viennent de la base. -->
      <section class="grid gap-5 lg:grid-cols-[1.35fr_1fr_0.95fr]">
        <div class="rounded-2xl border border-brand-100 bg-white/90 p-5 shadow-card">
          <div class="mb-4 flex items-center justify-between gap-3">
            <h2 class="flex items-center gap-2 text-lg font-extrabold text-[#0b1b4d]"><span aria-hidden="true">🔥</span>{{ t('home.popularTitle') }}</h2>
            <RouterLink to="/courses" class="inline-flex shrink-0 items-center gap-1 whitespace-nowrap text-sm font-bold text-[#1f5be0] hover:underline">{{ t('home.seeAll') }}<span class="rtl:rotate-180"><AppIcon name="arrow" class="size-4" /></span></RouterLink>
          </div>
          <p v-if="!popular.length" class="py-6 text-center text-sm text-slate-600">{{ t('home.noCourses') }}</p>
          <ul v-else class="flex flex-wrap gap-3">
            <li v-for="course in popular" :key="course.id" class="w-[7.5rem]">
              <RouterLink :to="`/courses/${course.id}`" class="block h-full overflow-hidden rounded-xl border border-slate-200 bg-surface transition hover:shadow-lift">
                <span class="grid h-20 place-items-center text-white" :class="subjectStyle(course.subject).band"><AppIcon :name="subjectStyle(course.subject).icon" class="size-8" /></span>
                <span class="block p-2.5">
                  <span class="block truncate text-sm font-bold" dir="auto">{{ course.title }}</span>
                  <span class="block truncate text-xs text-slate-600">{{ label('levels', course.level) }}</span>
                  <span class="block truncate text-xs text-slate-500" dir="auto">{{ course.teacher_name }}</span>
                </span>
              </RouterLink>
            </li>
          </ul>
        </div>

        <div class="rounded-2xl border border-brand-100 bg-white/90 p-5 shadow-card">
          <div class="mb-4 flex items-center justify-between gap-3">
            <h2 class="flex items-center gap-2 text-lg font-extrabold text-[#0b1b4d]"><span aria-hidden="true">👑</span>{{ t('home.bestTitle') }}</h2>
            <RouterLink to="/teachers" class="inline-flex shrink-0 items-center gap-1 whitespace-nowrap text-sm font-bold text-[#1f5be0] hover:underline">{{ t('home.seeAll') }}<span class="rtl:rotate-180"><AppIcon name="arrow" class="size-4" /></span></RouterLink>
          </div>
          <p v-if="!best.length" class="py-6 text-center text-sm text-slate-600">{{ t('home.noTeachers') }}</p>
          <ul v-else class="flex flex-wrap gap-3">
            <li v-for="teacher in best" :key="teacher.id" class="flex w-[8.5rem] flex-col items-center gap-1 rounded-xl border border-slate-200 bg-surface p-3 text-center">
              <UserAvatar :name="teacher.full_name" :src="teacher.photo_url" size="lg" />
              <span class="w-full truncate text-sm font-bold" dir="auto">{{ teacher.full_name }}</span>
              <span class="w-full truncate text-xs text-slate-600" dir="auto">{{ label('subjects', teacher.subjects[0] ?? '') }}</span>
              <span v-if="teacher.rating !== null" class="text-sm font-bold text-amber-600" dir="ltr">★ {{ teacher.rating }}</span>
              <RouterLink :to="`/teachers/${teacher.id}`" class="mt-1 inline-flex min-h-8 items-center whitespace-nowrap rounded-full bg-[#1f5be0] px-3 text-xs font-bold text-white hover:bg-[#1648b8]">{{ t('home.viewProfile') }}</RouterLink>
            </li>
          </ul>
        </div>

        <div class="relative flex flex-col justify-center overflow-hidden rounded-2xl bg-gradient-to-br from-[#e4edff] to-[#bcd3ff] p-5 shadow-card">
          <h2 class="max-w-[12rem] text-xl font-extrabold leading-tight text-[#0b1b4d]">{{ t('home.joinTitle') }}</h2>
          <p class="mt-2 max-w-[12rem] text-sm text-[#1e2a55]">{{ t('home.joinText') }}</p>
          <RouterLink :to="space ?? '/register'" class="mt-4 inline-flex min-h-10 items-center gap-2 self-start rounded-full bg-[#1f5be0] px-5 py-2 text-sm font-bold text-white hover:bg-[#1648b8]">
            {{ space ? t('home.mySpace') : t('home.createAccount') }}<span class="rtl:rotate-180"><AppIcon name="arrow" class="size-4" /></span>
          </RouterLink>
          <img :src="JOIN" alt="" aria-hidden="true" width="120" height="122" class="pointer-events-none absolute -bottom-2 end-0 hidden h-28 w-auto rounded-ss-3xl sm:block" />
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

    </div>
  </div>
</template>
