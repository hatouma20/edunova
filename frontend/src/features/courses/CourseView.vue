<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRoute } from 'vue-router'
import { api } from '../../api/client'
import type { Course, Progress, User } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useAction, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import { useCatalog } from '../../stores/catalog'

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
      <div :dir="data.course.language === 'ar' ? 'rtl' : 'ltr'">
        <h1 class="text-2xl font-bold">{{ data.course.title }}</h1>
        <p class="text-slate-600">{{ data.course.description }}</p>
      </div>
      <p class="mt-1 text-sm text-slate-500">
        {{ label('subjects', data.course.subject) }} · {{ label('levels', data.course.level) }} · {{ data.course.teacher_name }}
      </p>

      <div class="my-5 flex flex-wrap items-end gap-3">
        <RouterLink v-if="!auth.user" :to="`/login?next=/courses/${id}`" class="text-brand-700 underline">
          {{ t('courses.signInToEnroll') }}
        </RouterLink>
        <label v-if="role === 'parent' && data.children.length" class="field">
          {{ t('teachers.bookFor') }}
          <select v-model="childId" class="input">
            <option v-for="child in data.children" :key="child.id" :value="child.id">{{ child.full_name }}</option>
          </select>
        </label>
        <RouterLink v-else-if="role === 'parent'" to="/children" class="text-brand-700 underline">
          {{ t('teachers.addChildFirst') }}
        </RouterLink>
        <button v-if="(role === 'student' && !enrolled) || (role === 'parent' && childId)" data-test="enroll" class="btn" :disabled="action.busy.value" @click="enroll">
          {{ t('courses.enroll') }}
        </button>
        <p v-if="done" role="status" class="rounded-lg bg-emerald-50 p-2">{{ t('courses.enrolled') }}</p>
      </div>
      <ErrorMessage :code="action.error.value" class="mb-3" />

      <h2 class="mb-2 text-xl font-semibold">{{ t('courses.lessons') }}</h2>
      <ol class="flex flex-col gap-2" :dir="data.course.language === 'ar' ? 'rtl' : 'ltr'">
        <li v-for="lesson in data.course.lessons" :key="lesson.id" class="card">
          <RouterLink v-if="readable" :to="`/lessons/${lesson.id}`" class="text-brand-700 underline">{{ lesson.title }}</RouterLink>
          <span v-else>{{ lesson.title }}</span>
        </li>
      </ol>
    </template>
  </StateBlock>
</template>
