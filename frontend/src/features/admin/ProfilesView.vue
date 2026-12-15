<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import type { Teacher } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import UserAvatar from '../../components/UserAvatar.vue'
import { useAction, useFormat, useLoad } from '../../lib/use'
import { useCatalog } from '../../stores/catalog'

const { t } = useI18n()
const { label } = useCatalog()
const { price } = useFormat()
const { data, error, loading, reload } = useLoad(() => api<Teacher[]>('GET', '/admin/teachers'))
const action = useAction()

async function review(id: string, approve: boolean) {
  if (await action.run(() => api('POST', `/admin/teachers/${id}/review`, { approve }))) await reload()
}
</script>

<template>
  <PageHeader :title="t('nav.reviewProfiles')" :subtitle="t('admin.profilesIntro')" />
  <ErrorMessage :code="action.error.value" class="mb-4" />
  <StateBlock :loading="loading && !data" :error="error" :empty="!data?.length" :empty-text="t('admin.noPending')">
    <ul class="flex flex-col gap-4">
      <li v-for="teacher in data" :key="teacher.id" class="card flex flex-col gap-4 sm:flex-row">
        <UserAvatar :name="teacher.full_name" :src="teacher.photo_url" :alt="teacher.full_name" size="lg" />
        <div class="flex min-w-0 flex-1 flex-col gap-2">
          <div>
            <h2 class="text-lg font-bold" dir="auto">{{ teacher.full_name }}</h2>
            <p class="text-slate-600" dir="auto">{{ teacher.headline }}</p>
          </div>
          <div class="flex flex-wrap gap-2">
            <span v-for="subject in teacher.subjects" :key="subject" class="pill pill-brand">{{ label('subjects', subject) }}</span>
            <span class="pill pill-neutral">{{ price(teacher.price_millimes) }}</span>
            <span class="pill pill-neutral">{{ t('admin.experience', { years: teacher.experience_years }) }}</span>
          </div>
          <p class="whitespace-pre-line" dir="auto">{{ teacher.bio }}</p>
          <div>
            <p class="muted font-semibold">{{ t('admin.diplomas') }}</p>
            <p class="whitespace-pre-line text-sm text-slate-700" dir="auto">{{ teacher.diplomas }}</p>
          </div>
          <p v-if="teacher.video_url" dir="ltr" class="break-all text-sm"><a :href="teacher.video_url" target="_blank" rel="noopener noreferrer" class="text-brand-700 underline">{{ teacher.video_url }}</a></p>
          <div class="mt-1 flex flex-wrap gap-2">
            <button class="btn" :disabled="action.busy.value" @click="review(teacher.id, true)">{{ t('admin.approve') }}</button>
            <button class="btn-light" :disabled="action.busy.value" @click="review(teacher.id, false)">{{ t('admin.reject') }}</button>
          </div>
        </div>
      </li>
    </ul>
  </StateBlock>
</template>
