<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import type { User } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useAction, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'

const { t } = useI18n()
const page = ref(1)
const { data, error, loading, reload } = useLoad(() =>
  api<{ items: User[]; total: number; page_size: number }>('GET', `/admin/users?page=${page.value}`),
)
const action = useAction()
const auth = useAuthStore()
// Deux clics : remplacer un mot de passe empêche la personne d'utiliser l'ancien.
const asking = ref('')
const temporary = ref({ id: '', password: '' })

async function resetPassword(user: User) {
  await action.run(async () => {
    const { password } = await api<{ password: string }>('POST', `/admin/users/${user.id}/password`)
    temporary.value = { id: user.id, password }
  })
  asking.value = ''
}

// La suppression d'un enseignant montre d'abord ce qui disparaîtra avec lui.
const impact = ref<{ id: string; courses: number; students: number; bookings: number }>()

async function askDeletion(user: User) {
  await action.run(async () => {
    const counts = await api<{ courses: number; students: number; bookings: number }>('GET', `/admin/users/${user.id}/deletion`)
    impact.value = { id: user.id, ...counts }
  })
}

async function deleteTeacher(user: User) {
  if (await action.run(() => api('DELETE', `/admin/users/${user.id}`))) await reload()
  impact.value = undefined
}

async function toggle(user: User) {
  const body = { is_active: !user.is_active }
  if (await action.run(() => api('PATCH', `/admin/users/${user.id}`, body))) await reload()
}

function go(next: number) {
  page.value = next
  reload()
}
</script>

<template>
  <h1 class="title">{{ t('nav.users') }}</h1>
  <ErrorMessage :code="action.error.value" class="mb-4" />
  <StateBlock :loading="loading && !data" :error="error">
    <ul class="flex flex-col gap-2">
      <li v-for="user in data?.items" :key="user.id" class="card flex flex-wrap items-center justify-between gap-2">
        <span>
          {{ user.full_name }} · {{ user.email ?? user.username }} · {{ t(`roles.${user.role}`) }}
          <strong v-if="!user.is_active"> · {{ t('admin.suspended') }}</strong>
        </span>
        <span v-if="user.id !== auth.user?.id" class="flex flex-wrap gap-2">
          <button v-if="asking === user.id" class="btn" :data-test="`confirm-reset-${user.id}`" :disabled="action.busy.value" @click="resetPassword(user)">{{ t('admin.confirmReset') }}</button>
          <button v-else class="btn-light" :data-test="`reset-${user.id}`" @click="asking = user.id">{{ t('admin.resetPassword') }}</button>
          <button class="btn-light" @click="toggle(user)">{{ t(user.is_active ? 'admin.suspend' : 'admin.activate') }}</button>
          <button v-if="user.role === 'teacher'" class="btn-light text-red-700" :data-test="`delete-${user.id}`" @click="askDeletion(user)">{{ t('deletion.account') }}</button>
        </span>
        <div v-if="impact?.id === user.id" role="alert" class="flex w-full flex-col gap-2 rounded-lg bg-amber-50 p-3">
          <p>{{ t('deletion.impact', impact) }}</p>
          <button class="btn self-start bg-red-700" :data-test="`confirm-delete-${user.id}`" :disabled="action.busy.value" @click="deleteTeacher(user)">{{ t('deletion.confirm') }}</button>
        </div>
        <p v-if="temporary.id === user.id" role="status" class="w-full rounded-lg bg-amber-50 p-3" data-test="temporary-password">
          {{ t('admin.temporaryPassword') }} <code dir="ltr" class="select-all font-semibold">{{ temporary.password }}</code>
        </p>
      </li>
    </ul>
    <div class="mt-4 flex justify-center gap-2">
      <button v-if="page > 1" class="btn-light" @click="go(page - 1)">{{ t('common.previous') }}</button>
      <button v-if="data && page * data.page_size < data.total" class="btn-light" @click="go(page + 1)">{{ t('common.next') }}</button>
    </div>
  </StateBlock>
</template>
