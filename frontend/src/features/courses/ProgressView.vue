<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import type { Progress } from '../../api/types'
import StateBlock from '../../components/StateBlock.vue'
import { useLoad } from '../../lib/use'
import ProgressList from './ProgressList.vue'

const { t } = useI18n()
const { data, error, loading } = useLoad(() => api<Progress[]>('GET', '/my/courses'))
</script>

<template>
  <h1 class="title">{{ t('nav.myCourses') }}</h1>
  <StateBlock :loading="loading" :error="error" :empty="!data?.length" :empty-text="t('courses.noProgress')">
    <ProgressList :items="data!" linked />
  </StateBlock>
</template>
