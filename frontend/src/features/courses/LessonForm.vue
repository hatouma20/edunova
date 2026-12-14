<script setup lang="ts">
import { reactive } from 'vue'
import { useI18n } from 'vue-i18n'

export interface LessonData {
  title: string
  content: string
  video_url: string | null
  questions: { prompt: string; choices: string[]; answer: number; explanation: string }[]
}

const props = defineProps<{ lesson?: LessonData }>()
const emit = defineEmits<{ save: [body: LessonData] }>()
const { t } = useI18n()
const form = reactive({
  title: props.lesson?.title ?? '',
  content: props.lesson?.content ?? '',
  video_url: props.lesson?.video_url ?? '',
  // Saisie : un choix par ligne, réponse numérotée à partir de 1.
  questions: (props.lesson?.questions ?? []).map((q) => ({ ...q, choices: q.choices.join('\n'), answer: q.answer + 1 })),
})

const add = () => form.questions.push({ prompt: '', choices: '', answer: 1, explanation: '' })

function save() {
  emit('save', {
    title: form.title,
    content: form.content,
    video_url: form.video_url || null,
    questions: form.questions.map((q) => ({
      ...q,
      choices: q.choices.split('\n').map((c) => c.trim()).filter(Boolean),
      answer: q.answer - 1,
    })),
  })
}
</script>

<template>
  <form class="flex flex-col gap-3" @submit.prevent="save">
    <label class="field">{{ t('courses.title') }}<input v-model="form.title" class="input" dir="auto" required minlength="3" maxlength="160" /></label>
    <label class="field">{{ t('courses.content') }}<textarea v-model="form.content" class="input" dir="auto" rows="8" required maxlength="20000" /></label>
    <label class="field">{{ t('profile.videoUrl') }}<input v-model="form.video_url" type="url" pattern="https://.*" class="input" /></label>
    <fieldset v-for="(question, index) in form.questions" :key="index" class="card flex flex-col gap-2">
      <legend class="px-1 text-sm font-medium">{{ t('courses.question') }} {{ index + 1 }}</legend>
      <input v-model="question.prompt" class="input" dir="auto" required :aria-label="t('courses.question')" />
      <label class="field">{{ t('courses.choices') }}<textarea v-model="question.choices" class="input" dir="auto" rows="3" required /></label>
      <label class="field">{{ t('courses.answer') }}<input v-model.number="question.answer" type="number" min="1" max="6" class="input w-24" required /></label>
      <label class="field">{{ t('courses.explanation') }}<input v-model="question.explanation" class="input" dir="auto" maxlength="2000" /></label>
      <button type="button" class="btn-light self-start" @click="form.questions.splice(index, 1)">{{ t('courses.removeQuestion') }}</button>
    </fieldset>
    <div class="flex flex-wrap gap-2">
      <button type="button" class="btn-light" @click="add">{{ t('courses.addQuestion') }}</button>
      <button class="btn">{{ t('common.save') }}</button>
    </div>
  </form>
</template>
