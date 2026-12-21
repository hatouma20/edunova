<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import type { Slot } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import MeetingLink from '../bookings/MeetingLink.vue'
import { fromIso, toTunisIso } from '../../lib/format'
import { useAction, useFormat, useLoad } from '../../lib/use'

const { t } = useI18n()
const { date } = useFormat()
const form = reactive({ start: '', minutes: 60, capacity: 1, mode: 'online', weeks: 1 })
const outcome = ref<{ created: number; skipped: number } | null>(null)
const { data, error, loading, reload } = useLoad(() => api<Slot[]>('GET', '/teacher/slots'))
const action = useAction()

async function add() {
  const starts = toTunisIso(form.start)
  const ends = new Date(new Date(starts).getTime() + form.minutes * 60_000).toISOString()
  const body = { starts_at: starts, ends_at: ends, capacity: form.capacity, mode: form.mode }
  outcome.value = null
  if (form.weeks > 1) {
    // Le même créneau chaque semaine ; une semaine déjà occupée est ignorée et signalée.
    const ok = await action.run(async () => {
      const series = await api<{ created: unknown[]; skipped: unknown[] }>('POST', '/teacher/slots/series', { ...body, weeks: form.weeks })
      outcome.value = { created: series.created.length, skipped: series.skipped.length }
    })
    if (ok) await reload()
    return
  }
  if (await action.run(() => api('POST', '/teacher/slots', body))) await reload()
}

// Modifier un créneau à venir : début, durée et places ; les élèves inscrits sont prévenus.
const editing = ref('')
const edit = reactive({ start: '', minutes: 60, capacity: 1 })

function startEdit(slot: Slot) {
  editing.value = slot.id
  edit.start = fromIso(slot.starts_at)
  edit.minutes = Math.round((new Date(slot.ends_at).getTime() - new Date(slot.starts_at).getTime()) / 60_000)
  edit.capacity = slot.capacity
}

async function saveEdit(slot: Slot) {
  const starts = toTunisIso(edit.start)
  const ends = new Date(new Date(starts).getTime() + edit.minutes * 60_000).toISOString()
  if (await action.run(() => api('PATCH', `/teacher/slots/${slot.id}`, { starts_at: starts, ends_at: ends, capacity: edit.capacity }))) {
    editing.value = ''
    await reload()
  }
}

// Annuler un créneau : un second clic confirme ; les élèves et parents inscrits sont prévenus.
const confirming = ref('')
const started = (slot: Slot) => new Date(slot.starts_at) <= new Date()

async function remove(slot: Slot) {
  if (confirming.value !== slot.id) {
    confirming.value = slot.id
    return
  }
  confirming.value = ''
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
    <label class="field sm:col-span-2">
      {{ t('slots.repeat') }}
      <input v-model.number="form.weeks" type="number" min="1" max="26" class="input w-28" data-test="weeks" required />
      <span class="muted text-xs">{{ t('slots.repeatHint') }}</span>
    </label>
    <button class="btn sm:col-span-4" :disabled="action.busy.value">{{ t('slots.add') }}</button>
  </form>
  <ErrorMessage :code="action.error.value" class="mb-4" />
  <p v-if="outcome" class="card mb-4 text-sm" role="status" data-test="series-result">
    {{ t('slots.seriesDone', { count: outcome.created }) }}
    <span v-if="outcome.skipped"> {{ t('slots.seriesSkipped', { count: outcome.skipped }) }}</span>
  </p>
  <StateBlock :loading="loading && !data" :error="error" :empty="!data?.length" :empty-text="t('slots.empty')">
    <ul class="flex flex-col gap-2">
      <li v-for="slot in data" :key="slot.id" class="card flex flex-wrap items-center justify-between gap-3 p-4">
        <span class="flex flex-wrap items-center gap-2">
          <span class="font-semibold">{{ date(slot.starts_at) }}</span>
          <span class="pill pill-neutral">{{ t(`teachers.${slot.mode}`) }}</span>
          <span class="pill" :class="slot.remaining ? 'pill-success' : 'pill-warn'">{{ t('teachers.places', { count: slot.remaining }) }}</span>
          <span v-if="slot.capacity > slot.remaining" class="pill pill-neutral" data-test="booked">{{ t('slots.booked', { count: slot.capacity - slot.remaining }) }}</span>
          <span v-if="started(slot)" class="pill pill-warn" data-test="in-progress">{{ t('slots.inProgress') }}</span>
        </span>
        <span class="flex gap-2">
          <button v-if="!started(slot)" class="btn-light" data-test="edit-slot" @click="editing === slot.id ? (editing = '') : startEdit(slot)">{{ t('slots.edit') }}</button>
          <button class="btn-light" data-test="remove-slot" :disabled="action.busy.value" @click="remove(slot)">{{ confirming === slot.id ? t('slots.confirmRemove') : t('slots.remove') }}</button>
        </span>
        <p v-if="confirming === slot.id" class="w-full text-sm text-slate-600" role="status">{{ t('slots.removeHint') }}</p>
        <form v-if="editing === slot.id" class="grid w-full gap-3 rounded-xl bg-slate-50 p-3 sm:grid-cols-4" data-test="edit-slot-form" @submit.prevent="saveEdit(slot)">
          <label class="field">{{ t('slots.startsAt') }}<input v-model="edit.start" type="datetime-local" class="input" required /></label>
          <label class="field">{{ t('slots.duration') }}<input v-model.number="edit.minutes" type="number" min="15" max="240" step="15" class="input" required /></label>
          <label class="field">{{ t('slots.capacity') }}<input v-model.number="edit.capacity" type="number" min="1" max="30" class="input" required /></label>
          <button class="btn self-end" :disabled="action.busy.value">{{ t('common.save') }}</button>
        </form>
        <MeetingLink v-if="slot.mode === 'online'" class="w-full" :url="slot.meeting_url" :slot-id="slot.id" renewable @changed="reload" />
      </li>
    </ul>
  </StateBlock>
</template>
