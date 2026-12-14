<script setup lang="ts">
import { reactive } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Course } from '../../api/types'
import { useCatalog } from '../../stores/catalog'

const props = defineProps<{ course?: Course; submitLabel: string }>()
const emit = defineEmits<{ save: [body: object] }>()
const { t } = useI18n()
const { store, text } = useCatalog()
const form = reactive({
  title: props.course?.title ?? '',
  description: props.course?.description ?? '',
  subject: props.course?.subject ?? '',
  level: props.course?.level ?? '',
  language: props.course?.language ?? 'ar',
})
</script>

<template>
  <form class="card grid gap-3 sm:grid-cols-3" @submit.prevent="emit('save', { ...form })">
    <label class="field sm:col-span-3">{{ t('courses.title') }}<input v-model="form.title" class="input" dir="auto" required minlength="3" maxlength="160" /></label>
    <label class="field sm:col-span-3">{{ t('courses.description') }}<textarea v-model="form.description" class="input" dir="auto" rows="2" maxlength="2000" /></label>
    <label v-for="[key, group] in ([['subject', 'subjects'], ['level', 'levels']] as const)" :key="key" class="field">
      {{ t(`teachers.${key}`) }}
      <select v-model="form[key]" class="input" required>
        <option v-for="item in store.data[group]" :key="item.code" :value="item.code">{{ text(item) }}</option>
      </select>
    </label>
    <label class="field">
      {{ t('teachers.language') }}
      <select v-model="form.language" class="input">
        <option v-for="code in ['ar', 'fr', 'en']" :key="code" :value="code">{{ t(`languages.${code}`) }}</option>
      </select>
    </label>
    <button class="btn sm:col-span-3">{{ submitLabel }}</button>
  </form>
</template>
