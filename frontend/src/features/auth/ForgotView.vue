<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import ErrorMessage from '../../components/ErrorMessage.vue'
import { useAction } from '../../lib/use'
import AuthShell from './AuthShell.vue'

const { t } = useI18n()
const email = ref('')
const sent = ref(false)
const { error, busy, run } = useAction()

async function submit() {
  sent.value = await run(() => api('POST', '/auth/password-reset', { email: email.value }))
}
</script>

<template>
  <AuthShell>
  <form class="flex flex-col gap-4" @submit.prevent="submit">
    <h1 class="title mb-0">{{ t('auth.forgotTitle') }}</h1>
    <p class="text-sm text-slate-600">{{ t('auth.forgotHint') }}</p>
    <label class="field">
      {{ t('auth.email') }}
      <input v-model="email" type="email" dir="ltr" class="input" required autocomplete="email" />
    </label>
    <ErrorMessage :code="error" />
    <p v-if="sent" role="status" class="rounded-lg bg-emerald-50 p-3">{{ t('auth.linkSent') }}</p>
    <button class="btn" :disabled="busy">{{ t('auth.sendLink') }}</button>
  </form>
  </AuthShell>
</template>
