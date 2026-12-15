<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRoute } from 'vue-router'
import { api } from '../../api/client'
import type { Teacher } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import UserAvatar from '../../components/UserAvatar.vue'
import { subjectStyle } from '../../lib/subjects'
import { useFormat, useLoad } from '../../lib/use'
import { useCatalog } from '../../stores/catalog'

const { t } = useI18n()
const { store, label, text } = useCatalog()
const { price } = useFormat()
const { query: preset } = useRoute() // liens venant d'une page de niveau
const filters = reactive({
  subject: String(preset.subject ?? ''),
  level: String(preset.level ?? ''),
  language: '',
  governorate: '',
  mode: '',
  max: String(preset.max ?? ''),
})
const page = ref(1)

const { data, error, loading, reload } = useLoad(() => {
  const { max, ...rest } = filters
  const query = new URLSearchParams({ page: String(page.value) })
  for (const [key, value] of Object.entries(rest)) if (value) query.set(key, value)
  if (max) query.set('max_price_millimes', String(Math.round(Number(max) * 1000)))
  return api<{ items: Teacher[]; total: number; page_size: number }>('GET', `/teachers?${query}`)
})

function go(next: number) {
  page.value = next
  reload()
}
</script>

<template>
  <PageHeader :title="t('nav.teachers')" />
  <form class="card mb-6 grid gap-3 sm:grid-cols-3" @submit.prevent="go(1)">
    <label v-for="[key, group] in ([['subject', 'subjects'], ['level', 'levels'], ['governorate', 'governorates']] as const)" :key="key" class="field">
      {{ t(`teachers.${key}`) }}
      <select v-model="filters[key]" class="input">
        <option value="">{{ t('common.all') }}</option>
        <option v-for="item in store.data[group]" :key="item.code" :value="item.code">{{ text(item) }}</option>
      </select>
    </label>
    <label class="field">
      {{ t('teachers.language') }}
      <select v-model="filters.language" class="input">
        <option value="">{{ t('common.all') }}</option>
        <option v-for="code in ['ar', 'fr', 'en']" :key="code" :value="code">{{ t(`languages.${code}`) }}</option>
      </select>
    </label>
    <label class="field">
      {{ t('teachers.mode') }}
      <select v-model="filters.mode" class="input">
        <option value="">{{ t('common.all') }}</option>
        <option v-for="code in ['online', 'in_person']" :key="code" :value="code">{{ t(`teachers.${code}`) }}</option>
      </select>
    </label>
    <label class="field">
      {{ t('teachers.maxPrice') }}
      <input v-model="filters.max" type="number" min="0" step="1" class="input" />
    </label>
    <button class="btn sm:col-span-3">{{ t('common.search') }}</button>
  </form>

  <StateBlock :loading="loading" :error="error" :empty="!data?.items.length" :empty-text="t('teachers.noResults')">
    <ul class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      <li v-for="teacher in data!.items" :key="teacher.id" class="card card-link relative flex flex-col gap-3">
        <div class="flex items-center gap-3">
          <UserAvatar :name="teacher.full_name" :src="teacher.photo_url" :alt="teacher.full_name" />
          <div class="min-w-0">
            <RouterLink :to="`/teachers/${teacher.id}`" class="block truncate text-lg font-bold text-slate-900 after:absolute after:inset-0 hover:text-brand-700">
              {{ teacher.full_name }}
            </RouterLink>
            <p v-if="teacher.rating" class="text-sm text-slate-600"><span class="text-amber-500" aria-hidden="true">★</span> {{ teacher.rating }} ({{ teacher.review_count }})</p>
          </div>
        </div>
        <p class="line-clamp-2 text-slate-700">{{ teacher.headline }}</p>
        <div class="flex flex-wrap gap-1.5">
          <span v-for="subject in teacher.subjects" :key="subject" class="pill" :class="subjectStyle(subject).tint">
            <AppIcon :name="subjectStyle(subject).icon" class="size-3.5" />{{ label('subjects', subject) }}
          </span>
        </div>
        <p class="mt-auto flex items-center justify-between gap-2 border-t border-slate-100 pt-3">
          <span class="font-bold text-slate-900">{{ price(teacher.price_millimes) }} <span class="text-sm font-normal text-slate-600">{{ t('teachers.perHour') }}</span></span>
          <span class="pill pill-neutral">{{ t(`teachers.${teacher.mode}`) }}</span>
        </p>
      </li>
    </ul>
    <div class="mt-4 flex justify-center gap-2">
      <button v-if="page > 1" class="btn-light" @click="go(page - 1)">{{ t('common.previous') }}</button>
      <button v-if="page * data!.page_size < data!.total" class="btn-light" @click="go(page + 1)">{{ t('common.next') }}</button>
    </div>
  </StateBlock>
</template>
