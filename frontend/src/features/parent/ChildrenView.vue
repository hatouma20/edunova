<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import type { User } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import UserAvatar from '../../components/UserAvatar.vue'
import { useAction, useLoad } from '../../lib/use'
import { useCatalog } from '../../stores/catalog'

const { t, locale } = useI18n()
const { store, text, label } = useCatalog()
const empty = { full_name: '', username: '', password: '', birth_date: '', level: '' }
const form = reactive({ ...empty })
const reset = reactive({ id: '', password: '' })
const saved = ref(false)
const { data, error, loading, reload } = useLoad(() => api<User[]>('GET', '/family/children'))
const action = useAction()

async function add() {
  const level = form.level || null
  if (await action.run(() => api('POST', '/family/children', { ...form, level, locale: locale.value }))) {
    Object.assign(form, empty)
    await reload()
  }
}

async function setLevel(child: User, level: string) {
  if (await action.run(() => api('PATCH', `/family/children/${child.id}`, { level }))) await reload()
}

async function changePassword() {
  const url = `/family/children/${reset.id}/password`
  saved.value = await action.run(() => api('POST', url, { new_password: reset.password }))
  if (saved.value) Object.assign(reset, { id: '', password: '' })
}
</script>

<template>
  <PageHeader :title="t('nav.children')" :subtitle="t('children.intro')" />
  <ErrorMessage :code="action.error.value" class="mb-4" />
  <p v-if="saved" role="status" class="mb-4 rounded-lg bg-emerald-50 p-3">{{ t('common.saved') }}</p>
  <div class="grid items-start gap-6 lg:grid-cols-[3fr_2fr]">
    <StateBlock :loading="loading && !data" :error="error" :empty="!data?.length" :empty-text="t('children.empty')">
      <ul class="flex flex-col gap-3">
        <li v-for="child in data" :key="child.id" class="card flex flex-wrap items-center justify-between gap-3">
          <span class="flex min-w-0 items-center gap-3">
            <UserAvatar :name="child.full_name" />
            <span class="min-w-0">
              <span class="block truncate font-bold" dir="auto">{{ child.full_name }}</span>
              <span class="muted block truncate" dir="ltr">{{ child.username }}</span>
              <span class="muted block truncate">{{ child.level ? label('levels', child.level) : t('auth.levelNone') }}</span>
            </span>
          </span>
          <span class="flex flex-wrap gap-2">
            <a :href="`/api/v1/family/children/${child.id}/export`" download class="btn-light">{{ t('privacy.childData') }}</a>
            <select class="input min-h-10 w-auto py-1" :value="child.level ?? ''" :aria-label="t('auth.level')" @change="setLevel(child, ($event.target as HTMLSelectElement).value)">
              <option value="" disabled>{{ t('auth.levelNone') }}</option>
              <option v-for="item in store.data.levels" :key="item.code" :value="item.code">{{ text(item) }}</option>
            </select>
            <button class="btn-light" @click="reset.id = child.id">{{ t('children.resetPassword') }}</button>
          </span>
          <form v-if="reset.id === child.id" class="flex w-full flex-wrap gap-2" @submit.prevent="changePassword">
            <input v-model="reset.password" type="password" class="input" required minlength="10" autocomplete="new-password" :aria-label="t('auth.newPassword')" />
            <button class="btn">{{ t('common.save') }}</button>
          </form>
        </li>
      </ul>
    </StateBlock>
    <form class="card flex flex-col gap-3" @submit.prevent="add">
      <h2 class="font-bold">{{ t('children.add') }}</h2>
      <label class="field">{{ t('auth.fullName') }}<input v-model="form.full_name" class="input" required minlength="2" /></label>
      <label class="field">
        {{ t('auth.username') }}
        <input v-model="form.username" class="input" dir="ltr" required pattern="[a-zA-Z0-9_.\-]{3,32}" autocomplete="off" />
        <span class="font-normal text-slate-500">{{ t('children.hint') }}</span>
      </label>
      <label class="field">{{ t('auth.birthDate') }}<input v-model="form.birth_date" type="date" class="input" required /></label>
      <label class="field">
        {{ t('auth.level') }}
        <select v-model="form.level" class="input">
          <option value="">{{ t('auth.levelNone') }}</option>
          <option v-for="item in store.data.levels" :key="item.code" :value="item.code">{{ text(item) }}</option>
        </select>
      </label>
      <label class="field">
        {{ t('auth.password') }}
        <input v-model="form.password" type="password" class="input" required minlength="10" autocomplete="new-password" />
        <span class="font-normal text-slate-500">{{ t('auth.passwordHint') }}</span>
      </label>
      <button class="btn" :disabled="action.busy.value">{{ t('children.add') }}</button>
    </form>
  </div>
</template>
