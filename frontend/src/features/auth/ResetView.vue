<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRoute } from 'vue-router'
import { api } from '../../api/client'
import ErrorMessage from '../../components/ErrorMessage.vue'
import { useAction } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import AuthShell from './AuthShell.vue'

const { t } = useI18n()
const auth = useAuthStore()
// Le jeton arrive après le « # » : le navigateur ne l'envoie à aucun serveur avec la page.
const token = new URLSearchParams(useRoute().hash.slice(1)).get('token') ?? ''
const password = ref('')
const done = ref(false)
const { error, busy, run } = useAction()

async function submit() {
  const body = { token, new_password: password.value }
  done.value = await run(() => api('POST', '/auth/password-reset/confirm', body))
  if (done.value && auth.user) await auth.logout() // le serveur a fermé toutes les sessions
}
</script>

<template>
  <AuthShell>
  <form class="flex flex-col gap-4" @submit.prevent="submit">
    <h1 class="title mb-0">{{ t('auth.resetTitle') }}</h1>
    <template v-if="done">
      <p role="status" class="rounded-lg bg-emerald-50 p-3">{{ t('auth.passwordChanged') }}</p>
      <RouterLink to="/login" class="btn text-center">{{ t('nav.login') }}</RouterLink>
    </template>
    <template v-else>
      <label class="field">
        {{ t('auth.newPassword') }}
        <input v-model="password" type="password" class="input" required minlength="10" autocomplete="new-password" />
      </label>
      <p class="text-sm text-slate-500">{{ t('auth.passwordHint') }}</p>
      <ErrorMessage :code="error" />
      <button class="btn" :disabled="busy">{{ t('auth.changePassword') }}</button>
      <RouterLink to="/forgot-password" class="text-sm text-brand-700 underline">{{ t('auth.newLink') }}</RouterLink>
    </template>
  </form>
  </AuthShell>
</template>
