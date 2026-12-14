<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import type { User } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useAction, useLoad } from '../../lib/use'

const { t, locale } = useI18n()
const empty = { full_name: '', username: '', password: '', birth_date: '' }
const form = reactive({ ...empty })
const reset = reactive({ id: '', password: '' })
const saved = ref(false)
const { data, error, loading, reload } = useLoad(() => api<User[]>('GET', '/family/children'))
const action = useAction()

async function add() {
  if (await action.run(() => api('POST', '/family/children', { ...form, locale: locale.value }))) {
    Object.assign(form, empty)
    await reload()
  }
}

async function changePassword() {
  const url = `/family/children/${reset.id}/password`
  saved.value = await action.run(() => api('POST', url, { new_password: reset.password }))
  if (saved.value) Object.assign(reset, { id: '', password: '' })
}
</script>

<template>
  <h1 class="title">{{ t('nav.children') }}</h1>
  <ErrorMessage :code="action.error.value" class="mb-4" />
  <p v-if="saved" role="status" class="mb-4 rounded-lg bg-emerald-50 p-3">{{ t('common.saved') }}</p>
  <StateBlock :loading="loading && !data" :error="error" :empty="!data?.length" :empty-text="t('children.empty')">
    <ul class="flex flex-col gap-2">
      <li v-for="child in data" :key="child.id" class="card flex flex-wrap items-center justify-between gap-2">
        <span>{{ child.full_name }} · {{ child.username }}</span>
        <span class="flex flex-wrap gap-2">
          <a :href="`/api/v1/family/children/${child.id}/export`" download class="btn-light">{{ t('privacy.childData') }}</a>
          <button class="btn-light" @click="reset.id = child.id">{{ t('children.resetPassword') }}</button>
        </span>
        <form v-if="reset.id === child.id" class="flex w-full flex-wrap gap-2" @submit.prevent="changePassword">
          <input v-model="reset.password" type="password" class="input" required minlength="10" autocomplete="new-password" :aria-label="t('auth.newPassword')" />
          <button class="btn">{{ t('common.save') }}</button>
        </form>
      </li>
    </ul>
  </StateBlock>
  <form class="card mt-6 flex max-w-md flex-col gap-3" @submit.prevent="add">
    <h2 class="font-semibold">{{ t('children.add') }}</h2>
    <label class="field">{{ t('auth.fullName') }}<input v-model="form.full_name" class="input" required minlength="2" /></label>
    <label class="field">
      {{ t('auth.username') }}
      <input v-model="form.username" class="input" dir="ltr" required pattern="[a-zA-Z0-9_.\-]{3,32}" autocomplete="off" />
      <span class="font-normal text-slate-500">{{ t('children.hint') }}</span>
    </label>
    <label class="field">{{ t('auth.birthDate') }}<input v-model="form.birth_date" type="date" class="input" required /></label>
    <label class="field">
      {{ t('auth.password') }}
      <input v-model="form.password" type="password" class="input" required minlength="10" autocomplete="new-password" />
      <span class="font-normal text-slate-500">{{ t('auth.passwordHint') }}</span>
    </label>
    <button class="btn" :disabled="action.busy.value">{{ t('children.add') }}</button>
  </form>
</template>
