<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRoute } from 'vue-router'
import { api } from '../../api/client'
import type { Course, Progress, User } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import ErrorMessage from '../../components/ErrorMessage.vue'
import ProgressBar from '../../components/ProgressBar.vue'
import StateBlock from '../../components/StateBlock.vue'
import UserAvatar from '../../components/UserAvatar.vue'
import { subjectStyle } from '../../lib/subjects'
import { useAction, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import { useCatalog } from '../../stores/catalog'
import ClassSessions from './ClassSessions.vue'

const { t } = useI18n()
const auth = useAuthStore()
const { label } = useCatalog()
const id = String(useRoute().params.id)
const childId = ref('')
const done = ref(false)
const role = computed(() => auth.user?.role)
const learner = computed(() => role.value === 'student' || role.value === 'parent')

const { data, error, loading, reload } = useLoad(async () => {
  const [course, mine, children] = await Promise.all([
    api<Course>('GET', `/courses/${id}`),
    learner.value ? api<Progress[]>('GET', '/my/courses') : [],
    role.value === 'parent' ? api<User[]>('GET', '/family/children') : [],
  ])
  childId.value ||= children[0]?.id ?? ''
  return { course, mine, children }
})

const enrolled = computed(() => role.value === 'student' && data.value?.mine.some((p) => p.course_id === id))
// Le parent lit les leçons qu'au moins un de ses enfants suit.
const readable = computed(() => learner.value && data.value?.mine.some((p) => p.course_id === id))
const progress = computed(() => data.value?.mine.find((p) => p.course_id === id))
/** La prochaine leçon : celle qui suit les leçons déjà terminées. */
const nextLesson = computed(() => {
  const lessons = data.value?.course.lessons ?? []
  return lessons[Math.min(progress.value?.completed ?? 0, lessons.length - 1)]
})
const style = computed(() => subjectStyle(data.value?.course.subject ?? ''))
const action = useAction()

async function enroll() {
  const body = { student_id: role.value === 'parent' ? childId.value : null }
  done.value = await action.run(() => api('POST', `/courses/${id}/enroll`, body))
  if (done.value) await reload()
}
</script>

<template>
  <StateBlock :loading="loading && !data" :error="error">
    <template v-if="data">
      <header class="card overflow-hidden p-0">
        <span aria-hidden="true" class="block h-2" :class="style.band" />
        <div class="flex flex-col gap-4 p-5 sm:p-8">
          <div class="flex flex-wrap gap-1.5">
            <span class="pill" :class="style.tint">
              <AppIcon :name="style.icon" class="size-4" />
              {{ label('subjects', data.course.subject) }}
            </span>
            <span class="pill pill-neutral">{{ label('levels', data.course.level) }}</span>
            <span v-if="data.course.track" class="pill pill-neutral">{{ label('tracks', data.course.track) }}</span>
            <span class="pill pill-neutral">{{ t(`languages.${data.course.language}`) }}</span>
          </div>
          <div :dir="data.course.language === 'ar' ? 'rtl' : 'ltr'">
            <h1 class="text-2xl font-extrabold text-slate-900 sm:text-3xl">{{ data.course.title }}</h1>
            <p class="mt-2 max-w-3xl text-lg text-slate-600">{{ data.course.description }}</p>
          </div>
          <p class="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-slate-600">
            <span class="flex items-center gap-2">
              <UserAvatar :name="data.course.teacher_name" size="sm" />
              <span class="font-medium text-slate-800">{{ data.course.teacher_name }}</span>
            </span>
            <span class="flex items-center gap-1.5"><AppIcon name="book" class="size-4" />{{ t('courses.lessonCount', data.course.lessons.length) }}</span>
          </p>

          <div v-if="progress" class="max-w-md">
            <ProgressBar :value="progress.completed" :max="progress.lessons" :label="t('courses.done', { completed: progress.completed, lessons: progress.lessons })" />
            <p class="muted mt-1.5">{{ t('courses.done', { completed: progress.completed, lessons: progress.lessons }) }}</p>
          </div>

          <div class="flex flex-wrap items-end gap-3">
            <RouterLink v-if="!auth.user" :to="`/login?next=/courses/${id}`" class="btn">
              {{ t('courses.signInToEnroll') }}
            </RouterLink>
            <label v-if="role === 'parent' && data.children.length" class="field">
              {{ t('teachers.bookFor') }}
              <select v-model="childId" class="input">
                <option v-for="child in data.children" :key="child.id" :value="child.id">{{ child.full_name }}</option>
              </select>
            </label>
            <RouterLink v-else-if="role === 'parent'" to="/children" class="font-semibold text-brand-700 underline">
              {{ t('teachers.addChildFirst') }}
            </RouterLink>
            <button v-if="(role === 'student' && !enrolled) || (role === 'parent' && childId)" data-test="enroll" class="btn" :disabled="action.busy.value" @click="enroll">
              {{ t('courses.enroll') }}
            </button>
            <RouterLink v-if="readable && nextLesson" :to="`/lessons/${nextLesson.id}`" class="btn">
              <AppIcon name="play" class="size-4" />
              {{ progress?.completed ? t('dashboard.resume') : t('courses.startCourse') }}
            </RouterLink>
          </div>
          <p v-if="done" role="status" class="rounded-xl bg-emerald-50 p-3 font-medium text-emerald-900">{{ t('courses.enrolled') }}</p>
          <ErrorMessage :code="action.error.value" />
        </div>
      </header>

      <h2 class="mb-3 mt-8 text-xl font-bold">{{ t('courses.lessons') }}</h2>
      <p v-if="auth.user && learner && !readable" class="muted mb-3 flex items-center gap-2"><AppIcon name="lock" class="size-4" />{{ t('courses.locked') }}</p>
      <ol class="flex flex-col gap-2" :dir="data.course.language === 'ar' ? 'rtl' : 'ltr'">
        <li v-for="(lesson, index) in data.course.lessons" :key="lesson.id">
          <RouterLink v-if="readable" :to="`/lessons/${lesson.id}`" class="card card-link flex items-center gap-4 p-4">
            <span class="grid size-9 shrink-0 place-items-center rounded-full bg-brand-50 font-bold text-brand-700" dir="ltr">{{ index + 1 }}</span>
            <span class="min-w-0 flex-1 font-semibold text-slate-900">{{ lesson.title }}</span>
            <span class="text-slate-400 rtl:rotate-180"><AppIcon name="arrow" class="size-5" /></span>
          </RouterLink>
          <div v-else class="card flex items-center gap-4 bg-surface/60 p-4">
            <span class="grid size-9 shrink-0 place-items-center rounded-full bg-slate-100 font-bold text-slate-500" dir="ltr">{{ index + 1 }}</span>
            <span class="min-w-0 flex-1 font-medium text-slate-700">{{ lesson.title }}</span>
            <span v-if="auth.user && learner" class="text-slate-400"><AppIcon name="lock" class="size-4" /></span>
          </div>
        </li>
      </ol>
      <ClassSessions v-if="readable" :course-id="id" />
    </template>
  </StateBlock>
</template>
