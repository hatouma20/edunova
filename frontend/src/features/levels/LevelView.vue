<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRoute } from 'vue-router'
import { api } from '../../api/client'
import type { Course } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import StateBlock from '../../components/StateBlock.vue'
import { subjectStyle } from '../../lib/subjects'
import { useLoad } from '../../lib/use'
import { useCatalog } from '../../stores/catalog'
import { LEVEL_CODES } from './levels'

interface Outline {
  title: string
  language: string
  lessons: string[]
}

const { t } = useI18n()
const { label } = useCatalog()
const route = useRoute()
const code = String(route.params.code)
// Filière choisie dans l'adresse ; vide : tronc commun.
const track = typeof route.query.track === 'string' ? route.query.track : ''
const suffix = track ? `?track=${encodeURIComponent(track)}` : ''

const { data, error, loading } = useLoad(async () => {
  const [program, published] = await Promise.all([
    api<{ tracks: string[]; subjects: { code: string; outline: Outline[] }[] }>(
      'GET',
      `/catalog/levels/${code}${suffix}`,
    ),
    api<Course[]>('GET', `/courses?level=${code}${track ? `&track=${encodeURIComponent(track)}` : ''}`),
  ])
  return { program, published }
})

const subjects = computed(() =>
  (data.value?.program.subjects ?? []).map(({ code: subject, outline }) => {
    const published = data.value!.published.filter((course) => course.subject === subject)
    // Un cours publié ne figure plus parmi ceux en préparation.
    const titles = new Set(published.map((course) => course.title))
    return { code: subject, published, planned: outline.filter((course) => !titles.has(course.title)) }
  }),
)
const direction = (language: string) => (language === 'ar' ? 'rtl' : 'ltr')
</script>

<template>
  <header class="rounded-3xl bg-linear-to-br from-brand-900 via-brand-700 to-violet-600 p-6 text-white sm:p-10">
    <p class="text-sm font-semibold text-white/70">{{ t(LEVEL_CODES.indexOf(code) < 3 ? 'home.college' : 'home.lycee') }}</p>
    <h1 class="mt-2 text-3xl font-extrabold sm:text-4xl">{{ label('levels', code) }}</h1>
    <p class="mt-3 max-w-2xl text-white/80">{{ t('level.intro') }}</p>
  </header>

  <nav :aria-label="t('home.levelsTitle')" class="mt-4 flex gap-2 overflow-x-auto pb-2">
    <RouterLink
      v-for="item in LEVEL_CODES"
      :key="item"
      :to="`/levels/${item}`"
      class="inline-flex min-h-10 items-center whitespace-nowrap rounded-full border border-slate-200 bg-surface px-4 text-sm font-semibold text-slate-600 hover:border-brand-600 pointer-coarse:min-h-11"
      exact-active-class="border-brand-600 bg-brand-600 text-white"
    >
      {{ t(`badge.${item}`) }}
    </RouterLink>
  </nav>

  <nav v-if="data?.program.tracks.length" :aria-label="t('level.tracksTitle')" class="mt-2 flex gap-2 overflow-x-auto pb-2">
    <RouterLink
      v-for="item in ['', ...data.program.tracks]"
      :key="item"
      :to="item ? { query: { track: item } } : { query: {} }"
      class="inline-flex min-h-10 items-center whitespace-nowrap rounded-full border border-slate-200 bg-surface px-4 text-sm font-semibold text-slate-600 hover:border-brand-600 pointer-coarse:min-h-11"
      :class="{ 'border-brand-600 bg-brand-600 text-white': item === track }"
      :aria-current="item === track ? 'true' : undefined"
    >
      {{ item ? label('tracks', item) : t('level.common') }}
    </RouterLink>
  </nav>

  <StateBlock :loading="loading && !data" :error="error">
    <ul class="mt-4 grid gap-4 md:grid-cols-2">
      <li v-for="subject in subjects" :key="subject.code" class="card flex flex-col gap-3">
        <h2 class="flex items-center gap-2 text-lg font-bold">
          <span class="grid size-10 place-items-center rounded-xl" :class="subjectStyle(subject.code).tint"><AppIcon :name="subjectStyle(subject.code).icon" class="size-5" /></span>
          {{ label('subjects', subject.code) }}
        </h2>
        <ul v-if="subject.published.length" class="flex flex-col gap-2">
          <li v-for="course in subject.published" :key="course.id">
            <RouterLink :to="`/courses/${course.id}`" class="font-semibold text-brand-700 hover:underline" dir="auto">{{ course.title }}</RouterLink>
            <span class="text-sm text-slate-500"> · {{ course.teacher_name }}</span>
          </li>
        </ul>
        <div v-if="subject.planned.length" class="flex flex-col gap-2">
          <p class="self-start rounded-full bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800">{{ t('level.planned') }}</p>
          <details v-for="course in subject.planned" :key="course.title" class="rounded-xl bg-slate-50 px-3 py-2">
            <summary class="cursor-pointer font-medium"><span :dir="direction(course.language)">{{ course.title }}</span></summary>
            <ol class="mt-2 list-inside list-decimal text-sm text-slate-600" :dir="direction(course.language)">
              <li v-for="lesson in course.lessons" :key="lesson">{{ lesson }}</li>
            </ol>
          </details>
        </div>
        <p v-if="!subject.published.length && !subject.planned.length" class="text-sm text-slate-500">{{ t('level.soon') }}</p>
        <RouterLink :to="`/teachers?subject=${subject.code}&level=${code}`" class="mt-auto flex items-center gap-1 self-start text-sm font-semibold text-brand-700">
          {{ t('level.findTeacher') }}
          <span class="rtl:rotate-180"><AppIcon name="arrow" /></span>
        </RouterLink>
      </li>
    </ul>
  </StateBlock>
</template>
