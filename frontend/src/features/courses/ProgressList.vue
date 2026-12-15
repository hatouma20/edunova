<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import type { Progress } from '../../api/types'
import ProgressBar from '../../components/ProgressBar.vue'

defineProps<{ items: Progress[]; linked?: boolean }>()
const { t } = useI18n()
</script>

<template>
  <ul class="grid gap-3 sm:grid-cols-2">
    <li v-for="item in items" :key="item.course_id + item.student_id" class="card flex flex-col gap-2">
      <RouterLink v-if="linked" :to="`/courses/${item.course_id}`" class="font-bold text-brand-700 hover:underline">{{ item.title }}</RouterLink>
      <p class="text-sm font-medium text-slate-700">{{ item.student_name }}</p>
      <ProgressBar :value="item.completed" :max="item.lessons" :label="t('courses.done', { completed: item.completed, lessons: item.lessons })" />
      <p class="flex flex-wrap justify-between gap-2 text-sm text-slate-600">
        <span>{{ t('courses.done', { completed: item.completed, lessons: item.lessons }) }}</span>
        <span v-if="item.average !== null" class="pill pill-brand">{{ t('courses.average', { average: item.average }) }}</span>
      </p>
    </li>
  </ul>
</template>
