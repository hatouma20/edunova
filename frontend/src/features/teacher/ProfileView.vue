<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, ApiError } from '../../api/client'
import type { Teacher } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useAction, useLoad } from '../../lib/use'
import { useCatalog } from '../../stores/catalog'

const { t } = useI18n()
const { store, text } = useCatalog()
const status = ref<Teacher['status']>()
const saved = ref(false)
const name = ref('')
const photo = ref<string | null>(null)
const form = reactive({
  headline: '',
  bio: '',
  diplomas: '',
  experience_years: 0,
  subjects: [] as string[],
  levels: [] as string[],
  languages: ['ar'] as string[],
  price: 0,
  mode: 'online',
  governorate: '',
  video_url: '',
})

function fill(teacher: Teacher) {
  status.value = teacher.status
  name.value = teacher.full_name
  photo.value = teacher.photo_url
  for (const key of Object.keys(form) as (keyof typeof form)[]) {
    if (key in teacher) Object.assign(form, { [key]: teacher[key as keyof Teacher] ?? '' })
  }
  form.price = teacher.price_millimes / 1000
}

const { error, loading } = useLoad(async () => {
  try {
    fill(await api<Teacher>('GET', '/teacher/profile'))
  } catch (caught) {
    if (!(caught instanceof ApiError && caught.status === 404)) throw caught
  }
})

const action = useAction()

async function save() {
  saved.value = false
  const { price, governorate, video_url, ...rest } = form
  const body = {
    ...rest,
    price_millimes: Math.round(price * 1000),
    governorate: governorate || null,
    video_url: video_url || null,
  }
  saved.value = await action.run(async () => fill(await api<Teacher>('PUT', '/teacher/profile', body)))
}

const photoAction = useAction()
/** Même limite que le serveur, pour refuser avant l'envoi. */
const MAX_PHOTO = 5 * 1024 * 1024

async function upload(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  if (file.size > MAX_PHOTO) photoAction.error.value = 'image_too_large'
  else {
    await photoAction.run(async () => {
      // Sans recharger le formulaire : la saisie en cours est gardée.
      const teacher = await api<Teacher>('POST', '/teacher/profile/photo', file)
      photo.value = teacher.photo_url
      status.value = teacher.status
    })
  }
  input.value = '' // permet de rechoisir le même fichier après une erreur
}

async function removePhoto() {
  await photoAction.run(async () => {
    await api('DELETE', '/teacher/profile/photo')
    photo.value = null
  })
}
</script>

<template>
  <h1 class="title">{{ t('nav.profile') }}</h1>
  <StateBlock :loading="loading" :error="error">
    <p v-if="status" class="mb-4 rounded-lg bg-brand-50 p-3">{{ t(`profile.${status}`) }}</p>
    <section v-if="status" class="card mb-4 flex max-w-2xl flex-col gap-2">
      <div class="flex flex-wrap items-center gap-3">
        <img v-if="photo" :src="photo" :alt="name" class="h-24 w-24 rounded-full object-cover" />
        <button v-if="photo" type="button" data-test="remove-photo" class="btn-light" :disabled="photoAction.busy.value" @click="removePhoto">
          {{ t('profile.removePhoto') }}
        </button>
      </div>
      <label class="field">
        {{ t('profile.photo') }}
        <input type="file" accept="image/jpeg,image/png,image/webp" class="input" :disabled="photoAction.busy.value" @change="upload" />
      </label>
      <p class="text-sm text-slate-500">{{ t('profile.photoHint') }}</p>
      <ErrorMessage :code="photoAction.error.value" />
    </section>
    <form class="flex max-w-2xl flex-col gap-4" @submit.prevent="save">
      <label class="field">{{ t('profile.headline') }}<input v-model="form.headline" class="input" required minlength="3" maxlength="120" /></label>
      <label class="field">{{ t('teachers.about') }}<textarea v-model="form.bio" class="input" rows="4" maxlength="2000" /></label>
      <label class="field">{{ t('teachers.diplomas') }}<textarea v-model="form.diplomas" class="input" rows="2" maxlength="2000" /></label>
      <fieldset v-for="[key, group] in ([['subjects', 'subjects'], ['levels', 'levels']] as const)" :key="key" class="card">
        <legend class="px-1 text-sm font-medium">{{ t(`profile.${key}`) }}</legend>
        <div class="grid gap-1 sm:grid-cols-3">
          <label v-for="item in store.data[group]" :key="item.code" class="flex items-center gap-2 text-sm">
            <input v-model="form[key]" type="checkbox" :value="item.code" /> {{ text(item) }}
          </label>
        </div>
      </fieldset>
      <fieldset class="card">
        <legend class="px-1 text-sm font-medium">{{ t('profile.languages') }}</legend>
        <label v-for="code in ['ar', 'fr', 'en']" :key="code" class="me-4 inline-flex items-center gap-2 text-sm">
          <input v-model="form.languages" type="checkbox" :value="code" /> {{ t(`languages.${code}`) }}
        </label>
      </fieldset>
      <label class="field">{{ t('profile.experience') }}<input v-model.number="form.experience_years" type="number" min="0" max="60" class="input" required /></label>
      <label class="field">{{ t('profile.price') }}<input v-model.number="form.price" type="number" min="0" max="1000" step="0.5" class="input" required /></label>
      <label class="field">
        {{ t('teachers.mode') }}
        <select v-model="form.mode" class="input">
          <option v-for="code in ['online', 'in_person', 'both']" :key="code" :value="code">{{ t(`teachers.${code}`) }}</option>
        </select>
      </label>
      <label class="field">
        {{ t('teachers.governorate') }}
        <select v-model="form.governorate" class="input" :required="form.mode !== 'online'">
          <option value="">—</option>
          <option v-for="item in store.data.governorates" :key="item.code" :value="item.code">{{ text(item) }}</option>
        </select>
      </label>
      <label class="field">{{ t('profile.videoUrl') }}<input v-model="form.video_url" type="url" pattern="https://.*" class="input" /></label>
      <ErrorMessage :code="action.error.value" />
      <p v-if="saved" role="status" class="rounded-lg bg-emerald-50 p-3">{{ t('common.saved') }}</p>
      <button class="btn self-start" :disabled="action.busy.value">{{ t('common.save') }}</button>
    </form>
  </StateBlock>
</template>
