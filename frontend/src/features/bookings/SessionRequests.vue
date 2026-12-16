<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import type { SessionRequest } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import ErrorMessage from '../../components/ErrorMessage.vue'
import { useAction, useFormat, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import { useCatalog } from '../../stores/catalog'

const { t } = useI18n()
const auth = useAuthStore()
const { date } = useFormat()
const { label } = useCatalog()
const { data, reload } = useLoad(() => api<SessionRequest[]>('GET', '/session-requests'))
const action = useAction()

const isTeacher = computed(() => auth.user?.role === 'teacher')
// Un élève mineur consulte ; c'est le parent qui agit.
const canManage = computed(() => !(auth.user?.role === 'student' && auth.user.is_minor))
// Les demandes en attente d'abord, puis les plus récentes.
const items = computed(() => [...(data.value ?? [])].sort((a, b) => Number(b.status === 'pending') - Number(a.status === 'pending') || b.created_at.localeCompare(a.created_at)))
const TONES = { pending: 'pill-warn', accepted: 'pill-success', declined: 'pill-neutral', cancelled: 'pill-neutral' } as const

async function send(item: SessionRequest, verb: 'accept' | 'decline' | 'cancel') {
  if (await action.run(() => api('POST', `/session-requests/${item.id}/${verb}`))) await reload()
}
</script>

<template>
  <section v-if="items.length" class="mb-6" aria-labelledby="requests-title" data-test="session-requests">
    <h2 id="requests-title" class="mb-3 text-lg font-bold">{{ t('requests.title') }}</h2>
    <ErrorMessage :code="action.error.value" class="mb-3" />
    <ul class="flex flex-col gap-3">
      <li v-for="item in items" :key="item.id" class="card flex flex-col gap-2" data-test="session-request">
        <div class="flex items-start gap-3">
          <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-violet-100 text-violet-800"><AppIcon name="calendar" class="size-5" /></span>
          <div class="min-w-0 flex-1">
            <p class="font-semibold" dir="auto">{{ label('subjects', item.subject) }} · {{ isTeacher ? t('requests.from', { student: item.student_name }) : t('requests.to', { teacher: item.teacher_name }) }}</p>
            <p v-if="!isTeacher" class="muted" dir="auto">{{ t('requests.from', { student: item.student_name }) }}</p>
            <p class="muted">{{ date(item.created_at) }}</p>
            <p v-if="item.message" class="mt-1 whitespace-pre-line text-slate-700" dir="auto">{{ item.message }}</p>
          </div>
          <span class="pill" :class="TONES[item.status]">{{ t(`requests.${item.status}`) }}</span>
        </div>
        <p v-if="item.status === 'accepted'" class="muted">{{ isTeacher ? t('requests.acceptedHint') : t('requests.acceptedFamily') }}</p>
        <div v-if="item.status === 'pending' && (isTeacher || canManage)" class="flex flex-wrap gap-2">
          <template v-if="isTeacher">
            <button type="button" class="btn" data-test="accept-request" :disabled="action.busy.value" @click="send(item, 'accept')">{{ t('requests.accept') }}</button>
            <button type="button" class="btn-light" data-test="decline-request" :disabled="action.busy.value" @click="send(item, 'decline')">{{ t('requests.decline') }}</button>
          </template>
          <button v-else type="button" class="btn-light" data-test="cancel-request" :disabled="action.busy.value" @click="send(item, 'cancel')">{{ t('requests.cancel') }}</button>
        </div>
      </li>
    </ul>
  </section>
</template>
