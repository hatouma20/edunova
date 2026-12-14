<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRoute } from 'vue-router'
import { api } from '../../api/client'
import type { Teacher } from '../../api/types'
import StateBlock from '../../components/StateBlock.vue'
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
  max: '',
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
  <h1 class="title">{{ t('nav.teachers') }}</h1>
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
    <ul class="grid gap-4 sm:grid-cols-2">
      <li v-for="teacher in data!.items" :key="teacher.id" class="card">
        <img v-if="teacher.photo_url" :src="teacher.photo_url" :alt="teacher.full_name" loading="lazy" class="mb-2 h-16 w-16 rounded-full object-cover" />
        <RouterLink :to="`/teachers/${teacher.id}`" class="text-lg font-semibold text-brand-700">
          {{ teacher.full_name }}
        </RouterLink>
        <p>{{ teacher.headline }}</p>
        <p class="mt-2 text-sm text-slate-500">{{ teacher.subjects.map((s) => label('subjects', s)).join(' · ') }}</p>
        <p class="mt-2 font-medium">{{ price(teacher.price_millimes) }} {{ t('teachers.perHour') }}</p>
        <p v-if="teacher.rating" class="text-sm">★ {{ teacher.rating }} ({{ teacher.review_count }})</p>
      </li>
    </ul>
    <div class="mt-4 flex justify-center gap-2">
      <button v-if="page > 1" class="btn-light" @click="go(page - 1)">{{ t('common.previous') }}</button>
      <button v-if="page * data!.page_size < data!.total" class="btn-light" @click="go(page + 1)">{{ t('common.next') }}</button>
    </div>
  </StateBlock>
</template>
