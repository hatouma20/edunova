<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { Certificate, Progress } from '../../api/types'
import StateBlock from '../../components/StateBlock.vue'
import { useLoad } from '../../lib/use'
import ProgressList from './ProgressList.vue'
import RewardsSection from './RewardsSection.vue'

const { t } = useI18n()
const { data, error, loading } = useLoad(() => api<Progress[]>('GET', '/my/courses'))
const certificates = useLoad(() => api<Certificate[]>('GET', '/my/certificates'))
</script>

<template>
  <h1 class="title">{{ t('nav.myCourses') }}</h1>
  <StateBlock :loading="loading" :error="error" :empty="!data?.length" :empty-text="t('courses.noProgress')">
    <ProgressList :items="data!" linked />
  </StateBlock>
  <section v-if="certificates.data.value?.length" class="mt-8">
    <h2 class="mb-2 text-xl font-semibold">{{ t('certificates.title') }}</h2>
    <ul class="flex flex-col gap-2">
      <li v-for="item in certificates.data.value" :key="item.id" class="card">
        <RouterLink :to="`/certificates/${item.id}`" class="flex flex-wrap justify-between gap-2 text-brand-700 underline">
          <span dir="auto">{{ item.course_title }}</span>
          <span dir="auto">{{ item.student_name }}</span>
        </RouterLink>
      </li>
    </ul>
  </section>
  <RewardsSection />
</template>
