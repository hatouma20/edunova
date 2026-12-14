<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import type { User } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useAction, useLoad } from '../../lib/use'

const { t } = useI18n()
const page = ref(1)
const { data, error, loading, reload } = useLoad(() =>
  api<{ items: User[]; total: number; page_size: number }>('GET', `/admin/users?page=${page.value}`),
)
const action = useAction()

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
        <button class="btn-light" @click="toggle(user)">{{ t(user.is_active ? 'admin.suspend' : 'admin.activate') }}</button>
      </li>
    </ul>
    <div class="mt-4 flex justify-center gap-2">
      <button v-if="page > 1" class="btn-light" @click="go(page - 1)">{{ t('common.previous') }}</button>
      <button v-if="data && page * data.page_size < data.total" class="btn-light" @click="go(page + 1)">{{ t('common.next') }}</button>
    </div>
  </StateBlock>
</template>
