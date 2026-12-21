<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { AssessmentSummary } from '../../api/types'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useCatalog } from '../../stores/catalog'
import { useFormat, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'

const { t } = useI18n()
const auth = useAuthStore()
const { date } = useFormat()
const { label, tracksOf } = useCatalog()
const { data, error, loading } = useLoad(() => api<AssessmentSummary[]>('GET', '/my/assessments'))
const tone = { todo: 'pill-warn', in_progress: 'pill-warn', submitted: 'pill-brand', graded: 'pill-success', missed: 'pill-danger' } as const

const kind = ref<'all' | 'homework' | 'exam'>('all')
const level = ref('')
const track = ref('')
const subject = ref('')
const search = ref('')
const rows = computed(() => data.value ?? [])
// Seuls les niveaux, sections et matières qui existent vraiment dans la liste sont proposés.
const levels = computed(() => [...new Set(rows.value.map((item) => item.level))])
const subjects = computed(() => [...new Set(rows.value.map((item) => item.subject))])
const tracks = computed(() => tracksOf(level.value).filter((code) => rows.value.some((item) => item.level === level.value && item.track === code)))
watch(level, () => { track.value = '' })
const shown = computed(() => {
  const words = search.value.trim().toLowerCase()
  return rows.value.filter(
    (item) =>
      (kind.value === 'all' || item.kind === kind.value) &&
      (!level.value || item.level === level.value) &&
      (!track.value || item.track === track.value) &&
      (!subject.value || item.subject === subject.value) &&
      `${item.title} ${item.course_title}`.toLowerCase().includes(words),
  )
})
const filtering = computed(() => kind.value !== 'all' || !!level.value || !!track.value || !!subject.value || !!search.value)
function reset() {
  kind.value = 'all'
  level.value = ''
  track.value = ''
  subject.value = ''
  search.value = ''
}
</script>

<template>
  <PageHeader :title="t('nav.assessments')" />
  <StateBlock :loading="loading" :error="error" :empty="!rows.length" :empty-text="t('assessments.empty')">
    <div class="mb-4 flex flex-wrap items-center gap-3" data-test="work-filters">
      <div role="group" :aria-label="t('assessments.kind')" class="flex flex-wrap gap-2">
        <button
          v-for="key in (['all', 'homework', 'exam'] as const)"
          :key="key"
          type="button"
          :aria-pressed="kind === key"
          class="inline-flex min-h-10 cursor-pointer items-center rounded-full border border-slate-300 bg-surface px-4 text-sm font-semibold text-slate-700 hover:border-brand-600 aria-pressed:border-brand-600 aria-pressed:bg-brand-600 aria-pressed:text-white"
          @click="kind = key"
        >
          {{ key === 'all' ? t('common.all') : t(`assessments.${key}s`) }}
        </button>
      </div>
      <select v-model="level" class="input" :aria-label="t('assessments.level')" data-test="filter-level">
        <option value="">{{ t('assessments.allLevels') }}</option>
        <option v-for="code in levels" :key="code" :value="code">{{ label('levels', code) }}</option>
      </select>
      <select v-if="tracks.length" v-model="track" class="input" :aria-label="t('teachers.track')" data-test="filter-track">
        <option value="">{{ t('assessments.allTracks') }}</option>
        <option v-for="code in tracks" :key="code" :value="code">{{ label('tracks', code) }}</option>
      </select>
      <select v-if="subjects.length > 1" v-model="subject" class="input" :aria-label="t('assessments.subject')">
        <option value="">{{ t('assessments.allSubjects') }}</option>
        <option v-for="code in subjects" :key="code" :value="code">{{ label('subjects', code) }}</option>
      </select>
      <input v-model="search" type="search" class="input ms-auto min-w-44 flex-1 sm:max-w-xs" :placeholder="t('courses.searchMine')" :aria-label="t('courses.searchMine')" />
    </div>
    <div v-if="!shown.length" class="card text-center text-slate-600">
      <p>{{ t('courses.noMatch') }}</p>
      <button v-if="filtering" type="button" class="btn-light mt-3" @click="reset">{{ t('courses.resetFilters') }}</button>
    </div>
    <ul v-else class="flex flex-col gap-2" data-test="work-rows">
      <li v-for="item in shown" :key="item.id + item.student_id" class="card flex flex-wrap items-center justify-between gap-3 p-4">
        <div>
          <RouterLink v-if="auth.user?.role === 'student'" :to="`/assessments/${item.id}`" class="font-bold text-slate-900 hover:text-brand-700 hover:underline" dir="auto">{{ item.title }}</RouterLink>
          <p v-else class="font-semibold" dir="auto">{{ item.title }}</p>
          <p class="muted">
            {{ t(`assessments.${item.kind}`) }} · <bdi>{{ item.course_title || label('subjects', item.subject) }}</bdi>
            <span v-if="auth.user?.role === 'parent'"> · {{ item.student_name }}</span>
          </p>
          <p class="mt-1 flex flex-wrap items-center gap-2">
            <span class="pill pill-neutral">{{ label('levels', item.level) }}</span>
            <span v-if="item.track" class="pill pill-neutral">{{ label('tracks', item.track) }}</span>
            <span class="muted">{{ t('assessments.dueAt', { date: date(item.due_at) }) }}</span>
          </p>
        </div>
        <p class="flex items-center gap-2">
          <span v-if="item.mark !== null" class="text-xl font-extrabold text-emerald-700" dir="ltr">{{ item.mark }}/20</span>
          <span v-else class="pill" :class="tone[item.status]">{{ t(`assessments.status_${item.status}`) }}</span>
        </p>
      </li>
    </ul>
  </StateBlock>
</template>
