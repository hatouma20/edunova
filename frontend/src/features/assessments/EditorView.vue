<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { api } from '../../api/client'
import type { Assessment, Copy } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useAction, useFormat, useLoad } from '../../lib/use'
import { useCatalog } from '../../stores/catalog'
import AssessmentForm from './AssessmentForm.vue'

const { t } = useI18n()
const { date } = useFormat()
const router = useRouter()
const route = useRoute()
const id = route.params.id ? String(route.params.id) : ''
const courseId = String(route.params.courseId ?? '')
const { label } = useCatalog()
// Sans cours : le travail s'adresse à une matière, un niveau et une section (choisis sur la page « Devoirs et examens »).
const wanted = {
  subject: String(route.query.subject ?? ''),
  level: String(route.query.level ?? ''),
  track: String(route.query.track ?? ''),
}
if (!id && !courseId && !(wanted.subject && wanted.level)) router.replace('/teacher/assessments')
const saved = ref(false)
const action = useAction()
// Sans assistant (ou s'il ne répond pas), le formulaire reste entièrement utilisable.
const assistant = useLoad(() => api<{ enabled: boolean; ready: boolean }>('GET', '/teacher/ai'))

const { data, error, loading, reload } = useLoad(async () => {
  if (!id) return { assessment: undefined, copies: [] as Copy[] }
  const [assessment, copies] = await Promise.all([
    api<Assessment>('GET', `/teacher/assessments/${id}`),
    api<Copy[]>('GET', `/teacher/assessments/${id}/submissions`),
  ])
  return { assessment, copies }
})

async function save(body: object, publish: boolean) {
  let target = id
  saved.value = await action.run(async () => {
    if (id) await api('PUT', `/teacher/assessments/${id}`, body)
    else if (courseId) target = (await api<Assessment>('POST', `/teacher/courses/${courseId}/assessments`, body)).id
    else target = (await api<Assessment>('POST', '/teacher/assessments', { ...body, subject: wanted.subject, level: wanted.level, track: wanted.track || null })).id
    if (publish) await api('POST', `/teacher/assessments/${target}/publish`, { published: true })
  })
  // Le brouillon créé a sa propre adresse, même si la publication a échoué.
  if (!id && target) router.replace(`/teacher/assessments/${target}`)
  else if (saved.value) await reload()
}

async function change(method: string, path: string, body?: unknown) {
  if (await action.run(() => api(method, path, body))) await reload()
}

const confirming = ref(false)

/** Un devoir publié ou déjà commencé n'est supprimé qu'après confirmation. */
async function remove() {
  const { assessment, copies } = data.value!
  if ((assessment!.status === 'published' || copies.length) && !confirming.value) {
    confirming.value = true
    return
  }
  if (await action.run(() => api('DELETE', `/teacher/assessments/${id}?confirm=true`))) router.push(backPath(assessment!.course_id))
}

const backPath = (ownerCourse: string | null | undefined) => (ownerCourse ? `/teacher/courses/${ownerCourse}` : '/teacher/assessments')
/** Le cours de ce travail, s'il en a un : il donne les images importées et l'assistant. */
const owner = (assessment: Assessment | undefined) => (assessment ? (assessment.course_id ?? undefined) : courseId || undefined)
/** À qui s'adresse un travail sans cours. */
const audience = (assessment: Assessment | undefined) => {
  const source = assessment ?? { subject: wanted.subject, level: wanted.level, track: wanted.track }
  return [source.level && label('levels', source.level), source.track && label('tracks', source.track), source.subject && label('subjects', source.subject)].filter(Boolean).join(' · ')
}
</script>

<template>
  <StateBlock :loading="loading && !data" :error="error">
    <template v-if="data">
      <h1 class="title" dir="auto">{{ data.assessment?.title ?? t('assessments.create') }}</h1>
      <RouterLink :to="backPath(data.assessment ? data.assessment.course_id : courseId || null)" class="mb-4 inline-block text-sm text-brand-700 underline" data-test="back">{{ (data.assessment ? data.assessment.course_id : courseId) ? t('courses.back') : t('assessments.backToList') }}</RouterLink>
      <div v-if="!owner(data.assessment)" class="card mb-4" data-test="audience">
        <p class="font-semibold">{{ t('assessments.audience') }} : <span dir="auto">{{ audience(data.assessment) }}</span></p>
        <p class="muted mt-1">{{ t('assessments.independentHint') }}</p>
      </div>
      <ErrorMessage :code="action.error.value" class="mb-4" />
      <p v-if="saved" role="status" class="mb-4 rounded-lg bg-emerald-50 p-3">{{ t('common.saved') }}</p>

      <template v-if="data.assessment?.status === 'published'">
        <p class="card mb-4">
          {{ t('courses.published') }} · {{ t(`assessments.${data.assessment.kind}`) }} ·
          {{ t('assessments.dueAt', { date: date(data.assessment.due_at) }) }}
        </p>
        <p v-if="data.copies.length" class="muted mb-3" role="note">{{ t('errors.assessment_structure_locked') }}</p>
        <AssessmentForm :key="`${data.assessment.id}-${data.assessment.title}-${data.assessment.due_at}`" :assessment="data.assessment" @save="save" />
        <div class="mt-4 flex flex-wrap gap-2">
          <button type="button" class="btn-light" @click="change('POST', `/teacher/assessments/${id}/publish`, { published: false })">{{ t('courses.unpublish') }}</button>
          <button type="button" class="btn-light" data-test="delete-assessment" @click="remove">{{ t('courses.delete') }}</button>
        </div>
        <div v-if="confirming" role="alert" class="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-red-300 bg-red-50 p-4" data-test="confirm-delete">
          <p class="font-semibold text-red-900">{{ t('courses.confirmDelete') }}</p>
          <span class="flex gap-2">
            <button type="button" class="btn-light" @click="confirming = false">{{ t('common.cancel') }}</button>
            <button type="button" class="btn" data-test="confirm-delete-yes" @click="remove">{{ t('courses.confirmDeleteYes') }}</button>
          </span>
        </div>
        <h2 class="mt-8 mb-2 text-xl font-semibold">{{ t('assessments.copies') }}</h2>
        <p v-if="!data.copies.length" class="card text-slate-500">{{ t('assessments.noCopies') }}</p>
        <ul class="flex flex-col gap-2">
          <li v-for="copy in data.copies" :key="copy.student_id" class="card flex flex-wrap justify-between gap-2">
            <RouterLink :to="`/teacher/assessments/${id}/copies/${copy.student_id}`" class="font-semibold text-brand-700">{{ copy.student_name }}</RouterLink>
            <span v-if="copy.mark !== null" dir="ltr">{{ copy.mark }}/20</span>
            <span v-else>{{ t(`assessments.status_${copy.status}`) }}</span>
          </li>
        </ul>
      </template>
      <template v-else>
        <AssessmentForm :key="data.assessment?.id ?? 'new'" :assessment="data.assessment" :course-id="owner(data.assessment)" :standalone="!owner(data.assessment)" :draft-for="assistant.data.value?.enabled && assistant.data.value.ready ? owner(data.assessment) : undefined" @save="save" />
        <p v-if="assistant.data.value?.enabled && !assistant.data.value.ready" role="status" class="muted mt-2">{{ t('assistant.starting') }}</p>
        <button v-if="data.assessment" type="button" class="btn-light mt-4" @click="remove">{{ t('courses.delete') }}</button>
      </template>
    </template>
  </StateBlock>
</template>
