<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { ApiError, api } from '../../api/client'
import type { Assessment, Attachment, Course, Progress, Teacher } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import ErrorMessage from '../../components/ErrorMessage.vue'
import StateBlock from '../../components/StateBlock.vue'
import { isolateMath } from '../../lib/format'
import { useAction, useLoad } from '../../lib/use'
import CourseDrafts from './CourseDrafts.vue'
import ClassSessions from './ClassSessions.vue'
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
// Un profil non validé empêche de publier : on l'explique avant que « Publier » échoue.
// Si l'état du profil est introuvable pour une autre raison, aucun bandeau n'est affiché.
const profileNotice = useLoad(async () => {
  try {
    const { status } = await api<Teacher>('GET', '/teacher/profile')
    return status === 'approved' ? null : status
  } catch (caught) {
    if (caught instanceof ApiError && caught.status === 404) return 'missing'
    return null
  }
})
// Sans assistant (ou s'il répond mal), l'éditeur reste entièrement utilisable.
const assistant = useLoad(() => api<{ enabled: boolean; ready: boolean }>('GET', '/teacher/ai'))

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

const confirming = ref(false)

/** Un cours publié ou suivi par des élèves n'est supprimé qu'après confirmation. */
async function remove() {
  const live = data.value?.course.status === 'published'
  if (live && !confirming.value) {
    confirming.value = true
    return
  }
  if (await action.run(() => api('DELETE', `${base}?confirm=true`))) router.push('/teacher/courses')
}
</script>

<template>
  <StateBlock :loading="loading && !data" :error="error">
    <template v-if="data?.course">
      <RouterLink to="/teacher/courses" class="mb-3 inline-flex items-center gap-1 text-sm font-semibold text-brand-700 hover:underline">
        <span class="rotate-180 rtl:rotate-0"><AppIcon name="arrow" class="size-4" /></span>{{ t('courses.myCourses') }}
      </RouterLink>
      <div class="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div class="flex min-w-0 flex-wrap items-center gap-3">
          <h1 class="text-2xl font-extrabold sm:text-3xl" dir="auto">{{ data.course.title }}</h1>
          <span class="pill" :class="data.course.status === 'published' ? 'pill-success' : 'pill-warn'">{{ t(`courses.${data.course.status}`) }}</span>
        </div>
        <div class="flex gap-2">
          <button v-if="!data.course.blocked_note" class="btn" data-test="publish" @click="act('POST', `${base}/publish`, { published: data.course.status === 'draft' })">
            {{ t(data.course.status === 'draft' ? 'courses.publish' : 'courses.unpublish') }}
          </button>
          <button v-if="!data.course.blocked_note" class="btn-light min-h-11" data-test="delete-course" @click="remove">{{ t('courses.delete') }}</button>
        </div>
      </div>
      <div v-if="confirming" role="alert" class="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-red-300 bg-red-50 p-4" data-test="confirm-delete">
        <p class="font-semibold text-red-900">{{ t('courses.confirmDelete') }}</p>
        <span class="flex gap-2">
          <button type="button" class="btn-light" @click="confirming = false">{{ t('common.cancel') }}</button>
          <button type="button" class="btn" data-test="confirm-delete-yes" @click="remove">{{ t('courses.confirmDeleteYes') }}</button>
        </span>
      </div>
      <div v-if="profileNotice.data.value && data.course.status === 'draft'" role="status" data-test="profile-notice" class="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-300 bg-amber-50 p-4">
        <p class="font-semibold text-amber-900">{{ t(`dashboard.teacher.profile.${profileNotice.data.value}`) }}</p>
        <RouterLink to="/teacher/profile" class="btn-light">{{ t('dashboard.teacher.profile.open') }}</RouterLink>
      </div>
      <p v-if="data.course.blocked_note" role="alert" class="mb-4 rounded-xl border border-amber-300 bg-amber-50 p-4" dir="auto">
        {{ t('reports.blockedNotice') }} <strong>{{ isolateMath(data.course.blocked_note) }}</strong>
      </p>
      <p v-else-if="data.course.status === 'draft'" class="mb-4 flex items-center gap-2 rounded-xl border border-brand-200 bg-brand-50 p-4 text-brand-900">{{ t('courses.review') }}</p>
      <ErrorMessage :code="action.error.value" class="mb-4" />
      <CourseForm :course="data.course" :submit-label="t('common.save')" @save="(body) => act('PUT', base, body)" />

      <h2 class="mb-3 mt-10 text-xl font-bold">{{ t('courses.lessons') }}</h2>
      <ol class="flex flex-col gap-2">
        <li v-for="(lesson, index) in data.course.lessons" :key="lesson.id" class="card flex items-center justify-between gap-3 p-3">
          <span class="grid size-9 shrink-0 place-items-center rounded-full bg-brand-50 font-bold text-brand-700" dir="ltr">{{ index + 1 }}</span>
          <button type="button" data-test="edit-lesson" class="min-h-9 flex-1 cursor-pointer text-start font-semibold text-slate-900 hover:text-brand-700 hover:underline" dir="auto" @click="edit(lesson.id)">{{ lesson.title }}</button>
          <button type="button" class="btn-light" @click="act('DELETE', `/teacher/lessons/${lesson.id}`)">{{ t('courses.delete') }}</button>
        </li>
      </ol>
      <ClassSessions :course-id="id" manage />
      <CourseDrafts :course-id="id" :ai="assistant.data.value ?? undefined" @added="reload" />

      <h3 class="mb-2 mt-6 text-lg font-bold">{{ editing ? editing.data.title : t('courses.addLesson') }}</h3>
      <LessonForm :key="formKey" :course-id="id" :lesson="editing?.data" :draft-for="assistant.data.value?.enabled && assistant.data.value.ready ? id : undefined" @save="saveLesson" />
      <p v-if="assistant.data.value?.enabled && !assistant.data.value.ready" role="status" class="muted mt-2">{{ t('assistant.starting') }}</p>
      <LessonFiles v-if="editing" :key="editing.id" :files="editing.data.attachments" :upload-to="editing.id" />
      <p v-else class="mt-2 text-sm text-slate-500">{{ t('courses.saveFirst') }}</p>

      <h2 class="mb-3 mt-10 text-xl font-bold">{{ t('nav.assessments') }}</h2>
      <ul class="mb-3 flex flex-col gap-2">
        <li v-for="item in data.assessments" :key="item.id" class="card flex flex-wrap items-center justify-between gap-2 p-4">
          <RouterLink :to="`/teacher/assessments/${item.id}`" class="font-semibold text-slate-900 hover:text-brand-700 hover:underline" dir="auto">{{ item.title }}</RouterLink>
          <span class="flex gap-2"><span class="pill pill-neutral">{{ t(`assessments.${item.kind}`) }}</span><span class="pill" :class="item.status === 'published' ? 'pill-success' : 'pill-warn'">{{ t(`courses.${item.status}`) }}</span></span>
        </li>
      </ul>
      <RouterLink :to="`/teacher/courses/${id}/assessments/new`" class="btn-light">{{ t('assessments.create') }}</RouterLink>

      <h2 v-if="data.students.length" class="mb-3 mt-10 text-xl font-bold">{{ t('courses.students') }}</h2>
      <ProgressList :items="data.students" />
    </template>
  </StateBlock>
</template>
