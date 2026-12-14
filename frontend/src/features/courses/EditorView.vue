<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { api } from '../../api/client'
import type { Assessment, Attachment, Course, Progress } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import StateBlock from '../../components/StateBlock.vue'
import { isolateMath } from '../../lib/format'
import { useAction, useLoad } from '../../lib/use'
import CourseForm from './CourseForm.vue'
import LessonFiles from './LessonFiles.vue'
import LessonForm, { type LessonData } from './LessonForm.vue'
import ProgressList from './ProgressList.vue'

const { t } = useI18n()
const router = useRouter()
const id = String(useRoute().params.id)
const base = `/teacher/courses/${id}`
type EditedLesson = LessonData & { attachments: Attachment[] }
const editing = ref<{ id: string; data: EditedLesson }>()
const formKey = ref(0)

const { data, error, loading, reload } = useLoad(async () => {
  const [courses, students, assessments] = await Promise.all([
    api<Course[]>('GET', '/teacher/courses'),
    api<Progress[]>('GET', `${base}/students`),
    api<Assessment[]>('GET', `${base}/assessments`),
  ])
  return { course: courses.find((c) => c.id === id)!, students, assessments }
})
const action = useAction()
// Sans assistant (ou s'il répond mal), l'éditeur reste entièrement utilisable.
const assistant = useLoad(() => api<{ enabled: boolean }>('GET', '/teacher/ai'))

async function act(method: string, path: string, body?: unknown) {
  if (!(await action.run(() => api(method, path, body)))) return false
  await reload()
  return true
}

async function edit(lessonId: string) {
  await action.run(async () => {
    editing.value = { id: lessonId, data: await api<EditedLesson>('GET', `/teacher/lessons/${lessonId}`) }
    formKey.value++
  })
}

async function saveLesson(body: LessonData) {
  const current = editing.value
  const ok = current
    ? await act('PUT', `/teacher/lessons/${current.id}`, body)
    : await act('POST', `${base}/lessons`, body)
  if (ok) {
    editing.value = undefined
    formKey.value++
  }
}

async function remove() {
  if (await action.run(() => api('DELETE', base))) router.push('/teacher/courses')
}
</script>

<template>
  <StateBlock :loading="loading && !data" :error="error">
    <template v-if="data?.course">
      <div class="mb-4 flex flex-wrap items-center justify-between gap-2">
        <h1 class="text-2xl font-bold" dir="auto">{{ data.course.title }}</h1>
        <span class="text-sm">{{ t(`courses.${data.course.status}`) }}</span>
        <div class="flex gap-2">
          <button v-if="!data.course.blocked_note" class="btn" data-test="publish" @click="act('POST', `${base}/publish`, { published: data.course.status === 'draft' })">
            {{ t(data.course.status === 'draft' ? 'courses.publish' : 'courses.unpublish') }}
          </button>
          <button v-if="data.course.status === 'draft' && !data.course.blocked_note" class="btn-light" @click="remove">{{ t('courses.delete') }}</button>
        </div>
      </div>
      <p v-if="data.course.blocked_note" role="alert" class="mb-4 rounded-lg bg-amber-50 p-3" dir="auto">
        {{ t('reports.blockedNotice') }} <strong>{{ isolateMath(data.course.blocked_note) }}</strong>
      </p>
      <p v-else-if="data.course.status === 'draft'" class="mb-4 rounded-lg bg-brand-50 p-3">{{ t('courses.review') }}</p>
      <ErrorMessage :code="action.error.value" class="mb-4" />
      <CourseForm :course="data.course" :submit-label="t('common.save')" @save="(body) => act('PUT', base, body)" />

      <h2 class="mt-8 mb-2 text-xl font-semibold">{{ t('courses.lessons') }}</h2>
      <ol class="flex flex-col gap-2">
        <li v-for="lesson in data.course.lessons" :key="lesson.id" class="card flex justify-between gap-2">
          <button type="button" data-test="edit-lesson" class="cursor-pointer text-start text-brand-700 underline" dir="auto" @click="edit(lesson.id)">{{ lesson.title }}</button>
          <button type="button" class="btn-light" @click="act('DELETE', `/teacher/lessons/${lesson.id}`)">{{ t('courses.delete') }}</button>
        </li>
      </ol>
      <h3 class="mt-4 mb-2 font-semibold">{{ editing ? editing.data.title : t('courses.addLesson') }}</h3>
      <LessonForm :key="formKey" :lesson="editing?.data" :draft-for="assistant.data.value?.enabled ? id : undefined" @save="saveLesson" />
      <LessonFiles v-if="editing" :key="editing.id" :files="editing.data.attachments" :upload-to="editing.id" />
      <p v-else class="mt-2 text-sm text-slate-500">{{ t('courses.saveFirst') }}</p>

      <h2 class="mt-8 mb-2 text-xl font-semibold">{{ t('nav.assessments') }}</h2>
      <ul class="mb-3 flex flex-col gap-2">
        <li v-for="item in data.assessments" :key="item.id" class="card flex flex-wrap justify-between gap-2">
          <RouterLink :to="`/teacher/assessments/${item.id}`" class="font-semibold text-brand-700" dir="auto">{{ item.title }}</RouterLink>
          <span class="text-sm text-slate-500">{{ t(`assessments.${item.kind}`) }} · {{ t(`courses.${item.status}`) }}</span>
        </li>
      </ul>
      <RouterLink :to="`/teacher/courses/${id}/assessments/new`" class="btn-light inline-block">{{ t('assessments.create') }}</RouterLink>

      <h2 v-if="data.students.length" class="mt-8 mb-2 text-xl font-semibold">{{ t('courses.students') }}</h2>
      <ProgressList :items="data.students" />
    </template>
  </StateBlock>
</template>
