<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import StateBlock from '../../components/StateBlock.vue'
import { useFormat, useLoad } from '../../lib/use'

interface Notification {
  id: number
  type: string
  params: { at?: string; student?: string; title?: string }
  read: boolean
}

const { t } = useI18n()
const { date } = useFormat()
const { data, error, loading } = useLoad(async () => {
  const list = await api<{ items: Notification[]; unread: number }>('GET', '/notifications')
  if (list.unread) await api('POST', '/notifications/read')
  return list.items
})

const message = (n: Notification) =>
  t(`notifications.${n.type}`, { ...n.params, at: n.params.at ? date(n.params.at) : '' })
</script>

<template>
  <h1 class="title">{{ t('nav.notifications') }}</h1>
  <StateBlock :loading="loading" :error="error" :empty="!data?.length" :empty-text="t('notifications.empty')">
    <ul class="flex flex-col gap-2">
      <li v-for="item in data" :key="item.id" class="card" :class="{ 'bg-brand-50': !item.read }">{{ message(item) }}</li>
    </ul>
  </StateBlock>
</template>
