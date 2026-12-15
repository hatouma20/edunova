<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Assessment } from '../../api/types'
import MathPreview from '../../components/MathPreview.vue'
import { fromIso, toTunisIso } from '../../lib/format'

const props = defineProps<{ assessment?: Assessment }>()
const emit = defineEmits<{ save: [body: object, publish: boolean] }>()
const { t } = useI18n()
const form = reactive({
  kind: props.assessment?.kind ?? 'homework',
  title: props.assessment?.title ?? '',
  instructions: props.assessment?.instructions ?? '',
  due: props.assessment ? fromIso(props.assessment.due_at) : '',
  duration_minutes: props.assessment?.duration_minutes ?? 30,
  // Saisie : un choix par ligne, réponse numérotée à partir de 1.
  questions: (props.assessment?.questions ?? []).map((q) => ({ ...q, choices: q.choices.join('\n'), answer: (q.answer ?? 0) + 1 })),
})
const element = ref<HTMLFormElement>()

const add = (type: 'choice' | 'text') =>
  form.questions.push({ type, prompt: '', choices: '', answer: 1, explanation: '', points: 2 })
if (!props.assessment) add('choice')

function send(publish: boolean) {
  if (element.value && !element.value.reportValidity()) return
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
    <label class="field">{{ t('assessments.instructions') }}<textarea v-model="form.instructions" class="input" dir="auto" rows="2" maxlength="2000" /></label>
    <MathPreview :text="form.instructions" />
    <label class="field">{{ t('assessments.due') }}<input v-model="form.due" type="datetime-local" class="input" required /></label>
    <label v-if="form.kind === 'exam'" class="field">{{ t('slots.duration') }}<input v-model.number="form.duration_minutes" type="number" min="5" max="240" class="input" required /></label>

    <fieldset v-for="(question, index) in form.questions" :key="index" class="card flex flex-col gap-2">
      <legend class="px-1 text-sm font-medium">{{ t('courses.question') }} {{ index + 1 }} · {{ t(`assessments.type_${question.type}`) }}</legend>
      <textarea v-model="question.prompt" class="input" dir="auto" rows="2" required :aria-label="t('courses.question')" />
      <MathPreview :text="question.prompt" />
      <template v-if="question.type === 'choice'">
        <label class="field">{{ t('courses.choices') }}<textarea v-model="question.choices" class="input" dir="auto" rows="3" required /></label>
        <label class="field">{{ t('courses.answer') }}<input v-model.number="question.answer" type="number" min="1" max="6" class="input w-24" required /></label>
      </template>
      <label class="field">{{ t('assessments.correction') }}<textarea v-model="question.explanation" class="input" dir="auto" rows="2" maxlength="2000" /></label>
      <label class="field">{{ t('assessments.maxPoints') }}<input v-model.number="question.points" type="number" min="1" max="100" class="input w-24" required /></label>
      <button type="button" class="btn-light self-start" @click="form.questions.splice(index, 1)">{{ t('courses.removeQuestion') }}</button>
    </fieldset>

    <div class="flex flex-wrap gap-2">
      <button type="button" class="btn-light" @click="add('choice')">+ {{ t('assessments.type_choice') }}</button>
      <button type="button" class="btn-light" @click="add('text')">+ {{ t('assessments.type_text') }}</button>
    </div>
    <div class="flex flex-wrap gap-2">
      <button class="btn-light">{{ t('common.save') }}</button>
      <button type="button" class="btn" :disabled="!form.questions.length" @click="send(true)">{{ t('assessments.saveAndPublish') }}</button>
    </div>
  </form>
</template>
