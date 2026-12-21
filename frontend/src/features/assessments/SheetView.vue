<script setup lang="ts">
import { computed, onUnmounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import { api } from '../../api/client'
import type { Sheet } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import MathPreview from '../../components/MathPreview.vue'
import RichText from '../../components/RichText.vue'
import StateBlock from '../../components/StateBlock.vue'
import { isolateMath } from '../../lib/format'
import { useAction, useFormat, useLoad } from '../../lib/use'

const { t } = useI18n()
const { date } = useFormat()
const base = `/assessments/${useRoute().params.id}`
const sheet = ref<Sheet>()
/** Les images d'une série sans cours se lisent par la série elle-même. */
const imagePath = computed(() => (sheet.value && !sheet.value.course_id ? `/api/v1/assessments/${sheet.value.id}/images` : undefined))
const answers = ref<(number | string | null)[]>([])
const remaining = ref<number | null>(null)
const confirming = ref(false)
const saved = ref(false)
let dirty = false
let ticks = 0
const action = useAction()

function show(next: Sheet) {
  sheet.value = next
  answers.value = next.answers ?? Array(next.questions?.length ?? 0).fill(null)
  remaining.value = next.seconds_left
  dirty = false
}

const { error, loading, reload } = useLoad(async () => show(await api<Sheet>('GET', base)))

const open = computed(() => sheet.value && ['todo', 'in_progress'].includes(sheet.value.status))
const clock = computed(() => {
  const seconds = remaining.value ?? 0
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`
})

const start = () => action.run(async () => show(await api<Sheet>('POST', `${base}/start`)))

async function save() {
  saved.value = await action.run(() => api('PUT', `${base}/answers`, { answers: answers.value }))
  if (saved.value) dirty = false
}

async function submit() {
  confirming.value = false
  const ok = await action.run(async () => show(await api<Sheet>('POST', `${base}/submit`, { answers: answers.value })))
  if (!ok) await reload()
}

function changed() {
  dirty = true
  saved.value = false
}

// L'affichage seulement : c'est le serveur qui arrête le temps.
const timer = setInterval(() => {
  ticks++
  if (remaining.value !== null && remaining.value > 0) {
    remaining.value--
    if (remaining.value === 0) void submit()
  }
  if (dirty && ticks % 20 === 0 && open.value) void save()
}, 1000)
onUnmounted(() => clearInterval(timer))
</script>

<template>
  <StateBlock :loading="loading && !sheet" :error="error">
    <article v-if="sheet" class="max-w-2xl">
      <h1 class="title mb-2" dir="auto">{{ sheet.title }}</h1>
      <p class="text-sm text-slate-500">
        {{ t(`assessments.${sheet.kind}`) }} · {{ t('assessments.dueAt', { date: date(sheet.due_at) }) }}
        <span v-if="sheet.duration_minutes"> · {{ t('assessments.minutes', { minutes: sheet.duration_minutes }) }}</span>
      </p>
      <RichText v-if="sheet.instructions" :text="sheet.instructions" :course-id="sheet.course_id ?? undefined" :image-path="imagePath" class="mt-3" />
      <ErrorMessage :code="action.error.value" class="mt-3" />

      <div v-if="!sheet.questions" class="card mt-4 flex flex-col items-start gap-3">
        <p>{{ t('assessments.examWarning', { minutes: sheet.duration_minutes }) }}</p>
        <button type="button" class="btn" data-test="start" :disabled="action.busy.value" @click="start">{{ t('assessments.start') }}</button>
      </div>

      <template v-else>
        <p v-if="!open" role="status" class="mt-4 rounded-lg bg-brand-50 p-3">
          {{ t(`assessments.status_${sheet.status}`) }}
          <strong v-if="sheet.mark !== null" dir="ltr"> · {{ sheet.mark }}/20</strong>
        </p>
        <p v-if="sheet.feedback" class="mt-2 whitespace-pre-line" dir="auto">{{ isolateMath(sheet.feedback) }}</p>
        <p v-if="open && remaining !== null" role="timer" class="sticky top-0 mt-4 rounded-lg bg-amber-100 p-2 text-center text-xl font-bold" dir="ltr">{{ clock }}</p>

        <form class="mt-4 flex flex-col gap-4" @submit.prevent="confirming = true" @input="changed">
          <fieldset v-for="(question, index) in sheet.questions" :key="index" class="card" :disabled="!open" dir="auto">
            <legend class="px-1 font-medium">{{ index + 1 }}. <span class="text-sm text-slate-500">({{ t('assessments.points', { points: question.points }) }})</span></legend>
            <RichText :text="question.prompt" :course-id="sheet.course_id ?? undefined" :image-path="imagePath" small class="mb-2" />
            <template v-if="question.type === 'choice'">
              <label v-for="(choice, value) in question.choices" :key="value" class="flex items-center gap-2 py-1">
                <input v-model="answers[index]" type="radio" :name="`q${index}`" :value="value" /> {{ isolateMath(choice) }}
              </label>
            </template>
            <template v-else>
              <textarea v-model="answers[index] as string" class="input w-full" dir="auto" rows="4" maxlength="5000" :aria-label="question.prompt" />
              <MathPreview :text="String(answers[index] ?? '')" :label="t('assessments.answerPreview')" />
            </template>
            <div v-if="sheet.corrections?.[index]" class="mt-2 rounded-lg bg-slate-100 p-2 text-sm">
              <p>
                <span dir="ltr">{{ sheet.corrections[index]!.awarded ?? '–' }}/{{ question.points }}</span>
                <span v-if="sheet.corrections[index]!.answer !== null"> · {{ isolateMath(question.choices[sheet.corrections[index]!.answer!] ?? '') }}</span>
              </p>
              <RichText v-if="sheet.corrections[index]!.explanation" :text="sheet.corrections[index]!.explanation" :course-id="sheet.course_id ?? undefined" :image-path="imagePath" small class="mt-1" data-test="correction" />
            </div>
          </fieldset>

          <template v-if="open">
            <p v-if="saved" role="status" class="rounded-lg bg-emerald-50 p-2">{{ t('common.saved') }}</p>
            <div v-if="confirming" class="card flex flex-wrap items-center gap-2 bg-amber-50">
              <p class="w-full">{{ t('assessments.confirmSubmit') }}</p>
              <button type="button" class="btn" data-test="confirm" @click="submit">{{ t('assessments.submit') }}</button>
              <button type="button" class="btn-light" @click="confirming = false">{{ t('common.cancel') }}</button>
            </div>
            <div v-else class="flex gap-2">
              <button class="btn" :disabled="action.busy.value">{{ t('assessments.submit') }}</button>
              <button type="button" class="btn-light" @click="save">{{ t('common.save') }}</button>
            </div>
          </template>
        </form>
      </template>
    </article>
  </StateBlock>
</template>
