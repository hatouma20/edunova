<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import type { Booking, Slot } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import ErrorMessage from '../../components/ErrorMessage.vue'
import MeetingLink from './MeetingLink.vue'
import { useAction, useFormat } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'

const props = defineProps<{ booking: Booking }>()
const emit = defineEmits<{ changed: [] }>()
const { t } = useI18n()
const auth = useAuthStore()
const { date, price } = useFormat()
const action = useAction()
const slots = ref<Slot[]>()
const target = ref('')
const review = reactive({ rating: 5, comment: '' })
// La salle est créée par le serveur ; l'enseignant peut la remplacer par le lien d'un autre outil.
// L'enregistrement est automatique : plus rien à coller.
const links = reactive({ meeting: props.booking.meeting_url ?? '' })
const confirmingRecording = ref(false)
const confirmingCancel = ref(false)
const online = computed(() => props.booking.mode === 'online' && props.booking.status !== 'cancelled')

async function saveLinks() {
  const body = { meeting_url: links.meeting || null }
  if (await action.run(() => api('PUT', `/teacher/slots/${props.booking.slot_id}/meeting`, body))) emit('changed')
}

async function deleteRecording() {
  if (!confirmingRecording.value) {
    confirmingRecording.value = true
    return
  }
  confirmingRecording.value = false
  if (await action.run(() => api('DELETE', `/teacher/slots/${props.booking.slot_id}/recording`))) emit('changed')
}

const isTeacher = computed(() => auth.user?.role === 'teacher')
// Un élève mineur consulte ; c'est le parent qui agit.
const canManage = computed(() => !(auth.user?.role === 'student' && auth.user.is_minor))
const upcoming = computed(() => props.booking.status !== 'cancelled' && new Date(props.booking.starts_at) > new Date())
const finished = computed(() => props.booking.status === 'confirmed' && new Date(props.booking.ends_at) <= new Date())

async function cancelBooking() {
  if (!confirmingCancel.value) {
    confirmingCancel.value = true
    return
  }
  confirmingCancel.value = false
  await send('cancel')
}

async function send(path: string, body?: unknown) {
  if (await action.run(() => api('POST', `/bookings/${props.booking.id}/${path}`, body))) emit('changed')
}

async function showSlots() {
  await action.run(async () => {
    slots.value = await api<Slot[]>('GET', `/teachers/${props.booking.teacher_id}/slots`)
  })
}
</script>

<template>
  <li class="card flex flex-col gap-3">
    <div class="flex items-start gap-3">
      <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-sky-100 text-sky-800"><AppIcon name="calendar" class="size-5" /></span>
      <div class="min-w-0 flex-1">
        <p class="font-semibold">{{ date(booking.starts_at) }}</p>
        <p class="muted" dir="auto">{{ t('bookings.teacher') }} : {{ booking.teacher_name }} · {{ t('bookings.student') }} : {{ booking.student_name }}</p>
      </div>
      <div class="flex flex-col items-end gap-1.5">
        <span class="pill" :class="booking.status === 'confirmed' ? 'pill-success' : booking.status === 'pending' ? 'pill-warn' : 'pill-neutral'">{{ t(`bookings.${booking.status}`) }}</span>
        <span class="pill pill-neutral">{{ t(`teachers.${booking.mode}`) }} · {{ price(booking.price_millimes) }}</span>
      </div>
    </div>
    <div v-if="online && (booking.meeting_url || booking.recording_url)" class="flex flex-wrap gap-2">
      <a v-if="booking.meeting_url" :href="booking.meeting_url" target="_blank" rel="noopener noreferrer" class="btn" data-test="join-meeting">
        <AppIcon name="play" class="size-4" />{{ t('bookings.join') }}
      </a>
      <a v-if="booking.recording_url" :href="booking.recording_url" target="_blank" rel="noopener noreferrer" class="btn-light" data-test="open-recording">
        <AppIcon name="play" class="size-4" />{{ t('bookings.watchRecording') }}
      </a>
      <button v-if="booking.recording_url && isTeacher" type="button" class="btn-light" data-test="delete-recording" :disabled="action.busy.value" @click="deleteRecording">
        {{ confirmingRecording ? t('classroom.confirmDelete') : t('bookings.deleteRecording') }}
      </button>
    </div>
    <p v-if="online && finished && !booking.recording_url" class="muted text-sm" data-test="recording-later">{{ t('bookings.recordingLater') }}</p>
    <MeetingLink v-if="isTeacher && online && !finished" :url="booking.meeting_url" :slot-id="booking.slot_id" renewable @changed="emit('changed')" />
    <form v-if="isTeacher && online && !finished" class="flex flex-col gap-2 rounded-xl bg-slate-50 p-3" data-test="meeting-form" @submit.prevent="saveLinks">
      <label class="field">
        {{ t('bookings.otherTool') }}
        <input v-model="links.meeting" type="url" pattern="https://.*" maxlength="300" class="input" placeholder="https://" dir="ltr" />
      </label>
      <p class="muted text-xs">{{ t('bookings.meetingHint') }}</p>
      <button v-if="!finished" class="btn w-fit">{{ t('common.save') }}</button>
    </form>
    <div v-if="upcoming && canManage" class="flex flex-wrap gap-2">
      <button v-if="isTeacher && booking.status === 'pending'" class="btn" @click="send('confirm')">{{ t('bookings.accept') }}</button>
      <button class="btn-light" data-test="cancel-booking" :disabled="action.busy.value" @click="cancelBooking">{{ confirmingCancel ? t('bookings.confirmCancel') : t('common.cancel') }}</button>
      <button v-if="!isTeacher" class="btn-light" @click="showSlots">{{ t('bookings.reschedule') }}</button>
    </div>
    <form v-if="slots && upcoming" class="flex flex-wrap items-end gap-2" @submit.prevent="send('reschedule', { slot_id: target })">
      <label class="field">
        {{ t('bookings.newSlot') }}
        <select v-model="target" class="input" required>
          <option v-for="slot in slots.filter((s) => s.remaining)" :key="slot.id" :value="slot.id">{{ date(slot.starts_at) }}</option>
        </select>
      </label>
      <button class="btn">{{ t('common.save') }}</button>
    </form>
    <p v-if="booking.reviewed" class="text-sm text-slate-500">{{ t('bookings.rated') }}</p>
    <form v-else-if="finished && !isTeacher && canManage" class="flex flex-wrap items-end gap-2" @submit.prevent="send('review', review)">
      <label class="field">{{ t('bookings.rating') }}<input v-model.number="review.rating" type="number" min="1" max="5" class="input w-24" /></label>
      <label class="field flex-1">{{ t('bookings.comment') }}<input v-model="review.comment" class="input" maxlength="1000" /></label>
      <button class="btn">{{ t('bookings.rate') }}</button>
    </form>
    <ErrorMessage :code="action.error.value" />
  </li>
</template>
