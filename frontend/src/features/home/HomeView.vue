<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import AppIcon, { type IconName } from '../../components/AppIcon.vue'
import RingProgress from '../../components/charts/RingProgress.vue'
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
const trust: readonly (readonly [IconName, string])[] = [
  ['map', 'trust1'],
  ['globe', 'trust2'],
  ['exam', 'trust3'],
  ['shield', 'trust4'],
]

/** Année du concours et année du baccalauréat. */
const examYear = (code: string) => code === 'b9' || code === 's4'

function showLevels() {
  document.getElementById('levels')?.scrollIntoView({ behavior: 'smooth' })
}
</script>

<template>
  <div class="flex flex-col gap-20 pb-8">
    <!-- Bandeau : la promesse à gauche, à droite un aperçu de ce que l'élève voit. -->
    <section class="relative isolate overflow-hidden rounded-3xl bg-gradient-to-br from-brand-900 via-brand-700 to-violet-600 px-6 py-12 text-white shadow-lift sm:px-12 sm:py-16">
      <div aria-hidden="true" class="absolute -end-24 -top-32 -z-10 size-96 rounded-full bg-white/10 blur-3xl" />
      <div aria-hidden="true" class="absolute -bottom-40 start-1/4 -z-10 size-96 rounded-full bg-violet-400/25 blur-3xl" />
      <div aria-hidden="true" class="absolute inset-0 -z-10 opacity-[0.07] [background-image:radial-gradient(white_1px,transparent_1px)] [background-size:22px_22px]" />
      <div class="grid items-center gap-12 lg:grid-cols-[1.15fr_1fr]">
        <div>
          <p class="inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-1.5 text-sm font-semibold ring-1 ring-white/20">
            <span class="size-2 rounded-full bg-amber-300" aria-hidden="true" />{{ t('home.kicker') }}
          </p>
          <h1 class="mt-6 text-4xl font-extrabold leading-[1.1] tracking-tight sm:text-5xl lg:text-6xl">{{ t('home.title') }}</h1>
          <p class="mt-6 max-w-xl text-lg leading-relaxed text-white/80">{{ t('home.intro') }}</p>
          <div class="mt-9 flex flex-wrap gap-3">
            <button type="button" class="inline-flex min-h-12 cursor-pointer items-center gap-2 rounded-xl bg-amber-400 px-7 py-3 font-bold text-slate-900 shadow-lg shadow-amber-500/20 transition hover:bg-amber-300 active:translate-y-px" @click="showLevels">
              {{ t('home.chooseLevel') }}
              <span class="rtl:rotate-180"><AppIcon name="arrow" class="size-5" /></span>
            </button>
            <RouterLink v-if="space" :to="space" class="inline-flex min-h-12 items-center rounded-xl bg-white/10 px-7 py-3 font-semibold ring-1 ring-white/30 transition hover:bg-white/20">{{ t('home.mySpace') }}</RouterLink>
            <RouterLink v-else to="/register" class="inline-flex min-h-12 items-center rounded-xl bg-white/10 px-7 py-3 font-semibold ring-1 ring-white/30 transition hover:bg-white/20">{{ t('nav.register') }}</RouterLink>
          </div>
        </div>

        <!-- Aperçu illustratif : une question corrigée, l'avancement et des points. -->
        <div aria-hidden="true" class="relative mx-auto hidden h-[25rem] w-full max-w-md lg:block">
          <div class="absolute end-0 top-0 w-[92%] -rotate-2 rounded-3xl bg-surface p-6 text-slate-900 shadow-2xl">
            <p class="text-sm font-semibold text-brand-700">{{ t('home.sampleSubject') }}</p>
            <p class="mt-1 text-lg font-bold leading-snug">{{ t('home.sampleQuestion') }}</p>
            <p class="mt-4 rounded-xl border border-slate-200 px-4 py-2.5 text-start" dir="ltr">4 cm</p>
            <p class="mt-2 flex items-center justify-between rounded-xl border-2 border-emerald-500 bg-emerald-50 px-4 py-2.5 text-start font-semibold" dir="ltr">5 cm <AppIcon name="check" class="size-5 text-emerald-600" /></p>
            <p class="mt-2 rounded-xl border border-slate-200 px-4 py-2.5 text-start" dir="ltr">7 cm</p>
          </div>
          <div class="absolute bottom-0 start-0 flex items-center gap-4 rounded-2xl bg-surface p-4 text-slate-900 shadow-2xl ring-1 ring-black/5">
            <RingProgress :value="3" :max="4" :label="t('nav.myCourses')" :size="64" />
            <div>
              <p class="text-sm font-bold">{{ t('nav.myCourses') }}</p>
              <p class="text-xs text-slate-500" dir="ltr">3 / 4</p>
            </div>
          </div>
          <div class="absolute -top-4 start-0 flex items-center gap-1.5 rounded-full bg-amber-400 px-4 py-2 text-sm font-extrabold text-slate-900 shadow-xl">
            <AppIcon name="star" class="size-4" /><span dir="ltr">+10</span>
          </div>
        </div>
      </div>
    </section>

    <!-- Bandeau de confiance : des faits de la plateforme, sans chiffre inventé. -->
    <ul class="-mt-10 grid grid-cols-2 gap-px overflow-hidden rounded-2xl border border-slate-200 bg-slate-200 shadow-card lg:grid-cols-4">
      <li v-for="[icon, key] in trust" :key="key" class="flex items-center gap-3 bg-surface px-5 py-4">
        <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-brand-50 text-brand-700"><AppIcon :name="icon" class="size-5" /></span>
        <span class="text-sm font-semibold leading-snug">{{ t(`home.${key}`) }}</span>
      </li>
    </ul>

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

    <section>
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
