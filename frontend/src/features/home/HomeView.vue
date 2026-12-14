<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import AppIcon from '../../components/AppIcon.vue'
import { homeOf, useAuthStore } from '../../stores/auth'
import { useCatalog } from '../../stores/catalog'
import { CYCLES } from '../levels/levels'

const { t } = useI18n()
const auth = useAuthStore()
const { label } = useCatalog()
const space = computed(() => (auth.user ? homeOf[auth.user.role] : null))

const features = [
  ['book', 'courses'],
  ['exam', 'exams'],
  ['teacher', 'teachers'],
  ['family', 'parents'],
  ['star', 'games'],
  ['globe', 'languages'],
] as const

/** Année du concours et année du baccalauréat. */
const examYear = (code: string) => code === 'b9' || code === 's4'

function showLevels() {
  document.getElementById('levels')?.scrollIntoView({ behavior: 'smooth' })
}
</script>

<template>
  <div class="flex flex-col gap-16 pb-8">
    <section class="relative overflow-hidden rounded-3xl bg-linear-to-br from-brand-900 via-brand-700 to-brand-600 px-6 py-12 text-white sm:px-12 sm:py-16">
      <div aria-hidden="true" class="absolute -end-24 -top-24 size-72 rounded-full bg-white/10" />
      <div aria-hidden="true" class="absolute -bottom-32 end-40 size-64 rounded-full bg-amber-300/15" />
      <div class="relative grid items-center gap-10 lg:grid-cols-[3fr_2fr]">
        <div>
          <p class="inline-block rounded-full bg-white/15 px-4 py-1 text-sm font-semibold">{{ t('home.kicker') }}</p>
          <h1 class="mt-5 text-3xl font-extrabold leading-tight sm:text-5xl sm:leading-tight">{{ t('home.title') }}</h1>
          <p class="mt-5 max-w-xl text-lg text-brand-100">{{ t('home.intro') }}</p>
          <div class="mt-8 flex flex-wrap gap-3">
            <button type="button" class="cursor-pointer rounded-xl bg-amber-400 px-6 py-3 font-bold text-slate-900 hover:bg-amber-300" @click="showLevels">
              {{ t('home.chooseLevel') }}
            </button>
            <RouterLink v-if="space" :to="space" class="rounded-xl border border-white/40 px-6 py-3 font-semibold hover:bg-white/10">{{ t('home.mySpace') }}</RouterLink>
            <RouterLink v-else to="/register" class="rounded-xl border border-white/40 px-6 py-3 font-semibold hover:bg-white/10">{{ t('nav.register') }}</RouterLink>
          </div>
        </div>
        <!-- Illustration : à quoi ressemble une question corrigée. -->
        <div aria-hidden="true" class="hidden rounded-2xl bg-white p-6 text-slate-900 shadow-2xl lg:block">
          <p class="text-sm font-semibold text-brand-600">{{ t('home.sampleSubject') }}</p>
          <p class="mt-1 text-lg font-bold">{{ t('home.sampleQuestion') }}</p>
          <p class="mt-4 rounded-lg border border-slate-200 px-4 py-2 text-start" dir="ltr">4 cm</p>
          <p class="mt-2 rounded-lg border-2 border-emerald-500 bg-emerald-50 px-4 py-2 text-start font-semibold" dir="ltr">5 cm ✓</p>
          <p class="mt-2 rounded-lg border border-slate-200 px-4 py-2 text-start" dir="ltr">7 cm</p>
          <div class="mt-4 h-2 rounded-full bg-slate-100"><div class="h-2 w-3/4 rounded-full bg-brand-600" /></div>
        </div>
      </div>
    </section>

    <section id="levels" class="scroll-mt-28">
      <h2 class="section-title">{{ t('home.levelsTitle') }}</h2>
      <p class="section-intro">{{ t('home.levelsIntro') }}</p>
      <div v-for="cycle in CYCLES" :key="cycle.key" class="mt-8">
        <h3 class="mb-3 text-sm font-bold text-slate-500">{{ t(`home.${cycle.key}`) }}</h3>
        <ul class="grid gap-4 sm:grid-cols-2" :class="cycle.key === 'college' ? 'lg:grid-cols-3' : 'lg:grid-cols-4'">
          <li v-for="code in cycle.levels" :key="code">
            <RouterLink :to="`/levels/${code}`" class="flex h-full flex-col gap-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:-translate-y-1 hover:border-brand-600 hover:shadow-lg">
              <span class="grid h-14 min-w-14 place-items-center self-start rounded-2xl px-3 text-xl font-extrabold" :class="examYear(code) ? 'bg-amber-100 text-amber-900' : 'bg-brand-50 text-brand-700'">
                {{ t(`badge.${code}`) }}
              </span>
              <span class="text-lg font-bold">{{ label('levels', code) }}</span>
              <span class="text-sm text-slate-600">{{ t(`levelHint.${code}`) }}</span>
              <span class="mt-auto flex items-center gap-1 text-sm font-semibold text-brand-700">
                {{ t('home.seeProgram') }}
                <span class="rtl:rotate-180"><AppIcon name="arrow" /></span>
              </span>
            </RouterLink>
          </li>
        </ul>
      </div>
      <RouterLink to="/courses" class="mt-4 inline-block text-sm font-semibold text-brand-700 underline">{{ t('home.primary') }}</RouterLink>
    </section>

    <section>
      <h2 class="section-title">{{ t('home.featuresTitle') }}</h2>
      <ul class="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <li v-for="[icon, key] in features" :key="key" class="rounded-2xl bg-slate-50 p-6">
          <span class="grid size-12 place-items-center rounded-xl bg-white text-brand-600 shadow-sm"><AppIcon :name="icon" /></span>
          <h3 class="mt-4 font-bold">{{ t(`features.${key}`) }}</h3>
          <p class="mt-2 text-sm text-slate-600">{{ t(`features.${key}Text`) }}</p>
        </li>
      </ul>
    </section>

    <section>
      <h2 class="section-title">{{ t('home.stepsTitle') }}</h2>
      <ol class="mt-8 grid gap-4 md:grid-cols-3">
        <li v-for="step in [1, 2, 3]" :key="step" class="rounded-2xl border border-slate-200 p-6">
          <span class="grid size-10 place-items-center rounded-full bg-brand-600 font-bold text-white">{{ step }}</span>
          <h3 class="mt-4 font-bold">{{ t(`steps.title${step}`) }}</h3>
          <p class="mt-2 text-sm text-slate-600">{{ t(`steps.text${step}`) }}</p>
        </li>
      </ol>
    </section>

    <section class="grid gap-6 rounded-3xl bg-slate-900 p-6 text-white sm:p-10 md:grid-cols-[2fr_3fr]">
      <div>
        <span class="text-emerald-400"><AppIcon name="shield" /></span>
        <h2 class="mt-3 text-2xl font-extrabold">{{ t('home.safetyTitle') }}</h2>
      </div>
      <ul class="grid gap-3 text-slate-200">
        <li v-for="item in [1, 2, 3, 4]" :key="item" class="flex gap-3">
          <span aria-hidden="true" class="text-emerald-400">✓</span>{{ t(`home.safety${item}`) }}
        </li>
      </ul>
    </section>

    <section class="rounded-3xl bg-brand-50 px-6 py-12 text-center">
      <h2 class="text-2xl font-extrabold sm:text-3xl">{{ t('home.finalTitle') }}</h2>
      <p class="mt-3 text-slate-600">{{ t('home.finalText') }}</p>
      <div class="mt-6 flex flex-wrap justify-center gap-3">
        <RouterLink :to="space ?? '/register'" class="btn px-6 py-3">{{ space ? t('home.mySpace') : t('nav.register') }}</RouterLink>
        <RouterLink to="/teachers" class="btn-light px-6 py-3">{{ t('nav.teachers') }}</RouterLink>
      </div>
    </section>
  </div>
</template>
