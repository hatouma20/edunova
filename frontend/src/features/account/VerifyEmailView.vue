<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRoute } from 'vue-router'
import { api } from '../../api/client'
import ErrorMessage from '../../components/ErrorMessage.vue'
import { useAction } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'

const { t } = useI18n()
const auth = useAuthStore()
const token = new URLSearchParams(useRoute().hash.slice(1)).get('token') ?? ''
const done = ref(false)
const { error, busy, run } = useAction()

async function verify() {
  done.value = await run(() => api('POST', '/auth/email/verify', { token }))
  if (done.value && auth.user) auth.user.email_verified = true
}
</script>

<template>
  <div class="mx-auto flex max-w-sm flex-col gap-4">
    <h1 class="title mb-0">{{ t('email.verifyTitle') }}</h1>
    <p dir="ltr" class="break-all text-start">{{ auth.user?.email }}</p>
    <p v-if="done" role="status" class="rounded-lg bg-emerald-50 p-3">{{ t('email.done') }}</p>
    <button v-else type="button" data-test="verify" class="btn" :disabled="busy" @click="verify">{{ t('email.verify') }}</button>
    <ErrorMessage :code="error" />
    <RouterLink to="/account" class="text-sm text-brand-700 underline">{{ t('nav.account') }}</RouterLink>
  </div>
</template>
