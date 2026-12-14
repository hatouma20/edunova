<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import ErrorMessage from '../../components/ErrorMessage.vue'
import { useAction, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'

const { t } = useI18n()
const auth = useAuthStore()
// Même condition côté serveur que pour le mot de passe oublié : un serveur d'e-mails configuré.
const { data: mail } = useLoad(() => api<{ enabled: boolean }>('GET', '/auth/password-reset'))
const sent = ref(false)
const sending = useAction()
const form = reactive({ email: '', password: '' })
const changing = useAction()

async function send() {
  sent.value = await sending.run(() => api('POST', '/auth/email/verification'))
}

async function change() {
  if (!(await changing.run(() => api('POST', '/auth/email', { ...form })))) return
  if (auth.user) {
    auth.user.email = form.email.toLowerCase()
    auth.user.email_verified = false
  }
  sent.value = !!mail.value?.enabled // le serveur envoie alors un lien à la nouvelle adresse
  Object.assign(form, { email: '', password: '' })
}
</script>

<template>
  <section v-if="auth.user?.email" class="card mt-6 flex max-w-sm flex-col gap-2">
    <h2 class="font-semibold">{{ t('auth.email') }}</h2>
    <p dir="ltr" class="break-all text-start">{{ auth.user.email }}</p>
    <p v-if="auth.user.email_verified" class="text-sm text-emerald-700">{{ t('email.confirmed') }}</p>
    <template v-else>
      <p class="text-sm text-amber-700">{{ t('email.unconfirmed') }}</p>
      <button v-if="mail?.enabled" type="button" data-test="send-verification" class="btn-light self-start" :disabled="sending.busy.value" @click="send">
        {{ t('email.send') }}
      </button>
    </template>
    <p v-if="sent" role="status" class="rounded-lg bg-emerald-50 p-3 text-sm">{{ t('email.sent') }}</p>
    <ErrorMessage :code="sending.error.value" />
    <form class="mt-2 flex flex-col gap-3" data-test="email-form" @submit.prevent="change">
      <label class="field">{{ t('email.new') }}<input v-model="form.email" type="email" dir="ltr" class="input" required autocomplete="email" /></label>
      <label class="field">{{ t('auth.password') }}<input v-model="form.password" type="password" class="input" required autocomplete="current-password" /></label>
      <ErrorMessage :code="changing.error.value" />
      <button class="btn-light self-start" :disabled="changing.busy.value">{{ t('email.change') }}</button>
    </form>
  </section>
</template>
