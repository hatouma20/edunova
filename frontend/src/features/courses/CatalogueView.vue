<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { Course } from '../../api/types'
import StateBlock from '../../components/StateBlock.vue'
import { useLoad } from '../../lib/use'
import { useCatalog } from '../../stores/catalog'

const { t } = useI18n()
const { store, label, text, tracksOf } = useCatalog()
const filters = reactive({ subject: '', level: '', track: '', language: '' })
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
</script>

<template>
  <h1 class="title">{{ t('nav.courses') }}</h1>
  <div class="card mb-6 grid gap-3 sm:grid-cols-3">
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
    <ul class="grid gap-4 sm:grid-cols-2">
      <li v-for="course in data" :key="course.id" class="card" :dir="course.language === 'ar' ? 'rtl' : 'ltr'">
        <RouterLink :to="`/courses/${course.id}`" class="text-lg font-semibold text-brand-700">{{ course.title }}</RouterLink>
        <p>{{ course.description }}</p>
        <p class="mt-2 text-sm text-slate-500">
          {{ label('subjects', course.subject) }} · {{ label('levels', course.level) }}<template v-if="course.track"> · {{ label('tracks', course.track) }}</template> · {{ course.teacher_name }}
        </p>
      </li>
    </ul>
  </StateBlock>
  <div class="mt-4 flex justify-center gap-2">
    <button v-if="page > 1" type="button" class="btn-light" data-test="previous" @click="go(page - 1)">{{ t('common.previous') }}</button>
    <button v-if="data?.length === PAGE_SIZE" type="button" class="btn-light" data-test="next" @click="go(page + 1)">{{ t('common.next') }}</button>
  </div>
</template>
