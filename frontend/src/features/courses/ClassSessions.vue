<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import ErrorMessage from '../../components/ErrorMessage.vue'
import StateBlock from '../../components/StateBlock.vue'
import { fromIso, toTunisIso } from '../../lib/format'
import { useAction, useFormat, useLoad } from '../../lib/use'

/**
 * Séances de visio d'un cours. L'enseignant (`manage`) les planifie : la salle est créée, chaque
 * élève inscrit (et son parent) reçoit l'invitation et répond « Je participe » ou « Je ne viens
 * pas ». L'enseignant voit les réponses, modifie ou supprime la séance et sa vidéo ; la vidéo est
 * enregistrée toute seule. Les élèves rejoignent puis revoient l'enregistrement.
 */
const props = defineProps<{ courseId: string; manage?: boolean }>()
interface Session {
  id: string
  title: string
  starts_at: string
  ends_at: string
  meeting_url: string | null
  has_recording: boolean
  answer: 'yes' | 'no' | null
  responses: { name: string; answer: 'yes' | 'no' }[]
}
const { t } = useI18n()
const { date } = useFormat()
const action = useAction()
const watching = ref('')
const form = reactive({ title: '', start: '', duration: 60 })
const list = props.manage ? `/teacher/courses/${props.courseId}/sessions` : `/courses/${props.courseId}/sessions`
const { data, error, loading, reload } = useLoad(() => api<Session[]>('GET', list))

async function create() {
  const body = { title: form.title, starts_at: toTunisIso(form.start), duration_minutes: form.duration }
  if (await action.run(() => api('POST', `/teacher/courses/${props.courseId}/sessions`, body))) {
    form.title = ''
    form.start = ''
    await reload()
  }
}

async function cancel(id: string) {
  if (await action.run(() => api('DELETE', `/teacher/sessions/${id}`))) await reload()
}

async function answer(session: Session, value: 'yes' | 'no') {
  if (await action.run(() => api('PUT', `/sessions/${session.id}/response`, { answer: value }))) await reload()
}

// Modifier une séance à venir : titre, début, durée (les inscrits sont prévenus d'un changement d'horaire).
const editing = ref('')
const edit = reactive({ title: '', start: '', duration: 60 })

function startEdit(session: Session) {
  editing.value = session.id
  edit.title = session.title
  edit.start = fromIso(session.starts_at)
  edit.duration = Math.round((new Date(session.ends_at).getTime() - new Date(session.starts_at).getTime()) / 60_000)
}

async function saveEdit(session: Session) {
  const body = { title: edit.title, starts_at: toTunisIso(edit.start), duration_minutes: edit.duration }
  if (await action.run(() => api('PATCH', `/teacher/sessions/${session.id}`, body))) {
    editing.value = ''
    await reload()
  }
}

// La suppression d'une vidéo se confirme : un premier clic demande, le second supprime.
const confirming = ref('')

async function deleteRecording(session: Session) {
  if (confirming.value !== session.id) {
    confirming.value = session.id
    return
  }
  confirming.value = ''
  if (await action.run(() => api('DELETE', `/teacher/sessions/${session.id}/recording`))) {
    if (watching.value === session.id) watching.value = ''
    await reload()
  }
}

const upcoming = (session: Session) => new Date(session.ends_at) > new Date()
</script>

<template>
  <section aria-labelledby="class-sessions" class="mt-10" data-test="class-sessions">
    <h2 id="class-sessions" class="mb-1 text-xl font-bold">{{ t('classroom.title') }}</h2>
    <p v-if="manage" class="muted mb-3">{{ t('classroom.hint') }}</p>
    <ErrorMessage :code="action.error.value" class="mb-3" />

    <form v-if="manage" class="card mb-4 grid gap-3 sm:grid-cols-[1fr_auto_auto_auto] sm:items-end" @submit.prevent="create">
      <label class="field">{{ t('classroom.name') }}<input v-model="form.title" class="input" dir="auto" maxlength="120" required /></label>
      <label class="field">{{ t('classroom.start') }}<input v-model="form.start" type="datetime-local" class="input" required /></label>
      <label class="field">{{ t('classroom.duration') }}<input v-model.number="form.duration" type="number" min="10" max="240" step="5" class="input w-24" required /></label>
      <button class="btn" data-test="create-session" :disabled="action.busy.value">{{ t('classroom.create') }}</button>
    </form>

    <StateBlock :loading="loading && !data" :error="error">
      <p v-if="!data?.length" class="muted">{{ t('classroom.none') }}</p>
      <ul class="flex flex-col gap-3">
        <li v-for="session in data" :key="session.id" class="card flex flex-col gap-2" data-test="session">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <p class="font-semibold" dir="auto">{{ session.title }}</p>
            <span class="muted" dir="auto">{{ date(session.starts_at) }}</span>
          </div>
          <div class="flex flex-wrap items-center gap-2">
            <a v-if="session.meeting_url" :href="session.meeting_url" target="_blank" rel="noopener noreferrer" class="btn" data-test="join">{{ t('classroom.join') }}</a>
            <span v-else-if="!session.has_recording && !manage" class="muted">{{ t('classroom.linkLater') }}</span>
            <button v-if="session.has_recording" type="button" class="btn-light" data-test="watch" @click="watching = watching === session.id ? '' : session.id">
              {{ t(watching === session.id ? 'classroom.hide' : 'classroom.watch') }}
            </button>
            <span v-else-if="manage" class="muted">{{ t('classroom.noRecording') }}</span>
            <button v-if="manage && session.has_recording" type="button" class="btn-light" data-test="delete-session-recording" :disabled="action.busy.value" @click="deleteRecording(session)">
              {{ t(confirming === session.id ? 'classroom.confirmDelete' : 'classroom.deleteRecording') }}
            </button>
            <button v-if="manage && upcoming(session)" type="button" class="btn-light" data-test="edit-session" @click="editing === session.id ? (editing = '') : startEdit(session)">{{ t('classroom.edit') }}</button>
            <button v-if="manage" type="button" class="btn-light" data-test="cancel-session" :disabled="action.busy.value" @click="cancel(session.id)">{{ t('classroom.cancel') }}</button>
          </div>
          <form v-if="manage && editing === session.id" class="grid gap-3 rounded-xl bg-slate-50 p-3 sm:grid-cols-[1fr_auto_auto_auto] sm:items-end" data-test="edit-session-form" @submit.prevent="saveEdit(session)">
            <label class="field">{{ t('classroom.name') }}<input v-model="edit.title" class="input" dir="auto" maxlength="120" required /></label>
            <label class="field">{{ t('classroom.start') }}<input v-model="edit.start" type="datetime-local" class="input" required /></label>
            <label class="field">{{ t('classroom.duration') }}<input v-model.number="edit.duration" type="number" min="10" max="240" step="5" class="input w-24" required /></label>
            <button class="btn" :disabled="action.busy.value">{{ t('classroom.save') }}</button>
          </form>
          <div v-if="!manage && upcoming(session)" class="flex flex-wrap items-center gap-2" data-test="invitation">
            <button type="button" class="btn" :class="session.answer === 'yes' ? '' : 'btn-light'" data-test="answer-yes" :aria-pressed="session.answer === 'yes'" :disabled="action.busy.value" @click="answer(session, 'yes')">{{ t('classroom.answerYes') }}</button>
            <button type="button" class="btn-light" :class="session.answer === 'no' ? 'ring-2 ring-slate-400' : ''" data-test="answer-no" :aria-pressed="session.answer === 'no'" :disabled="action.busy.value" @click="answer(session, 'no')">{{ t('classroom.answerNo') }}</button>
            <span v-if="session.answer" class="muted">{{ t(session.answer === 'yes' ? 'classroom.yourAnswerYes' : 'classroom.yourAnswerNo') }}</span>
          </div>
          <div v-if="manage && upcoming(session)" data-test="responses">
            <p class="text-sm font-semibold">{{ t('classroom.responses') }}</p>
            <p v-if="!session.responses.length" class="muted text-sm">{{ t('classroom.noAnswers') }}</p>
            <ul v-else class="flex flex-wrap gap-x-4 gap-y-1 text-sm">
              <li v-for="item in session.responses" :key="item.name + item.answer" dir="auto">
                <span :class="item.answer === 'yes' ? 'text-emerald-700' : 'text-slate-500'">{{ item.answer === 'yes' ? '✓' : '✗' }}</span> {{ item.name }} — {{ t(item.answer === 'yes' ? 'classroom.coming' : 'classroom.absent') }}
              </li>
            </ul>
          </div>
          <video v-if="watching === session.id" class="w-full rounded-lg bg-black" controls preload="metadata" :src="`/api/v1/sessions/${session.id}/recording`" data-test="video" />
        </li>
      </ul>
    </StateBlock>
  </section>
</template>
