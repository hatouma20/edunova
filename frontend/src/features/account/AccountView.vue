<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import ErrorMessage from '../../components/ErrorMessage.vue'
import { useAction } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'

const { t } = useI18n()
const auth = useAuthStore()
const form = reactive({ current_password: '', new_password: '' })
const saved = ref(false)
const action = useAction()

async function save() {
  saved.value = await action.run(() => api('POST', '/auth/password', { ...form }))
  if (!saved.value) return
  Object.assign(form, { current_password: '', new_password: '' })
  if (auth.user) auth.user.must_change_password = false
}
</script>

<template>
  <h1 class="title">{{ t('nav.account') }}</h1>
  <p v-if="auth.user?.must_change_password" role="alert" class="mb-4 max-w-sm rounded-lg bg-amber-50 p-3">{{ t('auth.mustChangePassword') }}</p>
  <form class="card flex max-w-sm flex-col gap-3" @submit.prevent="save">
    <h2 class="font-semibold">{{ t('auth.changePassword') }}</h2>
    <label class="field">{{ t('auth.currentPassword') }}<input v-model="form.current_password" type="password" class="input" required autocomplete="current-password" /></label>
    <label class="field">{{ t('auth.newPassword') }}<input v-model="form.new_password" type="password" class="input" required minlength="10" autocomplete="new-password" /></label>
    <ErrorMessage :code="action.error.value" />
    <p v-if="saved" role="status" class="rounded-lg bg-emerald-50 p-3">{{ t('common.saved') }}</p>
    <button class="btn" :disabled="action.busy.value">{{ t('common.save') }}</button>
  </form>
  <section class="card mt-6 max-w-sm">
    <h2 class="font-semibold">{{ t('privacy.title') }}</h2>
    <p class="my-2 text-sm text-slate-600">{{ t('privacy.hint') }}</p>
    <a href="/api/v1/auth/export" download class="btn-light inline-block">{{ t('privacy.download') }}</a>
  </section>
</template>
