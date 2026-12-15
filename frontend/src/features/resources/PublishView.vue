<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { ApiError, api } from '../../api/client'
import type { Resource } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import PageHeader from '../../components/PageHeader.vue'
import { useAction } from '../../lib/use'
import { useCatalog } from '../../stores/catalog'

/** Même limite que le serveur, pour refuser avant l'envoi. */
const MAX_SIZE = 20 * 1024 * 1024
const { t } = useI18n()
const { store, text } = useCatalog()
const empty = { kind: 'document', title: '', description: '', subject: '', level: '', url: '' }
const form = reactive({ ...empty })
const file = ref<File>()
const input = ref<HTMLInputElement>()
const done = ref(false)
const action = useAction()

function pick(event: Event) {
  file.value = (event.target as HTMLInputElement).files?.[0]
}

async function submit() {
  done.value = false
  const ok = await action.run(async () => {
    const base = { title: form.title, subject: form.subject, level: form.level }
    if (form.kind === 'video') {
      await api<Resource>('POST', '/resources/videos', { ...base, description: form.description || null, url: form.url })
      return
    }
    if (!file.value) return
    if (file.value.size > MAX_SIZE) throw new ApiError('resource_too_large', 0)
    const query = new URLSearchParams({ ...base, kind: form.kind, filename: file.value.name })
    if (form.description) query.set('description', form.description)
    await api<Resource>('POST', `/resources/files?${query}`, file.value)
  })
  if (!ok) return
  Object.assign(form, empty)
  file.value = undefined
  if (input.value) input.value.value = ''
  done.value = true
}
</script>

<template>
  <PageHeader :title="t('resources.publish')">
    <RouterLink to="/library" class="btn-light">{{ t('resources.back') }}</RouterLink>
  </PageHeader>
  <form class="card flex max-w-2xl flex-col gap-4" @submit.prevent="submit">
    <label class="field">
      {{ t('resources.formKind') }}
      <select v-model="form.kind" class="input" name="kind">
        <option value="document">{{ t('resources.kindDocument') }}</option>
        <option value="book">{{ t('resources.kindBook') }}</option>
        <option value="video">{{ t('resources.kindVideo') }}</option>
      </select>
    </label>
    <label class="field">{{ t('resources.formTitle') }}<input v-model="form.title" class="input" required minlength="3" maxlength="160" /></label>
    <label class="field">{{ t('resources.formDescription') }}<textarea v-model="form.description" class="input" rows="3" maxlength="500" /></label>
    <div class="grid gap-4 sm:grid-cols-2">
      <label class="field">
        {{ t('resources.subject') }}
        <select v-model="form.subject" class="input" required>
          <option value="" disabled>–</option>
          <option v-for="item in store.data.subjects" :key="item.code" :value="item.code">{{ text(item) }}</option>
        </select>
      </label>
      <label class="field">
        {{ t('resources.level') }}
        <select v-model="form.level" class="input" required>
          <option value="" disabled>–</option>
          <option v-for="item in store.data.levels" :key="item.code" :value="item.code">{{ text(item) }}</option>
        </select>
      </label>
    </div>
    <label v-if="form.kind === 'video'" class="field">
      {{ t('resources.formUrl') }}
      <input v-model="form.url" type="url" class="input" dir="ltr" required pattern="https://.*" maxlength="500" />
      <span class="font-normal text-slate-500">{{ t('resources.urlHint') }}</span>
    </label>
    <label v-else class="field">
      {{ t('resources.formFile') }}
      <input ref="input" type="file" accept="application/pdf,.pdf" class="input" required @change="pick" />
      <span class="font-normal text-slate-500">{{ t('resources.fileHint') }}</span>
    </label>
    <ErrorMessage :code="action.error.value" />
    <p v-if="done" role="status" class="rounded-lg bg-emerald-50 p-3">{{ t('resources.published') }}</p>
    <button class="btn" :disabled="action.busy.value">{{ t('resources.submit') }}</button>
  </form>
</template>
