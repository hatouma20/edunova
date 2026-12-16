<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import ErrorMessage from '../../components/ErrorMessage.vue'
import RichText from '../../components/RichText.vue'
import { hasMarkup } from '../../lib/richtext'
import { useAction } from '../../lib/use'

/** Même limite que le serveur, pour refuser avant l'envoi. */
const MAX_SIZE = 10 * 1024 * 1024
/** Limite des fichiers joints à une leçon. */
const MAX_ATTACHMENT = 5 * 1024 * 1024

/** `ai` : état de l'assistant local ; l'import d'un document marche sans lui. */
const props = defineProps<{ courseId: string; ai?: { enabled: boolean; ready: boolean } }>()
const emit = defineEmits<{ added: [] }>()
const { t } = useI18n()
const action = useAction()

interface Draft { title: string; content: string; keep: boolean }
const mode = ref<'import' | 'ai'>('import')
const drafts = ref<Draft[]>([])
const source = ref<'import' | 'ai'>('import')
const notice = ref({ truncated: false, dropped: 0 })
const added = ref(0)
// Le fichier importé, joint tel quel à la première leçon (PDF et .docx seulement).
const original = ref<File | null>(null)
const attachOriginal = ref(true)
// PDF : `pages` garde la mise en page (formules, schémas) ; `text` extrait un texte modifiable.
const pdfMode = ref<'pages' | 'text'>('pages')
const canAttach = computed(() => {
  const file = original.value
  return source.value === 'import' && !!file && file.size <= MAX_ATTACHMENT && /\.(pdf|docx)$/i.test(file.name)
})
const form = ref({ description: '', lessons: 3 })
const base = computed(() => `/teacher/courses/${props.courseId}`)
const kept = computed(() => drafts.value.filter((item) => item.keep))
const aiReady = computed(() => !!props.ai?.enabled && props.ai.ready)

function show(lessons: { title: string; content: string }[], from: 'import' | 'ai', extra: { truncated?: boolean; dropped?: number } = {}) {
  drafts.value = lessons.map((item) => ({ ...item, keep: true }))
  source.value = from
  notice.value = { truncated: !!extra.truncated, dropped: extra.dropped ?? 0 }
  added.value = 0
}

async function pick(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  if (file.size > MAX_SIZE) action.error.value = 'file_too_large'
  else {
    await action.run(async () => {
      const draft = await api<{ lessons: { title: string; content: string }[]; truncated: boolean }>('POST', `${base.value}/import?mode=${pdfMode.value}&name=${encodeURIComponent(file.name)}`, file)
      show(draft.lessons, 'import', draft)
      original.value = file
    })
  }
  input.value = '' // permet de rechoisir le même fichier après une erreur
}

async function generate() {
  await action.run(async () => {
    const draft = await api<{ lessons: { title: string; content: string }[]; dropped: number }>('POST', `${base.value}/outline-draft`, form.value)
    show(draft.lessons, 'ai', draft)
  })
}

/** Les leçons relues sont ajoutées une à une, dans l'ordre ; rien n'est publié. */
async function addAll() {
  const items = kept.value
  let first = ''
  const ok = await action.run(async () => {
    for (const item of items) {
      const lesson = await api<{ id: string }>('POST', `${base.value}/lessons`, { title: item.title, content: item.content, video_url: null, questions: [] })
      first ||= lesson.id
      item.keep = false // une leçon déjà ajoutée ne sera pas envoyée deux fois si la suite échoue
    }
  })
  const file = original.value
  if (ok && first && file && attachOriginal.value && canAttach.value) {
    // Un échec ici ne perd rien : les leçons sont déjà ajoutées, le fichier se joint aussi à la main.
    await action.run(async () => {
      await api('POST', `/teacher/lessons/${first}/attachments?filename=${encodeURIComponent(file.name)}`, file)
    })
  }
  if (items.some((item) => !item.keep)) emit('added')
  if (ok) {
    added.value = items.length
    drafts.value = []
  }
}
</script>

<template>
  <section class="card mt-8 flex flex-col gap-4" aria-labelledby="quick-title">
    <h2 id="quick-title" class="text-lg font-bold">{{ t('courses.quick.title') }}</h2>
    <div class="flex flex-wrap gap-2" role="tablist">
      <button v-for="tab in (['import', 'ai'] as const)" :key="tab" type="button" role="tab" :aria-selected="mode === tab" class="rounded-full px-4 py-1.5 text-sm font-semibold transition" :class="mode === tab ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'" :data-test="`tab-${tab}`" @click="mode = tab">
        {{ t(tab === 'import' ? 'courses.quick.tabImport' : 'courses.quick.tabAi') }}
      </button>
    </div>

    <div v-if="mode === 'import'" class="flex flex-col gap-2">
      <p class="muted">{{ t('courses.quick.importHint') }}</p>
      <fieldset class="flex flex-col gap-1.5 text-sm" data-test="pdf-mode">
        <legend class="mb-1 font-semibold">{{ t('courses.quick.pdfMode') }}</legend>
        <label v-for="option in (['pages', 'text'] as const)" :key="option" class="flex items-start gap-2">
          <input v-model="pdfMode" type="radio" name="pdf-mode" :value="option" class="mt-1 size-4" />
          <span><strong>{{ t(`courses.quick.mode_${option}`) }}</strong> — {{ t(`courses.quick.mode_${option}_hint`) }}</span>
        </label>
      </fieldset>
      <label class="btn-light w-fit cursor-pointer">
        {{ t('courses.quick.choose') }}
        <input type="file" accept=".pdf,.docx,.doc,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,application/msword" class="sr-only" data-test="import-file" :disabled="action.busy.value" @change="pick" />
      </label>
    </div>

    <form v-else class="flex flex-col gap-3" data-test="ai-form" @submit.prevent="generate">
      <p class="muted">{{ t('courses.quick.aiHint') }}</p>
      <p v-if="!ai?.enabled" role="status" class="muted">{{ t('courses.quick.aiOff') }}</p>
      <p v-else-if="!ai.ready" role="status" class="muted">{{ t('assistant.starting') }}</p>
      <label class="field">
        {{ t('courses.quick.description') }}
        <textarea v-model="form.description" class="input" rows="4" maxlength="2000" :disabled="!aiReady" data-test="ai-description" />
      </label>
      <label class="field w-40">
        {{ t('courses.quick.count') }}
        <select v-model.number="form.lessons" class="input" :disabled="!aiReady">
          <option v-for="n in 5" :key="n" :value="n">{{ n }}</option>
        </select>
      </label>
      <button class="btn w-fit" :disabled="!aiReady || action.busy.value || form.description.trim().length < 20" data-test="ai-generate">{{ t('courses.quick.generate') }}</button>
    </form>

    <p v-if="action.busy.value" role="status" class="muted">{{ mode === 'ai' ? t('assistant.wait') : t('courses.quick.reading') }}</p>
    <ErrorMessage :code="action.error.value" />
    <p v-if="added" role="status" class="rounded-lg bg-emerald-50 p-3 text-emerald-800">{{ t('courses.quick.added', { count: added }) }}</p>

    <template v-if="drafts.length">
      <p class="flex items-center gap-2 rounded-xl border border-brand-200 bg-brand-50 p-3 text-brand-900">{{ t(source === 'ai' ? 'courses.quick.aiReview' : 'courses.quick.importReview') }}</p>
      <p v-if="notice.truncated" class="muted">{{ t('courses.quick.truncated') }}</p>
      <p v-if="notice.dropped" class="muted">{{ t('courses.quick.dropped', { count: notice.dropped }) }}</p>
      <ol class="flex flex-col gap-3">
        <li v-for="(item, index) in drafts" :key="index" class="rounded-xl border border-slate-200 p-3" :class="item.keep ? '' : 'opacity-50'" data-test="draft-lesson">
          <label class="mb-2 flex items-center gap-2 text-sm font-semibold"><input v-model="item.keep" type="checkbox" class="size-4" /> {{ t('courses.quick.keep') }}</label>
          <label class="field">
            {{ t('courses.quick.lessonTitle') }}
            <input v-model="item.title" class="input" minlength="3" maxlength="160" dir="auto" />
          </label>
          <label class="field mt-2">
            {{ t('courses.quick.lessonContent') }}
            <textarea v-model="item.content" class="input" rows="6" maxlength="20000" dir="auto" />
          </label>
          <div v-if="hasMarkup(item.content)" class="mt-2 rounded-lg bg-slate-50 p-3" data-test="draft-preview">
            <span class="mb-2 block text-xs text-slate-500">{{ t('courses.quick.preview') }}</span>
            <RichText :text="item.content" :course-id="courseId" small />
          </div>
        </li>
      </ol>
      <label v-if="canAttach" class="flex items-center gap-2 text-sm"><input v-model="attachOriginal" type="checkbox" class="size-4" data-test="attach-original" /> {{ t('courses.quick.attachOriginal') }}</label>
      <div class="flex flex-wrap gap-2">
        <button type="button" class="btn" :disabled="!kept.length || action.busy.value" data-test="add-drafts" @click="addAll">{{ t('courses.quick.add', { count: kept.length }) }}</button>
        <button type="button" class="btn-light" @click="drafts = []">{{ t('courses.quick.discard') }}</button>
      </div>
    </template>
  </section>
</template>
