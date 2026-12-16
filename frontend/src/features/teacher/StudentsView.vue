<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { TeacherStudent } from '../../api/types'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import UserAvatar from '../../components/UserAvatar.vue'
import { useLoad } from '../../lib/use'
import { useCatalog } from '../../stores/catalog'

const { t } = useI18n()
const { label } = useCatalog()
const { data, error, loading } = useLoad(() => api<TeacherStudent[]>('GET', '/teacher/students'))
</script>

<template>
  <PageHeader :title="t('nav.myStudents')" />
  <p class="muted mb-4">{{ t('teacherStudents.intro') }}</p>
  <StateBlock :loading="loading && !data" :error="error" :empty="!data?.length" :empty-text="t('teacherStudents.empty')">
    <p class="mb-3 font-semibold" dir="auto">{{ t('teacherStudents.count', { count: data?.length ?? 0 }) }}</p>
    <ul class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      <li v-for="student in data" :key="student.id" class="card flex items-center gap-3" data-test="student">
        <UserAvatar :name="student.full_name" />
        <div class="min-w-0 flex-1">
          <p class="truncate font-bold" dir="auto">{{ student.full_name }}</p>
          <p v-if="student.level" class="muted truncate">{{ label('levels', student.level) }}</p>
          <p class="mt-1 flex flex-wrap gap-1.5">
            <span v-if="student.courses" class="pill pill-neutral">{{ t('teacherStudents.courses', { count: student.courses }) }}</span>
            <span v-if="student.sessions" class="pill pill-neutral">{{ t('teacherStudents.sessions', { count: student.sessions }) }}</span>
            <span v-if="student.accepted_request" class="pill pill-success">{{ t('teacherStudents.accepted') }}</span>
          </p>
        </div>
      </li>
    </ul>
  </StateBlock>
  <p v-if="data && !data.length" class="muted mt-3">{{ t('teacherStudents.how') }}</p>
  <p v-if="data && !data.length" class="mt-3"><RouterLink to="/teacher/courses" class="btn-light">{{ t('nav.teacherCourses') }}</RouterLink></p>
</template>
