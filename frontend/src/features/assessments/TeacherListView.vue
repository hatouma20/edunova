<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRouter } from 'vue-router'
import { api } from '../../api/client'
import AppIcon from '../../components/AppIcon.vue'
import ErrorMessage from '../../components/ErrorMessage.vue'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useAction, useFormat, useLoad } from '../../lib/use'
import { useCatalog } from '../../stores/catalog'

interface Row {
  id: string
  course_id: string | null
  course_title: string
  subject: string
  level: string
  track: string | null
  kind: 'homework' | 'exam'
  title: string
  status: 'draft' | 'published'
  due_at: string
  duration_minutes: number | null
  questions: number
  points: number
  copies: number
  to_grade: number
}

const { t } = useI18n()
const { date } = useFormat()
const router = useRouter()
const action = useAction()
const { store, label, tracksOf } = useCatalog()
const list = useLoad(() => api<Row[]>('GET', '/teacher/assessments'))

const kind = ref<'all' | 'homework' | 'exam'>('all')
const status = ref<'all' | 'draft' | 'published'>('all')
const level = ref('')
const track = ref('')
const search = ref('')
const confirming = ref('')
// Pour écrire un travail : à qui il s'adresse (niveau, section et matière), sans passer par un cours.
const pickLevel = ref('')
const pickTrack = ref('')
const pickSubject = ref('')

const rows = computed(() => list.data.value ?? [])
// Le filtre porte sur le niveau et la section ; la section n'apparaît que si le niveau en a parmi les travaux.
const levels = computed(() => [...new Set(rows.value.map((row) => row.level))])
const tracks = computed(() => tracksOf(level.value).filter((code) => rows.value.some((row) => row.level === level.value && row.track === code)))
watch(level, () => { track.value = '' })
const pickTracks = computed(() => tracksOf(pickLevel.value))
watch(pickLevel, () => { pickTrack.value = '' })
const canCreate = computed(() => !!pickLevel.value && !!pickSubject.value && (!pickTracks.value.length || !!pickTrack.value))
const count = (k: typeof kind.value) => rows.value.filter((row) => k === 'all' || row.kind === k).length
const shown = computed(() => {
  const words = search.value.trim().toLowerCase()
  return rows.value.filter(
    (row) =>
      (kind.value === 'all' || row.kind === kind.value) &&
      (status.value === 'all' || row.status === status.value) &&
      (!level.value || row.level === level.value) &&
      (!track.value || row.track === track.value) &&
      `${row.title} ${row.course_title} ${label('subjects', row.subject)}`.toLowerCase().includes(words),
  )
})
const late = (row: Row) => row.status === 'draft' && new Date(row.due_at).getTime() <= Date.now()

function create(kindOfWork: 'homework' | 'exam') {
  if (!canCreate.value) return
  const query: Record<string, string> = { kind: kindOfWork, level: pickLevel.value, subject: pickSubject.value }
  if (pickTrack.value) query.track = pickTrack.value
  void router.push({ path: '/teacher/assessments/new', query })
}

async function change(run: () => Promise<unknown>) {
  if (await action.run(run)) await list.reload()
}

const toggle = (row: Row) => change(() => api('POST', `/teacher/assessments/${row.id}/publish`, { published: row.status !== 'published' }))

async function remove(row: Row) {
  if ((row.status === 'published' || row.copies) && confirming.value !== row.id) {
    confirming.value = row.id
    return
  }
  confirming.value = ''
  await change(() => api('DELETE', `/teacher/assessments/${row.id}?confirm=true`))
}
</script>

<template>
  <PageHeader :title="t('assessments.teacherTitle')" :subtitle="t('assessments.teacherLead')" />

  <section class="card mb-6" data-test="new-work">
    <h2 class="mb-1 text-lg font-bold">{{ t('assessments.create') }}</h2>
    <p class="muted mb-3">{{ t('assessments.pickTarget') }}</p>
    <div class="flex flex-wrap items-end gap-3">
      <label>
        <span class="sr-only">{{ t('assessments.level') }}</span>
        <select v-model="pickLevel" class="input" data-test="target-level">
          <option value="" disabled>{{ t('assessments.level') }}</option>
          <option v-for="item in store.data.levels" :key="item.code" :value="item.code">{{ label('levels', item.code) }}</option>
        </select>
      </label>
      <label v-if="pickTracks.length">
        <span class="sr-only">{{ t('assessments.track') }}</span>
        <select v-model="pickTrack" class="input" data-test="target-track">
          <option value="" disabled>{{ t('assessments.track') }}</option>
          <option v-for="code in pickTracks" :key="code" :value="code">{{ label('tracks', code) }}</option>
        </select>
      </label>
      <label class="min-w-48">
        <span class="sr-only">{{ t('assessments.subject') }}</span>
        <select v-model="pickSubject" class="input w-full" data-test="target-subject">
          <option value="" disabled>{{ t('assessments.subject') }}</option>
          <option v-for="item in store.data.subjects" :key="item.code" :value="item.code">{{ label('subjects', item.code) }}</option>
        </select>
      </label>
      <button type="button" class="btn" :disabled="!canCreate" data-test="new-homework" @click="create('homework')">{{ t('assessments.newHomework') }}</button>
      <button type="button" class="btn-light" :disabled="!canCreate" data-test="new-exam" @click="create('exam')">{{ t('assessments.newExam') }}</button>
    </div>
  </section>

  <StateBlock :loading="list.loading.value && !list.data.value" :error="list.error.value" :empty="!rows.length" :empty-text="t('assessments.teacherEmpty')">
    <div class="mb-4 flex flex-wrap items-center gap-3">
      <div role="group" :aria-label="t('assessments.kind')" class="flex flex-wrap gap-2">
        <button
          v-for="key in (['all', 'homework', 'exam'] as const)"
          :key="key"
          type="button"
          :aria-pressed="kind === key"
          class="inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-full border border-slate-300 bg-surface px-4 text-sm font-semibold text-slate-700 hover:border-brand-600 aria-pressed:border-brand-600 aria-pressed:bg-brand-600 aria-pressed:text-white"
          @click="kind = key"
        >
          {{ key === 'all' ? t('common.all') : t(`assessments.${key}s`) }}
          <span class="rounded-full bg-black/10 px-2 text-xs" dir="ltr">{{ count(key) }}</span>
        </button>
      </div>
      <select v-model="status" class="input" :aria-label="t('assessments.state')">
        <option value="all">{{ t('assessments.state') }}</option>
        <option value="draft">{{ t('courses.draft') }}</option>
        <option value="published">{{ t('courses.published') }}</option>
      </select>
      <select v-model="level" class="input" :aria-label="t('assessments.level')" data-test="filter-level">
        <option value="">{{ t('assessments.allLevels') }}</option>
        <option v-for="code in levels" :key="code" :value="code">{{ label('levels', code) }}</option>
      </select>
      <select v-if="tracks.length" v-model="track" class="input" :aria-label="t('assessments.track')" data-test="filter-track">
        <option value="">{{ t('assessments.allTracks') }}</option>
        <option v-for="code in tracks" :key="code" :value="code">{{ label('tracks', code) }}</option>
      </select>
      <label class="relative ms-auto min-w-52 flex-1 sm:max-w-xs">
        <span class="sr-only">{{ t('courses.searchMine') }}</span>
        <span class="pointer-events-none absolute inset-y-0 start-3 grid place-items-center text-slate-400"><AppIcon name="search" class="size-4" /></span>
        <input v-model="search" type="search" class="input w-full ps-9" :placeholder="t('courses.searchMine')" />
      </label>
    </div>

    <ErrorMessage :code="action.error.value" class="mb-3" />
    <p v-if="!shown.length" class="card text-center text-slate-600">{{ t('courses.noMatch') }}</p>
    <ul v-else class="flex flex-col gap-2" data-test="assessment-rows">
      <li v-for="row in shown" :key="row.id" class="card flex flex-wrap items-center gap-4 p-4">
        <span class="grid size-11 shrink-0 place-items-center rounded-xl" :class="row.kind === 'exam' ? 'bg-rose-100 text-rose-700' : 'bg-indigo-100 text-indigo-700'">
          <AppIcon name="exam" class="size-5" />
        </span>
        <div class="min-w-0 flex-1 basis-64">
          <RouterLink :to="`/teacher/assessments/${row.id}`" class="block truncate font-bold text-slate-900 hover:text-brand-700 hover:underline" dir="auto">{{ row.title }}</RouterLink>
          <p v-if="row.course_title" class="muted truncate" dir="auto">{{ row.course_title }}</p>
          <p class="mt-0.5 flex flex-wrap gap-1.5">
            <span class="pill pill-neutral">{{ label('subjects', row.subject) }}</span>
            <span class="pill pill-neutral">{{ label('levels', row.level) }}</span>
            <span v-if="row.track" class="pill pill-neutral">{{ label('tracks', row.track) }}</span>
          </p>
          <p class="muted">
            {{ t(`assessments.${row.kind}`) }} · {{ t('assessments.questionCount', { count: row.questions }) }} · {{ t('assessments.points', { points: row.points }) }}
            <template v-if="row.duration_minutes"> · {{ t('assessments.minutes', { minutes: row.duration_minutes }) }}</template>
            · {{ t('assessments.dueAt', { date: date(row.due_at) }) }}
          </p>
        </div>
        <div class="flex shrink-0 flex-wrap items-center gap-2">
          <span class="pill" :class="row.status === 'published' ? 'pill-success' : 'pill-warn'">{{ t(`courses.${row.status}`) }}</span>
          <span v-if="late(row)" class="pill pill-neutral">{{ t('assessments.dateGone') }}</span>
          <RouterLink v-if="row.to_grade" :to="`/teacher/assessments/${row.id}`" class="pill pill-warn">{{ t('assessments.toGrade', { count: row.to_grade }) }}</RouterLink>
          <RouterLink :to="`/teacher/assessments/${row.id}`" class="btn-light min-h-9 px-3 py-1 text-sm">{{ t('assessments.edit') }}</RouterLink>
          <button v-if="row.status === 'published' || !late(row)" type="button" class="btn-light min-h-9 px-3 py-1 text-sm" :disabled="action.busy.value" @click="toggle(row)">
            {{ row.status === 'published' ? t('assessments.unpublish') : t('assessments.publish') }}
          </button>
          <button type="button" class="btn-light min-h-9 px-3 py-1 text-sm text-rose-700" data-test="remove" @click="remove(row)">{{ confirming === row.id ? t('assessments.confirmRemove') : t('assessments.remove') }}</button>
        </div>
      </li>
    </ul>
  </StateBlock>
</template>
