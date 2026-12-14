<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { RouterLink, useRouter } from 'vue-router'
import { api } from '../../api/client'
import type { Course } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useAction, useLoad } from '../../lib/use'
import CourseForm from './CourseForm.vue'

const { t } = useI18n()
const router = useRouter()
const { data, error, loading } = useLoad(() => api<Course[]>('GET', '/teacher/courses'))
const action = useAction()

async function create(body: object) {
  await action.run(async () => {
    const course = await api<Course>('POST', '/teacher/courses', body)
    router.push(`/teacher/courses/${course.id}`)
  })
}
</script>

<template>
  <h1 class="title">{{ t('nav.teacherCourses') }}</h1>
  <RouterLink to="/teacher/library" class="btn-light mb-4 inline-block">{{ t('library.title') }}</RouterLink>
  <StateBlock :loading="loading" :error="error" :empty="!data?.length" :empty-text="t('courses.empty')">
    <ul class="flex flex-col gap-2">
      <li v-for="course in data" :key="course.id" class="card flex flex-wrap justify-between gap-2">
        <RouterLink :to="`/teacher/courses/${course.id}`" class="font-semibold text-brand-700">{{ course.title }}</RouterLink>
        <span class="text-sm text-slate-500">{{ t(`courses.${course.status}`) }}</span>
      </li>
    </ul>
  </StateBlock>
  <h2 class="mt-8 mb-2 text-xl font-semibold">{{ t('courses.create') }}</h2>
  <ErrorMessage :code="action.error.value" class="mb-3" />
  <CourseForm :submit-label="t('courses.create')" @save="create" />
</template>
