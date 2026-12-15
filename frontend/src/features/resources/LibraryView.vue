<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { Resource, ResourceKind, ResourcePage } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useAction, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import { useCatalog } from '../../stores/catalog'
import LevelPicker from './LevelPicker.vue'
import ResourceCard from './ResourceCard.vue'

const { t } = useI18n()
const auth = useAuthStore()
const { store, label, text } = useCatalog()
const isStudent = computed(() => auth.user?.role === 'student')
const isAdmin = computed(() => auth.user?.role === 'admin' || auth.user?.role === 'super_admin')
const canPublish = computed(() => isAdmin.value || auth.user?.role === 'teacher')
/** Un élève qui a choisi sa classe ne voit que celle-ci ; le serveur l'impose aussi. */
const locked = computed(() => (isStudent.value ? auth.user?.level : null))
const needsLevel = computed(() => isStudent.value && !auth.user?.level)

const kind = ref<ResourceKind | ''>('')
const filters = reactive({ level: '', subject: '', by: '', q: '' })
const page = ref(1)
const mine = ref(false)
const action = useAction()

const { data, error, loading, reload } = useLoad(() => {
  const query = new URLSearchParams({ page: String(page.value) })
  if (kind.value) query.set('kind', kind.value)
  if (mine.value) query.set('mine', 'true')
  for (const [key, value] of Object.entries(filters)) if (value) query.set(key, value)
  return api<ResourcePage>('GET', `/resources?${query}`)
})
watch([kind, mine, () => auth.user?.level], () => go(1))
function go(next: number) {
  page.value = next
  reload()
}

const tabs = computed(() => {
  const counts = data.value?.counts
  const total = counts ? counts.document + counts.book + counts.video : 0
  return [
    { value: '' as const, label: t('resources.tabAll'), count: total },
    { value: 'video' as const, label: t('resources.tabVideo'), count: counts?.video ?? 0 },
    { value: 'book' as const, label: t('resources.tabBook'), count: counts?.book ?? 0 },
    { value: 'document' as const, label: t('resources.tabDocument'), count: counts?.document ?? 0 },
  ]
})

async function toggleHidden(item: Resource) {
  if (await action.run(() => api('POST', `/resources/${item.id}/hidden`, { hidden: !item.hidden }))) reload()
}
async function remove(item: Resource) {
  if (await action.run(() => api('DELETE', `/resources/${item.id}`))) reload()
}
</script>

<template>
  <PageHeader :title="t('resources.title')" :subtitle="t('resources.intro')">
    <RouterLink v-if="canPublish" to="/library/publish" class="btn">{{ t('resources.publish') }}</RouterLink>
  </PageHeader>

  <div v-if="needsLevel" class="card mb-6"><LevelPicker /></div>

  <form class="card mb-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4" @submit.prevent="go(1)">
    <label class="field">
      {{ t('resources.search') }}
      <input v-model="filters.q" type="search" class="input" maxlength="80" />
    </label>
    <label class="field">
      {{ t('resources.subject') }}
      <select v-model="filters.subject" class="input">
        <option value="">{{ t('resources.all') }}</option>
        <option v-for="item in store.data.subjects" :key="item.code" :value="item.code">{{ text(item) }}</option>
      </select>
    </label>
    <label v-if="!locked" class="field">
      {{ t('resources.level') }}
      <select v-model="filters.level" class="input">
        <option value="">{{ t('resources.all') }}</option>
        <option v-for="item in store.data.levels" :key="item.code" :value="item.code">{{ text(item) }}</option>
      </select>
    </label>
    <label class="field">
      {{ t('resources.by') }}
      <select v-model="filters.by" class="input">
        <option value="">{{ t('resources.all') }}</option>
        <option value="admin">{{ t('resources.admin') }}</option>
        <option value="teacher">{{ t('resources.teacher') }}</option>
      </select>
    </label>
    <button class="btn sm:col-span-2 lg:col-span-4">{{ t('common.search') }}</button>
  </form>

  <p v-if="locked" class="mb-4 flex flex-wrap items-center gap-2">
    <span class="pill pill-brand"><span aria-hidden="true">🔒</span> {{ t('resources.locked', { level: label('levels', locked) }) }}</span>
    <span class="muted">{{ t('resources.lockedHint') }}</span>
  </p>

  <div class="mb-4 flex flex-wrap items-center gap-2" role="tablist">
    <button v-for="tab in tabs" :key="tab.value" type="button" role="tab" :aria-selected="kind === tab.value" class="rounded-full px-4 py-2 text-sm font-semibold transition" :class="kind === tab.value ? 'bg-brand-600 text-white' : 'bg-surface text-slate-600 ring-1 ring-slate-200 hover:ring-brand-600'" @click="kind = tab.value">
      {{ tab.label }} <span dir="ltr">· {{ tab.count }}</span>
    </button>
    <label v-if="canPublish" class="ms-auto flex items-center gap-2 text-sm font-medium">
      <input v-model="mine" type="checkbox" /> {{ t('resources.mine') }}
    </label>
  </div>

  <ErrorMessage :code="action.error.value" class="mb-4" />
  <StateBlock :loading="loading && !data" :error="error" :empty="!data?.items.length" :empty-text="t('resources.empty')">
    <ul class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
      <li v-for="item in data!.items" :key="item.id">
        <ResourceCard :item="item" :manage="isAdmin || item.mine" class="h-full" @hide="toggleHidden" @remove="remove" />
      </li>
    </ul>
    <div class="mt-4 flex justify-center gap-2">
      <button v-if="page > 1" class="btn-light" @click="go(page - 1)">{{ t('common.previous') }}</button>
      <button v-if="page * data!.page_size < data!.total" class="btn-light" @click="go(page + 1)">{{ t('common.next') }}</button>
    </div>
  </StateBlock>
</template>
