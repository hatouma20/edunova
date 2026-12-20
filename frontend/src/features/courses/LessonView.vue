<script setup lang="ts">
import { computed, ref, shallowRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRoute } from 'vue-router'
import { api } from '../../api/client'
import type { Attachment, Course } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import ErrorMessage from '../../components/ErrorMessage.vue'
import ProgressBar from '../../components/ProgressBar.vue'
import RichText from '../../components/RichText.vue'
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

// Les autres leçons du cours : position, précédente et suivante. Facultatif, sans effet sur la leçon.
const course = shallowRef<Pick<Course, 'title' | 'lessons'>>()
watch(data, async (lesson) => {
  if (lesson) course.value = await api<Course>('GET', `/courses/${lesson.course_id}`).catch(() => undefined)
})
const position = computed(() => course.value?.lessons.findIndex((lesson) => lesson.id === id) ?? -1)
const previous = computed(() => (position.value > 0 ? course.value!.lessons[position.value - 1] : undefined))
const next = computed(() => (position.value >= 0 ? course.value!.lessons[position.value + 1] : undefined))

async function sendReport() {
  sent.value = await report.run(() => api('POST', `/lessons/${id}/report`, { reason: reason.value }))
}

async function submit() {
  await action.run(async () => {
    result.value = await api<Result>('POST', `/lessons/${id}/submit`, { answers: answers.value })
  })
}

/** Après la correction : la bonne réponse en vert, une mauvaise réponse choisie en rouge. */
function choiceState(question: number, choice: number): 'right' | 'wrong' | 'idle' {
  const correction = result.value?.corrections[question]
  if (!correction) return 'idle'
  if (choice === correction.answer) return 'right'
  return answers.value[question] === choice ? 'wrong' : 'idle'
}
</script>

<template>
  <StateBlock :loading="loading" :error="error">
    <article v-if="data" class="mx-auto max-w-3xl">
      <RouterLink :to="`/courses/${data.course_id}`" class="inline-flex items-center gap-1 text-sm font-semibold text-brand-700 hover:underline">
        <span class="rotate-180 rtl:rotate-0"><AppIcon name="arrow" class="size-4" /></span>
        {{ t('courses.back') }}<template v-if="course"> · <bdi>{{ course.title }}</bdi></template>
      </RouterLink>

      <div v-if="position >= 0 && course" class="mt-4">
        <p class="mb-1.5 text-sm font-semibold text-slate-600">{{ t('courses.lessonOf', { n: position + 1, total: course.lessons.length }) }}</p>
        <ProgressBar :value="position + 1" :max="course.lessons.length" :label="t('courses.lessonOf', { n: position + 1, total: course.lessons.length })" />
      </div>

      <h1 class="mb-6 mt-5 text-3xl font-extrabold text-slate-900" dir="auto">{{ data.title }}</h1>
      <!-- Mise en forme simple lue par `parseRich` : aucun HTML saisi n'est interprété. -->
      <div class="card p-5 sm:p-8">
        <RichText :text="data.content" :course-id="data.course_id" />
      </div>
      <a v-if="data.video_url" :href="data.video_url" rel="noopener noreferrer" target="_blank" class="btn-light mt-4">
        <AppIcon name="play" class="size-4" />{{ t('teachers.video') }}
      </a>
      <LessonFiles :files="data.attachments" />

      <form v-if="data.questions.length" class="mt-10 flex flex-col gap-5" @submit.prevent="submit">
        <h2 class="text-2xl font-extrabold">{{ t('courses.quiz') }}</h2>
        <fieldset v-for="(question, index) in data.questions" :key="index" class="card flex flex-col gap-3" dir="auto">
          <legend class="sr-only">{{ isolateMath(question.prompt) }}</legend>
          <p class="text-sm font-semibold text-brand-700" aria-hidden="true">{{ t('courses.questionN', { n: index + 1 }) }}</p>
          <RichText :text="question.prompt" class="font-bold" aria-hidden="true" />
          <label
            v-for="(choice, value) in question.choices"
            :key="value"
            class="flex min-h-12 cursor-pointer items-center gap-3 rounded-xl border-2 px-4 py-2.5 transition has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-brand-600"
            :class="{
              'border-slate-200 bg-surface hover:border-brand-300 has-[:checked]:border-brand-600 has-[:checked]:bg-brand-50': choiceState(index, value) === 'idle',
              'border-emerald-500 bg-emerald-50': choiceState(index, value) === 'right',
              'border-rose-400 bg-rose-50': choiceState(index, value) === 'wrong',
            }"
          >
            <input v-model="answers[index]" type="radio" :name="`q${index}`" :value="value" required class="size-5 shrink-0 accent-brand-600" />
            <RichText :text="choice" small class="flex-1" />
            <span v-if="choiceState(index, value) === 'right'" class="pill pill-success"><AppIcon name="check" class="size-3.5" />{{ t('courses.correctChoice') }}</span>
            <span v-else-if="choiceState(index, value) === 'wrong'" class="pill pill-danger">{{ t('courses.yourChoice') }}</span>
          </label>
          <div v-if="result" class="flex flex-col gap-2 rounded-xl p-3" :class="result.corrections[index]?.correct ? 'bg-emerald-50 text-emerald-950' : 'bg-amber-50 text-amber-950'" data-test="explanation">
            <strong>{{ t(result.corrections[index]?.correct ? 'courses.right' : 'courses.wrong') }}</strong>
            <RichText :text="result.corrections[index]?.explanation ?? ''" small />
          </div>
        </fieldset>
        <ErrorMessage :code="action.error.value" />
        <div v-if="result" role="status" class="card flex flex-col gap-3 border-brand-200 bg-brand-50">
          <p class="text-xl font-extrabold text-brand-900" dir="ltr">{{ t('courses.score', { score: result.score, total: result.total }) }}</p>
          <ProgressBar :value="result.score" :max="result.total" :label="t('courses.score', { score: result.score, total: result.total })" />
        </div>
        <button class="btn self-start px-8" :disabled="action.busy.value">{{ t('courses.check') }}</button>
      </form>

      <nav v-if="previous || next" class="mt-8 flex flex-wrap justify-between gap-3">
        <RouterLink v-if="previous" :to="`/lessons/${previous.id}`" class="btn-light">
          <span class="rotate-180 rtl:rotate-0"><AppIcon name="arrow" class="size-4" /></span>{{ t('courses.previousLesson') }}
        </RouterLink>
        <span v-else />
        <RouterLink v-if="next" :to="`/lessons/${next.id}`" class="btn">
          {{ t('courses.nextLesson') }}<span class="rtl:rotate-180"><AppIcon name="arrow" class="size-4" /></span>
        </RouterLink>
      </nav>

      <section v-if="auth.user?.role === 'student' || auth.user?.role === 'parent'" class="mt-10 border-t border-slate-200 pt-4">
        <p v-if="sent" role="status" class="rounded-xl bg-emerald-50 p-3">{{ t('reports.sent') }}</p>
        <button v-else-if="!reporting" type="button" class="min-h-11 text-sm text-slate-600 underline" data-test="report" @click="reporting = true">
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
