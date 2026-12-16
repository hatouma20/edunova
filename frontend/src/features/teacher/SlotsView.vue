<script setup lang="ts">
import { reactive } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import type { Slot } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import MeetingLink from '../bookings/MeetingLink.vue'
import { toTunisIso } from '../../lib/format'
import { useAction, useFormat, useLoad } from '../../lib/use'

const { t } = useI18n()
const { date } = useFormat()
const form = reactive({ start: '', minutes: 60, capacity: 1, mode: 'online' })
const { data, error, loading, reload } = useLoad(() => api<Slot[]>('GET', '/teacher/slots'))
const action = useAction()

async function add() {
  const starts = toTunisIso(form.start)
  const ends = new Date(new Date(starts).getTime() + form.minutes * 60_000).toISOString()
  const body = { starts_at: starts, ends_at: ends, capacity: form.capacity, mode: form.mode }
  if (await action.run(() => api('POST', '/teacher/slots', body))) await reload()
}

async function remove(slot: Slot) {
  if (await action.run(() => api('DELETE', `/teacher/slots/${slot.id}`))) await reload()
}
</script>

<template>
  <PageHeader :title="t('nav.slots')" :subtitle="t('slots.intro')" />
  <form class="card mb-6 grid gap-3 sm:grid-cols-4" @submit.prevent="add">
    <h2 class="font-bold sm:col-span-4">{{ t('slots.add') }}</h2>
    <label class="field">{{ t('slots.startsAt') }}<input v-model="form.start" type="datetime-local" class="input" required /></label>
    <label class="field">{{ t('slots.duration') }}<input v-model.number="form.minutes" type="number" min="15" max="240" step="15" class="input" required /></label>
    <label class="field">{{ t('slots.capacity') }}<input v-model.number="form.capacity" type="number" min="1" max="30" class="input" required /></label>
    <label class="field">
      {{ t('teachers.mode') }}
      <select v-model="form.mode" class="input">
        <option v-for="code in ['online', 'in_person']" :key="code" :value="code">{{ t(`teachers.${code}`) }}</option>
      </select>
    </label>
    <button class="btn sm:col-span-4" :disabled="action.busy.value">{{ t('slots.add') }}</button>
  </form>
  <ErrorMessage :code="action.error.value" class="mb-4" />
  <StateBlock :loading="loading && !data" :error="error" :empty="!data?.length" :empty-text="t('slots.empty')">
    <ul class="flex flex-col gap-2">
      <li v-for="slot in data" :key="slot.id" class="card flex flex-wrap items-center justify-between gap-3 p-4">
        <span class="flex flex-wrap items-center gap-2">
          <span class="font-semibold">{{ date(slot.starts_at) }}</span>
          <span class="pill pill-neutral">{{ t(`teachers.${slot.mode}`) }}</span>
          <span class="pill" :class="slot.remaining ? 'pill-success' : 'pill-warn'">{{ t('teachers.places', { count: slot.remaining }) }}</span>
        </span>
        <button class="btn-light" @click="remove(slot)">{{ t('slots.remove') }}</button>
        <MeetingLink v-if="slot.mode === 'online'" class="w-full" :url="slot.meeting_url" :slot-id="slot.id" renewable @changed="reload" />
      </li>
    </ul>
  </StateBlock>
</template>
