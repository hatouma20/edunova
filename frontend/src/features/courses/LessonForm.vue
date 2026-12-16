<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import ErrorMessage from '../../components/ErrorMessage.vue'
import MathPreview from '../../components/MathPreview.vue'
import RichText from '../../components/RichText.vue'
import { hasMarkup } from '../../lib/richtext'
import { useAction } from '../../lib/use'

export interface LessonData {
  title: string
  content: string
  video_url: string | null
  questions: { prompt: string; choices: string[]; answer: number; explanation: string }[]
}

/** `draftFor` : cours pour lequel l'assistant local peut proposer des questions. */
/** `courseId` : cours de la leçon, pour afficher ses images dans l'aperçu. */
const props = defineProps<{ lesson?: LessonData; draftFor?: string; courseId?: string }>()
const emit = defineEmits<{ save: [body: LessonData] }>()
const { t } = useI18n()
const drafting = useAction()
const drafted = ref(false)
const dropped = ref(0)
// Saisie : un choix par ligne, réponse numérotée à partir de 1.
function toFields(q: LessonData['questions'][number]) {
  return { ...q, choices: q.choices.join('\n'), answer: q.answer + 1 }
}
const form = reactive({
  title: props.lesson?.title ?? '',
  content: props.lesson?.content ?? '',
  video_url: props.lesson?.video_url ?? '',
  questions: (props.lesson?.questions ?? []).map(toFields),
})

/** Un aperçu n'est utile que si le texte contient du balisage. */
const formatted = computed(() => hasMarkup(form.content))

const add = () => form.questions.push({ prompt: '', choices: '', answer: 1, explanation: '' })

/** Les propositions rejoignent le formulaire : rien n'est enregistré sans l'enseignant. */
async function draft() {
  await drafting.run(async () => {
    const body = { title: form.title, content: form.content }
    const proposal = await api<Pick<LessonData, 'questions'> & { dropped: number }>('POST', `/teacher/courses/${props.draftFor}/quiz-draft`, body)
    form.questions.push(...proposal.questions.map(toFields))
    dropped.value = proposal.dropped
    drafted.value = true
  })
}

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
  <form class="flex flex-col gap-3" data-test="lesson-form" @submit.prevent="save">
    <label class="field">{{ t('courses.title') }}<input v-model="form.title" class="input" dir="auto" required minlength="3" maxlength="160" /></label>
    <label class="field">{{ t('courses.content') }}<textarea v-model="form.content" class="input" dir="auto" rows="8" required maxlength="20000" /></label>
    <p class="muted text-xs">{{ t('courses.formatHint') }}</p>
    <div v-if="formatted" class="rounded-lg bg-slate-50 p-3" data-test="format-preview">
      <span class="mb-2 block text-xs text-slate-500">{{ t('courses.quick.preview') }}</span>
      <RichText :text="form.content" :course-id="courseId" small />
    </div>
    <MathPreview v-else :text="form.content" />
    <label class="field">{{ t('profile.videoUrl') }}<input v-model="form.video_url" type="url" pattern="https://.*" class="input" /></label>
    <fieldset v-for="(question, index) in form.questions" :key="index" class="card flex flex-col gap-2">
      <legend class="px-1 text-sm font-medium">{{ t('courses.question') }} {{ index + 1 }}</legend>
      <input v-model="question.prompt" class="input" dir="auto" required :aria-label="t('courses.question')" />
      <MathPreview :text="question.prompt" />
      <label class="field">{{ t('courses.choices') }}<textarea v-model="question.choices" class="input" dir="auto" rows="3" required /></label>
      <label class="field">{{ t('courses.answer') }}<input v-model.number="question.answer" type="number" min="1" max="6" class="input w-24" required /></label>
      <label class="field">{{ t('courses.explanation') }}<input v-model="question.explanation" class="input" dir="auto" maxlength="2000" /></label>
      <button type="button" class="btn-light self-start" @click="form.questions.splice(index, 1)">{{ t('courses.removeQuestion') }}</button>
    </fieldset>
    <p v-if="drafted" role="status" class="rounded-lg bg-amber-50 p-3">
      {{ t('assistant.review') }}
      <span v-if="dropped"> {{ t('assistant.dropped', { count: dropped }) }}</span>
    </p>
    <p v-if="drafting.busy.value" role="status" class="text-sm text-slate-600">{{ t('assistant.wait') }}</p>
    <ErrorMessage :code="drafting.error.value" />
    <div class="flex flex-wrap gap-2">
      <button
        v-if="draftFor"
        type="button"
        class="btn-light"
        data-test="draft-quiz"
        :disabled="drafting.busy.value || form.title.trim().length < 3 || form.content.trim().length < 20"
        @click="draft"
      >
        {{ t('assistant.draft') }}
      </button>
      <button type="button" class="btn-light" @click="add">{{ t('courses.addQuestion') }}</button>
      <button class="btn">{{ t('common.save') }}</button>
    </div>
  </form>
</template>
