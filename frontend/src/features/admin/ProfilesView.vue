<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import type { Teacher } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import StateBlock from '../../components/StateBlock.vue'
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
  <h1 class="title">{{ t('nav.reviewProfiles') }}</h1>
  <ErrorMessage :code="action.error.value" class="mb-4" />
  <StateBlock :loading="loading && !data" :error="error" :empty="!data?.length" :empty-text="t('admin.noPending')">
    <ul class="flex flex-col gap-3">
      <li v-for="teacher in data" :key="teacher.id" class="card flex flex-col gap-1">
        <img v-if="teacher.photo_url" :src="teacher.photo_url" :alt="teacher.full_name" class="h-32 w-32 rounded-lg object-cover" />
        <p class="font-semibold">{{ teacher.full_name }} — {{ teacher.headline }}</p>
        <p class="text-sm">{{ teacher.subjects.map((s) => label('subjects', s)).join(' · ') }} · {{ price(teacher.price_millimes) }}</p>
        <p class="whitespace-pre-line">{{ teacher.bio }}</p>
        <p class="whitespace-pre-line text-sm text-slate-600">{{ teacher.diplomas }}</p>
        <p v-if="teacher.video_url" dir="ltr" class="break-all text-sm">{{ teacher.video_url }}</p>
        <div class="flex gap-2">
          <button class="btn" @click="review(teacher.id, true)">{{ t('admin.approve') }}</button>
          <button class="btn-light" @click="review(teacher.id, false)">{{ t('admin.reject') }}</button>
        </div>
      </li>
    </ul>
  </StateBlock>
</template>
