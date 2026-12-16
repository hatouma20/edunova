<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import AppIcon from '../../components/AppIcon.vue'
import ErrorMessage from '../../components/ErrorMessage.vue'
import { useAction } from '../../lib/use'

/** Le lien de visio d'une séance en ligne : créé par le serveur, à copier ou à ouvrir. */
const props = defineProps<{ url?: string | null; slotId: string; renewable?: boolean }>()
const emit = defineEmits<{ changed: [] }>()
const { t } = useI18n()
const action = useAction()
const copied = ref(false)
const field = ref<HTMLInputElement>()

async function copy() {
  try {
    await navigator.clipboard.writeText(props.url ?? '')
    copied.value = true
    setTimeout(() => (copied.value = false), 2500)
  } catch {
    field.value?.select() // sans presse-papiers (page non sécurisée) : le lien est sélectionné, Ctrl+C
  }
}

async function renew() {
  if (await action.run(() => api('POST', `/teacher/slots/${props.slotId}/meeting/generate`))) emit('changed')
}
</script>

<template>
  <div class="flex flex-col gap-2 rounded-xl border border-brand-200 bg-brand-50 p-3" data-test="meeting-link">
    <p class="text-sm font-semibold text-brand-900">{{ t('bookings.ownLink') }}</p>
    <button v-if="!url" type="button" class="btn w-fit" :disabled="action.busy.value" data-test="create-link" @click="renew">{{ t('bookings.createLink') }}</button>
    <div v-else class="flex flex-wrap items-center gap-2">
      <input ref="field" :value="url" readonly dir="ltr" class="input min-w-0 flex-1" data-test="meeting-url" :aria-label="t('bookings.meetingLink')" @focus="($event.target as HTMLInputElement).select()" />
      <button type="button" class="btn" data-test="copy-link" @click="copy">{{ copied ? t('bookings.copied') : t('bookings.copyLink') }}</button>
      <a :href="url" target="_blank" rel="noopener noreferrer" class="btn-light"><AppIcon name="play" class="size-4" />{{ t('bookings.openLink') }}</a>
      <button v-if="renewable" type="button" class="btn-light" :disabled="action.busy.value" data-test="renew-link" @click="renew">{{ t('bookings.newLink') }}</button>
    </div>
    <ErrorMessage :code="action.error.value" />
  </div>
</template>
