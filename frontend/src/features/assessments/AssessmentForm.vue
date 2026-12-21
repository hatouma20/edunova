<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import type { Assessment, Item } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import ChoicesEditor from '../../components/editor/ChoicesEditor.vue'
import RichEditor from '../../components/editor/RichEditor.vue'
import { fromIso, toTunisIso } from '../../lib/format'
import { useAction } from '../../lib/use'

/** `draftFor` : cours dont l'assistant local peut proposer des questions de devoir ; `courseId` : cours de ce devoir (import d'un document, images). */
const props = defineProps<{ assessment?: Assessment; draftFor?: string; courseId?: string; standalone?: boolean }>()
/** Même limite que le serveur, pour refuser avant l'envoi. */
const MAX_IMPORT = 30 * 1024 * 1024
/** Titres que l'import invente quand le document n'en a pas : inutiles devant une question. */
const GENERIC_TITLE = /^(Introduction|Part|Partie|مقدمة|جزء)( 1)?$/
const emit = defineEmits<{ save: [body: object, publish: boolean] }>()
const { t, locale } = useI18n()
/** Une série sans cours garde ses images chez l'enseignant. */
const imagePath = computed(() => (props.courseId ? undefined : '/api/v1/teacher/images'))
const form = reactive({
  // La page « Devoirs et examens » ouvre le formulaire avec le type choisi (?kind=exam).
  kind: props.assessment?.kind ?? (new URLSearchParams(window.location.search).get('kind') === 'exam' ? 'exam' : 'homework'),
  title: props.assessment?.title ?? '',
  instructions: props.assessment?.instructions ?? '',
  due: props.assessment ? fromIso(props.assessment.due_at) : '',
  duration_minutes: props.assessment?.duration_minutes ?? 30,
  // Saisie : un choix par ligne, réponse numérotée à partir de 1.
  questions: (props.assessment?.questions ?? []).map((q) => ({ ...q, choices: q.choices.join('\n'), answer: (q.answer ?? 0) + 1 })),
})
const element = ref<HTMLFormElement>()
const drafting = useAction()
const drafted = ref(false)
const dropped = ref(0)
const importing = useAction()
const imported = ref(0)
const importTruncated = ref(false)

const add = (type: 'choice' | 'text') =>
  form.questions.push({ type, prompt: '', choices: '', answer: 1, explanation: '', points: 2 })
if (!props.assessment) add('choice')

/** Les propositions rejoignent le formulaire : rien n'est enregistré sans l'enseignant. */
async function draft() {
  await drafting.run(async () => {
    const proposal = await api<{ questions: Item[]; dropped: number }>('POST', `/teacher/courses/${props.draftFor}/homework-draft`)
    const { questions } = proposal
    dropped.value = proposal.dropped
    // Une question vierge (celle d'un nouveau devoir) laisse la place aux propositions.
    form.questions = form.questions.filter((q) => q.prompt.trim() || q.choices.trim())
    form.questions.push(...questions.map((q) => ({ ...q, choices: q.choices.join('\n'), answer: (q.answer ?? 0) + 1 })))
    drafted.value = true
  })
}

/** Le document devient des questions rédigées, telles quelles : tout se modifie ensuite dans l'éditeur. */
async function importFile(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  if (file.size > MAX_IMPORT) importing.error.value = 'file_too_large'
  else {
    await importing.run(async () => {
      const draft = await api<{ lessons: { title: string; content: string }[]; truncated: boolean }>('POST', props.courseId ? `/teacher/courses/${props.courseId}/import?mode=faithful&target=question` : `/teacher/import?mode=faithful&language=${locale.value}`, file)
      form.questions = form.questions.filter((q) => q.prompt.trim() || q.choices.trim())
      for (const part of draft.lessons) {
        const heading = GENERIC_TITLE.test(part.title.trim()) ? '' : `**${part.title.trim()}**\n\n`
        form.questions.push({ type: 'text', prompt: heading + part.content, choices: '', answer: 1, explanation: '', points: 2 })
      }
      imported.value = draft.lessons.length
      importTruncated.value = draft.truncated
    })
  }
  input.value = '' // permet de rechoisir le même fichier après une erreur
}

const missing = ref(false)
function send(publish: boolean) {
  if (element.value && !element.value.reportValidity()) return
  // Les champs de texte de l'éditeur visuel ne sont pas des champs de formulaire : on vérifie les énoncés ici.
  missing.value = form.questions.some((q) => !q.prompt.trim())
  if (missing.value) return
  const { due, ...rest } = form
  emit(
    'save',
    {
      ...rest,
      due_at: toTunisIso(due),
      duration_minutes: form.kind === 'exam' ? form.duration_minutes : null,
      questions: form.questions.map((q) => {
        const choice = q.type === 'choice'
        const choices = choice ? q.choices.split('\n').map((c) => c.trim()).filter(Boolean) : []
        return { ...q, choices, answer: choice ? q.answer - 1 : null }
      }),
    },
    publish,
  )
}
</script>

<template>
  <form ref="element" class="flex flex-col gap-3" @submit.prevent="send(false)">
    <label class="field">
      {{ t('assessments.kind') }}
      <select v-model="form.kind" class="input">
        <option value="homework">{{ t('assessments.homework') }}</option>
        <option value="exam">{{ t('assessments.exam') }}</option>
      </select>
    </label>
    <label class="field">{{ t('courses.title') }}<input v-model="form.title" class="input" dir="auto" required minlength="3" maxlength="160" /></label>
    <div class="field">{{ t('assessments.instructions') }}<RichEditor v-model="form.instructions" :course-id="courseId" :image-path="imagePath" compact :label="t('assessments.instructions')" /></div>
    <label class="field">{{ t('assessments.due') }}<input v-model="form.due" type="datetime-local" class="input" required /></label>
    <label v-if="form.kind === 'exam'" class="field">{{ t('slots.duration') }}<input v-model.number="form.duration_minutes" type="number" min="5" max="240" class="input" required /></label>

    <fieldset v-for="(question, index) in form.questions" :key="index" class="card flex flex-col gap-2">
      <legend class="px-1 text-sm font-medium">{{ t('courses.question') }} {{ index + 1 }} · {{ t(`assessments.type_${question.type}`) }}</legend>
      <RichEditor v-model="question.prompt" :course-id="courseId" :image-path="imagePath" :label="t('courses.question')" min-height="7rem" />
      <ChoicesEditor v-if="question.type === 'choice'" v-model="question.choices" v-model:answer="question.answer" />
      <div class="field">{{ t('assessments.correction') }}<RichEditor v-model="question.explanation" :course-id="courseId" :image-path="imagePath" compact :label="t('assessments.correction')" /></div>
      <label class="field">{{ t('assessments.maxPoints') }}<input v-model.number="question.points" type="number" min="1" max="100" class="input w-24" required /></label>
      <button type="button" class="btn-light self-start" @click="form.questions.splice(index, 1)">{{ t('courses.removeQuestion') }}</button>
    </fieldset>

    <div v-if="courseId || standalone" class="flex flex-col gap-2 rounded-xl border border-dashed border-slate-300 p-3" data-test="import-box">
      <p class="muted">{{ t('assessments.import.hint') }}</p>
      <label class="btn-light w-fit cursor-pointer">
        {{ t('assessments.import.button') }}
        <input type="file" accept=".pdf,.docx,.doc,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,application/msword" class="sr-only" data-test="import-exam-file" :disabled="importing.busy.value" @change="importFile" />
      </label>
      <p v-if="importing.busy.value" role="status" class="muted">{{ t('assessments.import.reading') }}</p>
      <ErrorMessage :code="importing.error.value" />
      <p v-if="imported && !importing.error.value" role="status" class="rounded-lg bg-emerald-50 p-3 text-emerald-800" data-test="imported">{{ t('assessments.import.done', { count: imported }) }}</p>
      <p v-if="importTruncated" class="muted">{{ t('assessments.import.truncated') }}</p>
    </div>
    <p v-if="missing" role="alert" class="rounded-lg bg-rose-50 p-3 text-rose-900" data-test="prompt-required">{{ t('editor.promptRequired') }}</p>
    <p v-if="drafted" role="status" class="rounded-lg bg-amber-50 p-3">
      {{ t('assistant.reviewHomework') }}
      <span v-if="dropped"> {{ t('assistant.dropped', { count: dropped }) }}</span>
    </p>
    <p v-if="drafting.busy.value" role="status" class="text-sm text-slate-600">{{ t('assistant.wait') }}</p>
    <ErrorMessage :code="drafting.error.value" />
    <div class="flex flex-wrap gap-2">
      <button v-if="draftFor" type="button" class="btn-light" data-test="draft-homework" :disabled="drafting.busy.value" @click="draft">{{ t('assistant.draftHomework') }}</button>
      <button type="button" class="btn-light" @click="add('choice')">+ {{ t('assessments.type_choice') }}</button>
      <button type="button" class="btn-light" @click="add('text')">+ {{ t('assessments.type_text') }}</button>
    </div>
    <div class="flex flex-wrap gap-2">
      <button class="btn-light">{{ t('common.save') }}</button>
      <button v-if="assessment?.status !== 'published'" type="button" class="btn" :disabled="!form.questions.length" @click="send(true)">{{ t('assessments.saveAndPublish') }}</button>
    </div>
  </form>
</template>
