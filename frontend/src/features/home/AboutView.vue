<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import AppIcon, { type IconName } from '../../components/AppIcon.vue'
import { useCatalog } from '../../stores/catalog'
import { CYCLES } from '../levels/levels'

/** À propos : les niveaux, ce que propose la plateforme, comment commencer et les garanties pour les élèves. */
const { t } = useI18n()
const { label } = useCatalog()

/** Une couleur par fonctionnalité. */
const features: readonly (readonly [IconName, string, string])[] = [
  ['book', 'courses', 'bg-brand-50 text-brand-700'],
  ['exam', 'exams', 'bg-amber-100 text-amber-700'],
  ['teacher', 'teachers', 'bg-emerald-100 text-emerald-700'],
  ['family', 'parents', 'bg-sky-100 text-sky-800'],
  ['star', 'games', 'bg-violet-100 text-violet-800'],
  ['inbox', 'library', 'bg-rose-100 text-rose-800'],
]

/** Année du concours et année du baccalauréat. */
const examYear = (code: string) => code === 'b9' || code === 's4'
</script>

<template>
  <div class="mx-auto flex max-w-6xl flex-col gap-12 px-4 py-10 sm:px-8">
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
</template>
