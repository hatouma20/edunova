<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { RouterLink, useRoute } from 'vue-router'
import { api } from '../../api/client'
import type { Certificate } from '../../api/types'
import StateBlock from '../../components/StateBlock.vue'
import { formatDate } from '../../lib/format'
import { useLoad } from '../../lib/use'

const { t, locale } = useI18n()
const id = String(useRoute().params.id)
const { data, error, loading } = useLoad(() => api<Certificate>('GET', `/certificates/${id}`))
const print = () => window.print()
</script>

<template>
  <StateBlock :loading="loading" :error="error">
    <template v-if="data">
      <div class="mb-4 flex flex-wrap justify-between gap-2 print:hidden">
        <RouterLink to="/my/courses" class="text-brand-700 underline">{{ t('nav.myCourses') }}</RouterLink>
        <button type="button" class="btn" data-test="print" @click="print">{{ t('certificates.print') }}</button>
      </div>
      <article class="mx-auto flex max-w-2xl flex-col items-center gap-3 rounded-2xl border-4 border-double border-brand-700 p-8 text-center">
        <p class="text-lg font-bold text-brand-700">EduNova</p>
        <h1 class="text-2xl font-bold">{{ t('certificates.heading') }}</h1>
        <p>{{ t('certificates.awardedTo') }}</p>
        <p class="text-3xl font-semibold" dir="auto">{{ data.student_name }}</p>
        <p>{{ t('certificates.reason') }}</p>
        <p class="text-xl font-semibold" dir="auto">{{ data.course_title }}</p>
        <p>{{ t('certificates.teacher') }} <bdi>{{ data.teacher_name }}</bdi></p>
        <p>{{ t('certificates.issued', { date: formatDate(data.issued_at, locale) }) }}</p>
        <p class="mt-4 text-sm text-slate-600">{{ t('certificates.disclaimer') }}</p>
        <p class="text-xs text-slate-500">{{ t('certificates.reference') }} <bdi>{{ data.id }}</bdi></p>
      </article>
    </template>
  </StateBlock>
</template>
