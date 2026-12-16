<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import type { Attachment } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import { formatKilobytes } from '../../lib/format'
import { useAction } from '../../lib/use'

/** Même limite que le serveur, pour refuser avant l'envoi. */
const MAX_SIZE = 5 * 1024 * 1024

const props = defineProps<{ files: Attachment[]; uploadTo?: string }>()
const { t, locale } = useI18n()
const list = ref([...props.files])
const action = useAction()

async function upload(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  if (file.size > MAX_SIZE) action.error.value = 'file_too_large'
  else {
    await action.run(async () => {
      const path = `/teacher/lessons/${props.uploadTo}/attachments?filename=${encodeURIComponent(file.name)}`
      list.value.push(await api<Attachment>('POST', path, file))
    })
  }
  input.value = '' // permet de rechoisir le même fichier après une erreur
}

async function remove(id: string) {
  await action.run(async () => {
    await api('DELETE', `/teacher/attachments/${id}`)
    list.value = list.value.filter((file) => file.id !== id)
  })
}
</script>

<template>
  <section v-if="list.length || uploadTo" class="mt-4 flex flex-col gap-2" data-test="lesson-files">
    <h2 class="font-semibold">{{ t('courses.files') }}</h2>
    <ul v-if="list.length" class="flex flex-col gap-2">
      <li v-for="file in list" :key="file.id" class="card flex flex-wrap items-center justify-between gap-2">
        <a v-if="file.filename.endsWith('.pdf')" :href="`/api/v1/attachments/${file.id}?view=true`" target="_blank" rel="noopener" class="break-all text-brand-700 underline" dir="auto">{{ file.filename }}</a>
        <span v-else class="break-all" dir="auto">{{ file.filename }}</span>
        <span class="flex items-center gap-3 text-sm text-slate-500">
          {{ formatKilobytes(file.size, locale) }}
          <a :href="`/api/v1/attachments/${file.id}`" download class="text-brand-700 underline">{{ t('resources.download') }}</a>
        </span>
        <button v-if="uploadTo" type="button" data-test="remove-file" class="btn-light" :disabled="action.busy.value" @click="remove(file.id)">
          {{ t('courses.delete') }}
        </button>
      </li>
    </ul>
    <label v-if="uploadTo" class="field">
      {{ t('courses.addFile') }}
      <input type="file" accept="application/pdf,.pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,.docx" class="input" :disabled="action.busy.value" @change="upload" />
    </label>
    <ErrorMessage :code="action.error.value" />
  </section>
</template>
