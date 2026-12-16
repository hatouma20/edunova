<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import AppIcon from '../../components/AppIcon.vue'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useFormat, useLoad } from '../../lib/use'
import { useCatalog } from '../../stores/catalog'

interface Notification {
  id: number
  type: string
  params: { at?: string; student?: string; title?: string; subject?: string; teacher?: string }
  read: boolean
}

const { t } = useI18n()
const { date } = useFormat()
const { label } = useCatalog()
const { data, error, loading } = useLoad(async () => {
  const list = await api<{ items: Notification[]; unread: number }>('GET', '/notifications')
  if (list.unread) await api('POST', '/notifications/read')
  return list.items
})

const message = (n: Notification) =>
  t(`notifications.${n.type}`, { ...n.params, at: n.params.at ? date(n.params.at) : '', subject: n.params.subject ? label('subjects', n.params.subject) : '' })
</script>

<template>
  <PageHeader :title="t('nav.notifications')" />
  <StateBlock :loading="loading" :error="error" :empty="!data?.length" :empty-text="t('notifications.empty')">
    <ul class="flex flex-col gap-2">
      <li v-for="item in data" :key="item.id" class="card flex items-start gap-3 p-4" :class="{ 'border-brand-300 bg-brand-50': !item.read }">
        <span class="grid size-9 shrink-0 place-items-center rounded-xl bg-surface text-brand-700 shadow-sm"><AppIcon name="bell" class="size-5" /></span>
        <p class="pt-1" dir="auto">{{ message(item) }}</p>
      </li>
    </ul>
  </StateBlock>
</template>
