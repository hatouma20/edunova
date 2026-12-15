<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useFormat, useLoad } from '../../lib/use'

interface Entry {
  id: number
  action: string
  actor_name: string | null
  target_name: string | null
  created_at: string
}

const { t, te } = useI18n()
const { date } = useFormat()
const page = ref(1)
const { data, error, loading, reload } = useLoad(() =>
  api<{ items: Entry[]; total: number; page_size: number }>('GET', `/admin/audit?page=${page.value}`),
)

/** Les actions connues sont traduites ; une action inconnue s'affiche telle quelle plutôt que de disparaître. */
const label = (action: string) => (te(`audit.actions.${action.replace(/\./g, '_')}`) ? t(`audit.actions.${action.replace(/\./g, '_')}`) : action)

function go(next: number) {
  page.value = next
  reload()
}
</script>

<template>
  <PageHeader :title="t('nav.audit')" :subtitle="t('audit.intro')" />
  <StateBlock :loading="loading && !data" :error="error" :empty="!!data && !data.items.length" :empty-text="t('audit.empty')">
    <ul class="flex flex-col gap-2">
      <li v-for="entry in data?.items" :key="entry.id" class="card flex flex-wrap items-center justify-between gap-2 p-4">
        <div class="min-w-0">
          <p class="font-semibold">{{ label(entry.action) }}</p>
          <p class="muted" dir="auto">
            <span v-if="entry.actor_name">{{ t('audit.by', { name: entry.actor_name }) }}</span>
            <span v-else>{{ t('audit.system') }}</span>
            <span v-if="entry.target_name"> · {{ t('audit.on', { name: entry.target_name }) }}</span>
          </p>
        </div>
        <span class="muted">{{ date(entry.created_at) }}</span>
      </li>
    </ul>
    <div class="mt-4 flex justify-center gap-2">
      <button v-if="page > 1" class="btn-light" @click="go(page - 1)">{{ t('common.previous') }}</button>
      <button v-if="data && page * data.page_size < data.total" class="btn-light" @click="go(page + 1)">{{ t('common.next') }}</button>
    </div>
  </StateBlock>
</template>
