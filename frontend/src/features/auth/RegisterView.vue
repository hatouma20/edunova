<script setup lang="ts">
import { reactive } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import ErrorMessage from '../../components/ErrorMessage.vue'
import { useAction } from '../../lib/use'
import { homeOf, useAuthStore } from '../../stores/auth'
import { useCatalog } from '../../stores/catalog'
import AuthShell from './AuthShell.vue'

const { t, locale } = useI18n()
const auth = useAuthStore()
const router = useRouter()
const { store, text } = useCatalog()
const form = reactive({ role: 'parent', full_name: '', email: '', password: '', birth_date: '', level: '' })
const { error, busy, run } = useAction()

async function submit() {
  const payload = { ...form, birth_date: form.role === 'student' ? form.birth_date : null, level: form.role === 'student' && form.level ? form.level : null, locale: locale.value }
  if (await run(() => auth.register(payload))) router.push(homeOf[auth.user!.role])
}
</script>

<template>
  <AuthShell>
  <form class="flex flex-col gap-4" @submit.prevent="submit">
    <h1 class="title mb-0">{{ t('auth.registerTitle') }}</h1>
    <label class="field">
      {{ t('auth.role') }}
      <select v-model="form.role" name="role" class="input">
        <option v-for="role in ['parent', 'teacher', 'student']" :key="role" :value="role">
          {{ t(`roles.${role}`) }}
        </option>
      </select>
    </label>
    <p v-if="form.role === 'student'" class="rounded-lg bg-brand-50 p-3 text-sm">{{ t('auth.minorHint') }}</p>
    <label class="field">
      {{ t('auth.fullName') }}
      <input v-model="form.full_name" class="input" required minlength="2" autocomplete="name" />
    </label>
    <label class="field">
      {{ t('auth.email') }}
      <input v-model="form.email" type="email" class="input" required autocomplete="email" />
    </label>
    <label v-if="form.role === 'student'" class="field">
      {{ t('auth.birthDate') }}
      <input v-model="form.birth_date" type="date" class="input" required />
    </label>
    <label v-if="form.role === 'student'" class="field">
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
    <ErrorMessage :code="error" />
    <button class="btn" :disabled="busy">{{ t('nav.register') }}</button>
  </form>
  </AuthShell>
</template>
