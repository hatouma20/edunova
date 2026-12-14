<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import type { Progress } from '../../api/types'

defineProps<{ items: Progress[]; linked?: boolean }>()
const { t } = useI18n()
</script>

<template>
  <ul class="flex flex-col gap-2">
    <li v-for="item in items" :key="item.course_id + item.student_id" class="card">
      <RouterLink v-if="linked" :to="`/courses/${item.course_id}`" class="font-semibold text-brand-700">{{ item.title }}</RouterLink>
      <p class="text-sm font-medium">{{ item.student_name }}</p>
      <p class="text-sm">{{ t('courses.done', { completed: item.completed, lessons: item.lessons }) }}</p>
      <progress class="w-full" :max="item.lessons || 1" :value="item.completed" />
      <p v-if="item.average !== null" class="text-sm">{{ t('courses.average', { average: item.average }) }}</p>
    </li>
  </ul>
</template>
