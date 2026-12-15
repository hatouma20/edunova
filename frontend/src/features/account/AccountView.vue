<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { api } from '../../api/client'
import ErrorMessage from '../../components/ErrorMessage.vue'
import PageHeader from '../../components/PageHeader.vue'
import UserAvatar from '../../components/UserAvatar.vue'
import { useAction } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import LevelPicker from '../resources/LevelPicker.vue'
import EmailSection from './EmailSection.vue'

const { t } = useI18n()
const auth = useAuthStore()
const router = useRouter()
const deleting = ref(false)
const password = ref('')
const removal = useAction()

async function deleteAccount() {
  if (!(await removal.run(() => api('POST', '/auth/delete-account', { password: password.value })))) return
  await auth.logout()
  router.push('/')
}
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
  <PageHeader :title="t('nav.account')" />
  <p v-if="auth.user?.must_change_password" role="alert" class="mb-4 rounded-lg bg-amber-50 p-3">{{ t('auth.mustChangePassword') }}</p>
  <div v-if="auth.user" class="card mb-6 flex items-center gap-4">
    <UserAvatar :name="auth.user.full_name" size="md" />
    <div class="min-w-0">
      <p class="truncate text-lg font-bold" dir="auto">{{ auth.user.full_name }}</p>
      <p class="muted truncate" dir="auto">{{ auth.user.email ?? auth.user.username }}</p>
    </div>
    <span class="pill pill-brand ms-auto">{{ t(`roles.${auth.user.role}`) }}</span>
  </div>

  <div class="grid items-start gap-6 lg:grid-cols-2">
    <div class="flex flex-col gap-6">
      <form class="card flex flex-col gap-3" @submit.prevent="save">
        <h2 class="font-semibold">{{ t('auth.changePassword') }}</h2>
        <label class="field">{{ t('auth.currentPassword') }}<input v-model="form.current_password" type="password" class="input" required autocomplete="current-password" /></label>
        <label class="field">{{ t('auth.newPassword') }}<input v-model="form.new_password" type="password" class="input" required minlength="10" autocomplete="new-password" /></label>
        <ErrorMessage :code="action.error.value" />
        <p v-if="saved" role="status" class="rounded-lg bg-emerald-50 p-3">{{ t('common.saved') }}</p>
        <button class="btn" :disabled="action.busy.value">{{ t('common.save') }}</button>
      </form>
      <section v-if="auth.user?.role === 'student'" class="card"><LevelPicker /></section>
      <EmailSection />
    </div>

    <div class="flex flex-col gap-6">
      <section class="card">
        <h2 class="font-semibold">{{ t('privacy.title') }}</h2>
        <p class="my-2 text-sm text-slate-600">{{ t('privacy.hint') }}</p>
        <a href="/api/v1/auth/export" download class="btn-light inline-block">{{ t('privacy.download') }}</a>
      </section>

      <section v-if="auth.user && !['admin', 'super_admin'].includes(auth.user.role)" class="card">
        <h2 class="font-semibold">{{ t('deletion.title') }}</h2>
        <p v-if="auth.user.role === 'teacher'" class="mt-2 text-sm">{{ t('deletion.teacher') }}</p>
        <p v-else-if="auth.user.is_minor" class="mt-2 text-sm">{{ t('deletion.minor') }}</p>
        <button v-else-if="!deleting" type="button" class="btn-light mt-2 text-red-700" data-test="delete-account" @click="deleting = true">
          {{ t('deletion.title') }}
        </button>
        <form v-else class="mt-2 flex flex-col gap-3" data-test="delete-form" @submit.prevent="deleteAccount">
          <p role="alert" class="rounded-lg bg-amber-50 p-3 text-sm">
            {{ t('deletion.warning') }} <template v-if="auth.user.role === 'parent'">{{ t('deletion.children') }}</template>
          </p>
          <label class="field">{{ t('auth.password') }}<input v-model="password" type="password" class="input" required autocomplete="current-password" /></label>
          <ErrorMessage :code="removal.error.value" />
          <button class="btn bg-red-700" :disabled="removal.busy.value">{{ t('deletion.confirm') }}</button>
        </form>
      </section>
    </div>
  </div>
</template>
