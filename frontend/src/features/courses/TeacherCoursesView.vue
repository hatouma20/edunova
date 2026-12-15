<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRouter } from 'vue-router'
import { api } from '../../api/client'
import type { Course } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import ErrorMessage from '../../components/ErrorMessage.vue'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import { subjectStyle } from '../../lib/subjects'
import { useAction, useLoad } from '../../lib/use'
import { useCatalog } from '../../stores/catalog'
import CourseForm from './CourseForm.vue'

const PAGE = 30
const { t } = useI18n()
const router = useRouter()
const { label } = useCatalog()
const { data, error, loading } = useLoad(() => api<Course[]>('GET', '/teacher/courses'))
const action = useAction()

const status = ref<'all' | 'published' | 'draft'>('all')
const search = ref('')
const shown = ref(PAGE)

const counts = computed(() => ({
  all: data.value?.length ?? 0,
  published: data.value?.filter((course) => course.status === 'published').length ?? 0,
  draft: data.value?.filter((course) => course.status === 'draft').length ?? 0,
}))
const matching = computed(() => {
  const words = search.value.trim().toLowerCase()
  return (data.value ?? []).filter(
    (course) => (status.value === 'all' || course.status === status.value) && course.title.toLowerCase().includes(words),
  )
})

function filter(next: typeof status.value) {
  status.value = next
  shown.value = PAGE
}

async function create(body: object) {
  await action.run(async () => {
    const course = await api<Course>('POST', '/teacher/courses', body)
    router.push(`/teacher/courses/${course.id}`)
  })
}
</script>

<template>
  <PageHeader :title="t('nav.teacherCourses')" :subtitle="data ? t('courses.courseCount', counts.all) : undefined">
    <RouterLink to="/teacher/library" class="btn-light">{{ t('library.title') }}</RouterLink>
    <a href="#new-course" class="btn min-h-10 px-4 py-1.5 text-sm">{{ t('courses.newCourse') }}</a>
  </PageHeader>

  <StateBlock :loading="loading" :error="error" :empty="!data?.length" :empty-text="t('courses.empty')">
    <div class="mb-4 flex flex-wrap items-center gap-3">
      <div role="group" :aria-label="t('courses.myCourses')" class="flex flex-wrap gap-2">
        <button
          v-for="key in (['all', 'published', 'draft'] as const)"
          :key="key"
          type="button"
          :aria-pressed="status === key"
          class="inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-full border border-slate-300 bg-surface px-4 text-sm font-semibold text-slate-700 hover:border-brand-600 aria-pressed:border-brand-600 aria-pressed:bg-brand-600 aria-pressed:text-white"
          @click="filter(key)"
        >
          {{ key === 'all' ? t('common.all') : t(`courses.${key}`) }}
          <span class="rounded-full bg-black/10 px-2 text-xs" dir="ltr">{{ counts[key] }}</span>
        </button>
      </div>
      <label class="relative ms-auto min-w-52 flex-1 sm:max-w-xs">
        <span class="sr-only">{{ t('courses.searchMine') }}</span>
        <span class="pointer-events-none absolute inset-y-0 start-3 grid place-items-center text-slate-400"><AppIcon name="search" class="size-4" /></span>
        <input v-model="search" type="search" class="input w-full ps-9" :placeholder="t('courses.searchMine')" @input="shown = PAGE" />
      </label>
    </div>

    <p v-if="!matching.length" class="card text-center text-slate-600">{{ t('courses.noMatch') }}</p>
    <ul v-else class="flex flex-col gap-2">
      <li v-for="course in matching.slice(0, shown)" :key="course.id" class="card card-link flex items-center gap-4 p-4">
        <span class="grid size-11 shrink-0 place-items-center rounded-xl" :class="subjectStyle(course.subject).tint">
          <AppIcon :name="subjectStyle(course.subject).icon" class="size-5" />
        </span>
        <div class="min-w-0 flex-1">
          <RouterLink :to="`/teacher/courses/${course.id}`" class="block truncate font-bold text-slate-900 hover:text-brand-700 hover:underline" dir="auto">{{ course.title }}</RouterLink>
          <p class="muted truncate">
            {{ label('subjects', course.subject) }} · {{ label('levels', course.level) }}<template v-if="course.track"> · {{ label('tracks', course.track) }}</template>
          </p>
        </div>
        <span class="pill shrink-0" :class="course.status === 'published' ? 'pill-success' : 'pill-warn'">{{ t(`courses.${course.status}`) }}</span>
      </li>
    </ul>
    <div v-if="matching.length > shown" class="mt-4 flex justify-center">
      <button type="button" class="btn-light" @click="shown += PAGE">{{ t('courses.showMore') }}</button>
    </div>
  </StateBlock>

  <section id="new-course" class="mt-12 scroll-mt-24">
    <h2 class="mb-3 text-xl font-bold">{{ t('courses.create') }}</h2>
    <ErrorMessage :code="action.error.value" class="mb-3" />
    <CourseForm :submit-label="t('courses.create')" @save="create" />
  </section>
</template>
