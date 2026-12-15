<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { Certificate, Progress } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useLoad } from '../../lib/use'
import ProgressList from './ProgressList.vue'
import RewardsSection from './RewardsSection.vue'

const { t } = useI18n()
const { data, error, loading } = useLoad(() => api<Progress[]>('GET', '/my/courses'))
const certificates = useLoad(() => api<Certificate[]>('GET', '/my/certificates'))
</script>

<template>
  <PageHeader :title="t('nav.myCourses')" />
  <StateBlock :loading="loading" :error="error" :empty="!data?.length" :empty-text="t('courses.noProgress')">
    <ProgressList :items="data!" linked />
  </StateBlock>
  <section v-if="certificates.data.value?.length" class="mt-10" aria-labelledby="certificates-title">
    <h2 id="certificates-title" class="mb-3 text-xl font-bold">{{ t('certificates.title') }}</h2>
    <ul class="grid gap-3 sm:grid-cols-2">
      <li v-for="item in certificates.data.value" :key="item.id">
        <RouterLink :to="`/certificates/${item.id}`" class="card card-link flex items-center gap-3 p-4">
          <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-amber-100 text-amber-900"><AppIcon name="trophy" class="size-5" /></span>
          <span class="min-w-0">
            <span class="block truncate font-bold text-slate-900" dir="auto">{{ item.course_title }}</span>
            <span class="muted block truncate" dir="auto">{{ item.student_name }}</span>
          </span>
        </RouterLink>
      </li>
    </ul>
  </section>
  <RewardsSection />
</template>
