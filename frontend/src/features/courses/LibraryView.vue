<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { LibraryItem } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useAction, useLoad } from '../../lib/use'
import { useCatalog } from '../../stores/catalog'

const { t } = useI18n()
const { store, label, text } = useCatalog()
const level = ref('')
const subject = ref('')
const { data, error, loading } = useLoad(() => api<LibraryItem[]>('GET', '/teacher/library'))
const action = useAction()
const shown = computed(() =>
  (data.value ?? []).filter(
    (item) => (!level.value || item.level === level.value) && (!subject.value || item.subject === subject.value),
  ),
)

async function add(item: LibraryItem) {
  await action.run(async () => {
    const added = await api<{ course_id: string }>('POST', '/teacher/library', { title: item.title })
    item.course_id = added.course_id
  })
}
</script>

<template>
  <h1 class="title">{{ t('library.title') }}</h1>
  <p class="mb-4 rounded-lg bg-amber-50 p-3">{{ t('library.review') }}</p>
  <div class="card mb-6 grid gap-3 sm:grid-cols-2">
    <label class="field">
      {{ t('teachers.level') }}
      <select v-model="level" name="level" class="input">
        <option value="">{{ t('common.all') }}</option>
        <option v-for="item in store.data.levels" :key="item.code" :value="item.code">{{ text(item) }}</option>
      </select>
    </label>
    <label class="field">
      {{ t('teachers.subject') }}
      <select v-model="subject" name="subject" class="input">
        <option value="">{{ t('common.all') }}</option>
        <option v-for="item in store.data.subjects" :key="item.code" :value="item.code">{{ text(item) }}</option>
      </select>
    </label>
  </div>
  <ErrorMessage :code="action.error.value" class="mb-3" />
  <StateBlock :loading="loading" :error="error" :empty="!shown.length" :empty-text="t('courses.empty')">
    <ul class="grid gap-4 sm:grid-cols-2">
      <li v-for="item in shown" :key="item.title" class="card flex flex-col items-start gap-2" :dir="item.language === 'ar' ? 'rtl' : 'ltr'">
        <h2 class="text-lg font-semibold">{{ item.title }}</h2>
        <p>{{ item.description }}</p>
        <p class="text-sm text-slate-500">
          {{ label('subjects', item.subject) }} · {{ label('levels', item.level) }}<template v-if="item.track"> · {{ label('tracks', item.track) }}</template> · {{ t('library.lessons', { count: item.lessons }) }}
        </p>
        <RouterLink v-if="item.course_id" :to="`/teacher/courses/${item.course_id}`" class="text-brand-700 underline">{{ t('library.open') }}</RouterLink>
        <button v-else type="button" class="btn" data-test="add" :disabled="action.busy.value" @click="add(item)">{{ t('library.add') }}</button>
      </li>
    </ul>
  </StateBlock>
</template>
