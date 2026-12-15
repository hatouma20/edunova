<script setup lang="ts">
import { reactive } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { api } from '../../api/client'
import ErrorMessage from '../../components/ErrorMessage.vue'
import { useAction, useLoad } from '../../lib/use'
import { homeOf, useAuthStore } from '../../stores/auth'
import AuthShell from './AuthShell.vue'

const { t } = useI18n()
const auth = useAuthStore()
const router = useRouter()
const route = useRoute()
const form = reactive({ identifier: '', password: '' })
const { error, busy, run } = useAction()
// Sans serveur d'e-mails, on garde la consigne de demander à l'administrateur.
const { data: reset } = useLoad(() => api<{ enabled: boolean }>('GET', '/auth/password-reset'))

async function submit() {
  if (!(await run(() => auth.login(form.identifier, form.password)))) return
  const next = String(route.query.next ?? '')
  // Uniquement un chemin interne : jamais de redirection vers un autre site.
  const internal = next.startsWith('/') && !next.startsWith('//')
  router.push(internal ? next : homeOf[auth.user!.role])
}
</script>

<template>
  <AuthShell>
  <form class="flex flex-col gap-4" @submit.prevent="submit">
    <h1 class="title mb-0">{{ t('auth.loginTitle') }}</h1>
    <label class="field">
      {{ t('auth.identifier') }}
      <input v-model="form.identifier" name="identifier" class="input" required autocomplete="username" />
    </label>
    <label class="field">
      {{ t('auth.password') }}
      <input v-model="form.password" name="password" type="password" class="input" required autocomplete="current-password" />
    </label>
    <ErrorMessage :code="error" />
    <button class="btn" :disabled="busy">{{ t('nav.login') }}</button>
    <p class="text-sm">
      {{ t('auth.noAccount') }}
      <RouterLink to="/register" class="text-brand-700 underline">{{ t('nav.register') }}</RouterLink>
    </p>
    <RouterLink v-if="reset?.enabled" to="/forgot-password" class="text-sm text-brand-700 underline">{{ t('auth.forgotLink') }}</RouterLink>
    <p v-else class="text-sm text-slate-600">{{ t('auth.forgotPassword') }}</p>
  </form>
  </AuthShell>
</template>
