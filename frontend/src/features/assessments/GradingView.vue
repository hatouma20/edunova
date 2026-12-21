<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRoute } from 'vue-router'
import { api } from '../../api/client'
import type { CopyDetail } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import RichText from '../../components/RichText.vue'
import StateBlock from '../../components/StateBlock.vue'
import { isolateMath } from '../../lib/format'
import { useAction, useLoad } from '../../lib/use'

const { t } = useI18n()
const route = useRoute()
const base = `/teacher/assessments/${route.params.id}/submissions/${route.params.studentId}`
const copy = ref<CopyDetail>()
const points = reactive<Record<number, number>>({})
const feedback = ref('')
const saved = ref(false)
const action = useAction()

function show(next: CopyDetail) {
  copy.value = next
  feedback.value = next.feedback
  next.questions.forEach((question, index) => {
    const given = next.awarded?.[index]
    if (question.type === 'text' && given !== null && given !== undefined) points[index] = given
  })
}

const { error, loading } = useLoad(async () => show(await api<CopyDetail>('GET', base)))

async function grade() {
  const body = { points: { ...points }, feedback: feedback.value }
  saved.value = await action.run(async () => show(await api<CopyDetail>('POST', `${base}/grade`, body)))
}
</script>

<template>
  <StateBlock :loading="loading && !copy" :error="error">
    <article v-if="copy" class="max-w-2xl">
      <RouterLink :to="`/teacher/assessments/${route.params.id}`" class="text-sm text-brand-700 underline">{{ t('assessments.copies') }}</RouterLink>
      <h1 class="title mt-2 mb-2">{{ copy.student_name }}</h1>
      <p role="status" class="rounded-lg bg-brand-50 p-3">
        {{ t(`assessments.status_${copy.status}`) }}
        <strong v-if="copy.mark !== null" dir="ltr"> · {{ copy.mark }}/20</strong>
      </p>
      <form class="mt-4 flex flex-col gap-4" @submit.prevent="grade">
        <fieldset v-for="(question, index) in copy.questions" :key="index" class="card" dir="auto">
          <legend class="px-1 font-medium">{{ index + 1 }}.</legend>
          <RichText :text="question.prompt" :course-id="copy.course_id ?? undefined" :image-path="copy.course_id ? undefined : '/api/v1/teacher/images'" small class="mb-2" />
          <p class="whitespace-pre-line rounded bg-slate-100 p-2">
            {{ isolateMath(String(question.type === 'choice' ? (question.choices[copy.answers[index] as number] ?? '—') : copy.answers[index] || '—')) }}
          </p>
          <RichText v-if="question.explanation" :text="question.explanation" :course-id="copy.course_id ?? undefined" :image-path="copy.course_id ? undefined : '/api/v1/teacher/images'" small class="mt-1 text-slate-600" />
          <label v-if="question.type === 'text' && copy.awarded" class="field mt-2">
            {{ t('assessments.outOf', { points: question.points }) }}
            <input v-model.number="points[index]" :name="`points-${index}`" type="number" min="0" :max="question.points" class="input w-24" required />
          </label>
          <p v-else class="mt-1 text-sm" dir="ltr">{{ copy.awarded?.[index] ?? '–' }}/{{ question.points }}</p>
        </fieldset>
        <label class="field">{{ t('assessments.feedback') }}<textarea v-model="feedback" class="input" dir="auto" rows="3" maxlength="2000" /></label>
        <ErrorMessage :code="action.error.value" />
        <p v-if="saved" role="status" class="rounded-lg bg-emerald-50 p-2">{{ t('common.saved') }}</p>
        <button v-if="copy.awarded" class="btn self-start" :disabled="action.busy.value">{{ t('common.save') }}</button>
      </form>
    </article>
  </StateBlock>
</template>
