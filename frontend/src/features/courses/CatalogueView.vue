<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRoute } from 'vue-router'
import { api } from '../../api/client'
import type { Course } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import UserAvatar from '../../components/UserAvatar.vue'
import { subjectStyle } from '../../lib/subjects'
import { useLoad } from '../../lib/use'
import { useCatalog } from '../../stores/catalog'

const { t } = useI18n()
const { store, label, text, tracksOf } = useCatalog()
const { query: preset } = useRoute() // liens venant du tableau de bord
const filters = reactive({ subject: String(preset.subject ?? ''), level: String(preset.level ?? ''), track: '', language: '', q: String(preset.q ?? '') })
const PAGE_SIZE = 24 // identique au serveur
const page = ref(1)
const { data, error, loading, reload } = useLoad(() => {
  const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value))
  query.set('page', String(page.value))
  return api<Course[]>('GET', `/courses?${query}`)
})

// Une filière n'a de sens que pour le niveau choisi.
function changeLevel() {
  if (!tracksOf(filters.level).includes(filters.track)) filters.track = ''
  go(1)
}

function go(next: number) {
  page.value = next
  reload()
}

function reset() {
  Object.assign(filters, { subject: '', level: '', track: '', language: '', q: '' })
  go(1)
}
</script>

<template>
  <PageHeader :title="t('nav.courses')" :subtitle="t('courses.subtitle')" />
  <form class="mb-4 flex gap-2" role="search" @submit.prevent="go(1)">
    <label class="relative min-w-0 flex-1 sm:max-w-md">
      <span class="sr-only">{{ t('courses.search') }}</span>
      <span class="pointer-events-none absolute inset-y-0 start-3 grid place-items-center text-slate-400"><AppIcon name="search" class="size-4" /></span>
      <input v-model="filters.q" type="search" maxlength="80" class="input w-full ps-9" :placeholder="t('courses.search')" />
    </label>
    <button class="btn-light">{{ t('admin.searchButton') }}</button>
  </form>
  <div class="card mb-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
    <label v-for="[key, group] in ([['subject', 'subjects'], ['level', 'levels']] as const)" :key="key" class="field">
      {{ t(`teachers.${key}`) }}
      <select v-model="filters[key]" class="input" @change="key === 'level' ? changeLevel() : go(1)">
        <option value="">{{ t('common.all') }}</option>
        <option v-for="item in store.data[group]" :key="item.code" :value="item.code">{{ text(item) }}</option>
      </select>
    </label>
    <label v-if="tracksOf(filters.level).length" class="field">
      {{ t('teachers.track') }}
      <select v-model="filters.track" class="input" @change="go(1)">
        <option value="">{{ t('teachers.allTracks') }}</option>
        <option v-for="code in tracksOf(filters.level)" :key="code" :value="code">{{ label('tracks', code) }}</option>
      </select>
    </label>
    <label class="field">
      {{ t('teachers.language') }}
      <select v-model="filters.language" class="input" @change="go(1)">
        <option value="">{{ t('common.all') }}</option>
        <option v-for="code in ['ar', 'fr', 'en']" :key="code" :value="code">{{ t(`languages.${code}`) }}</option>
      </select>
    </label>
  </div>
  <StateBlock :loading="loading" :error="error" :empty="!data?.length" :empty-text="t('courses.empty')">
    <ul class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      <li v-for="course in data" :key="course.id" class="card card-link relative flex flex-col gap-3 overflow-hidden p-0">
        <span aria-hidden="true" class="h-1.5" :class="subjectStyle(course.subject).band" />
        <div class="flex flex-1 flex-col gap-3 px-5 pb-5 pt-2">
          <span class="pill self-start" :class="subjectStyle(course.subject).tint">
            <AppIcon :name="subjectStyle(course.subject).icon" class="size-4" />
            {{ label('subjects', course.subject) }}
          </span>
          <div :dir="course.language === 'ar' ? 'rtl' : 'ltr'">
            <RouterLink :to="`/courses/${course.id}`" class="text-lg font-bold text-slate-900 after:absolute after:inset-0 hover:text-brand-700">{{ course.title }}</RouterLink>
            <p class="mt-1 line-clamp-2 text-sm text-slate-600">{{ course.description }}</p>
          </div>
          <div class="flex flex-wrap gap-1.5">
            <span class="pill pill-neutral">{{ label('levels', course.level) }}</span>
            <span v-if="course.track" class="pill pill-neutral">{{ label('tracks', course.track) }}</span>
            <span class="pill pill-neutral">{{ t(`languages.${course.language}`) }}</span>
          </div>
          <p class="mt-auto flex items-center gap-2 border-t border-slate-100 pt-3 text-sm text-slate-600">
            <UserAvatar :name="course.teacher_name" size="sm" />
            <span class="min-w-0 truncate">{{ course.teacher_name }}</span>
          </p>
        </div>
      </li>
    </ul>
  </StateBlock>
  <div class="mt-6 flex justify-center gap-2">
    <button v-if="page > 1" type="button" class="btn-light" data-test="previous" @click="go(page - 1)">{{ t('common.previous') }}</button>
    <button v-if="data?.length === PAGE_SIZE" type="button" class="btn-light" data-test="next" @click="go(page + 1)">{{ t('common.next') }}</button>
    <button v-if="!data?.length && !loading && (filters.subject || filters.level || filters.track || filters.language)" type="button" class="btn-light" @click="reset">{{ t('courses.resetFilters') }}</button>
  </div>
</template>
