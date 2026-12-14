<script setup lang="ts">
import { reactive } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import ErrorMessage from '../../components/ErrorMessage.vue'
import { useAction } from '../../lib/use'
import { homeOf, useAuthStore } from '../../stores/auth'

const { t } = useI18n()
const auth = useAuthStore()
const router = useRouter()
const route = useRoute()
const form = reactive({ identifier: '', password: '' })
const { error, busy, run } = useAction()

async function submit() {
  if (!(await run(() => auth.login(form.identifier, form.password)))) return
  const next = String(route.query.next ?? '')
  // Uniquement un chemin interne : jamais de redirection vers un autre site.
  const internal = next.startsWith('/') && !next.startsWith('//')
  router.push(internal ? next : homeOf[auth.user!.role])
}
</script>

<template>
  <form class="mx-auto flex max-w-sm flex-col gap-4" @submit.prevent="submit">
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
    <p class="text-sm text-slate-600">{{ t('auth.forgotPassword') }}</p>
  </form>
</template>
