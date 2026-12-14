<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRoute } from 'vue-router'
import { api } from '../../api/client'
import type { Attachment } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import StateBlock from '../../components/StateBlock.vue'
import { isolateMath } from '../../lib/format'
import { useAction, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import LessonFiles from './LessonFiles.vue'

interface Lesson {
  course_id: string
  title: string
  content: string
  video_url: string | null
  questions: { prompt: string; choices: string[] }[]
  attachments: Attachment[]
}
interface Result {
  score: number
  total: number
  corrections: { correct: boolean; answer: number; explanation: string }[]
}

const { t } = useI18n()
const id = String(useRoute().params.id)
const answers = ref<number[]>([])
const result = ref<Result>()
const { data, error, loading } = useLoad(() => api<Lesson>('GET', `/lessons/${id}`))
const action = useAction()
const auth = useAuthStore()
const reporting = ref(false)
const reason = ref('')
const sent = ref(false)
const report = useAction()

async function sendReport() {
  sent.value = await report.run(() => api('POST', `/lessons/${id}/report`, { reason: reason.value }))
}

async function submit() {
  await action.run(async () => {
    result.value = await api<Result>('POST', `/lessons/${id}/submit`, { answers: answers.value })
  })
}
</script>

<template>
  <StateBlock :loading="loading" :error="error">
    <article v-if="data" class="max-w-2xl">
      <RouterLink :to="`/courses/${data.course_id}`" class="text-sm text-brand-700 underline">{{ t('courses.back') }}</RouterLink>
      <h1 class="title mt-2" dir="auto">{{ data.title }}</h1>
      <!-- Texte brut uniquement : aucun HTML saisi n'est interprété. -->
      <p class="whitespace-pre-line leading-relaxed" dir="auto">{{ isolateMath(data.content) }}</p>
      <a v-if="data.video_url" :href="data.video_url" rel="noopener noreferrer" target="_blank" class="mt-3 inline-block text-brand-700 underline">
        {{ t('teachers.video') }}
      </a>
      <LessonFiles :files="data.attachments" />

      <form v-if="data.questions.length" class="mt-8 flex flex-col gap-4" @submit.prevent="submit">
        <h2 class="text-xl font-semibold">{{ t('courses.quiz') }}</h2>
        <fieldset v-for="(question, index) in data.questions" :key="index" class="card" dir="auto">
          <legend class="px-1 font-medium">{{ isolateMath(question.prompt) }}</legend>
          <label v-for="(choice, value) in question.choices" :key="value" class="flex items-center gap-2 py-1">
            <input v-model="answers[index]" type="radio" :name="`q${index}`" :value="value" required /> {{ isolateMath(choice) }}
          </label>
          <p v-if="result" class="mt-2 rounded-lg p-2" :class="result.corrections[index]?.correct ? 'bg-emerald-50' : 'bg-amber-50'">
            <strong>{{ t(result.corrections[index]?.correct ? 'courses.right' : 'courses.wrong') }}</strong>
            — {{ isolateMath(result.corrections[index]?.explanation ?? '') }}
          </p>
        </fieldset>
        <ErrorMessage :code="action.error.value" />
        <p v-if="result" role="status" class="text-lg font-semibold">{{ t('courses.score', { score: result.score, total: result.total }) }}</p>
        <button class="btn self-start" :disabled="action.busy.value">{{ t('courses.check') }}</button>
      </form>

      <section v-if="auth.user?.role === 'student' || auth.user?.role === 'parent'" class="mt-10 border-t border-slate-200 pt-4">
        <p v-if="sent" role="status" class="rounded-lg bg-emerald-50 p-3">{{ t('reports.sent') }}</p>
        <button v-else-if="!reporting" type="button" class="text-sm text-slate-600 underline" data-test="report" @click="reporting = true">
          {{ t('reports.report') }}
        </button>
        <form v-else class="flex flex-col gap-2" data-test="report-form" @submit.prevent="sendReport">
          <label class="field">{{ t('reports.why') }}<textarea v-model="reason" class="input" dir="auto" rows="3" required minlength="3" maxlength="500" /></label>
          <ErrorMessage :code="report.error.value" />
          <button class="btn-light self-start" :disabled="report.busy.value">{{ t('reports.send') }}</button>
        </form>
      </section>
    </article>
  </StateBlock>
</template>
