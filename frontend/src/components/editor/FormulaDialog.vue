<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { normalizeLatex, toAscii, toLatex } from '../../lib/mathinput'
import MathView from '../MathView.vue'

/**
 * Éditeur de formule pour qui ne connaît pas LaTeX : on écrit comme sur une calculatrice (`(x+1)/(x-2)`,
 * `x^2`, `sqrt(x)`), on peut cliquer sur les touches ci-dessous, et la vraie formule s'affiche en direct.
 */
const props = defineProps<{ latex?: string; display?: boolean }>()
const emit = defineEmits<{ confirm: [latex: string]; cancel: [] }>()
const { t } = useI18n()

// Une formule déjà enregistrée est rouverte sous sa forme simple ; si elle ne s'y prête pas, on garde son code.
const advanced = ref(false)
let initial = ''
const reopened = props.latex ? toAscii(props.latex) : ''
if (props.latex && (reopened === null || normalizeLatex(toLatex(reopened)) !== normalizeLatex(props.latex))) {
  advanced.value = true
  initial = props.latex
} else initial = reopened ?? ''
const typed = ref(initial)
const input = ref<HTMLInputElement | HTMLTextAreaElement>()

const result = computed(() => (advanced.value ? typed.value.trim() : toLatex(typed.value)))

interface Key { label: string; text: string; select?: [number, number]; title?: string }
const GROUPS = computed((): { title: string; keys: Key[] }[] => [
  {
    title: t('editor.formula.structures'),
    keys: [
      { label: 'a⁄b', text: '(a)/(b)', select: [1, 2], title: t('editor.formula.fraction') },
      { label: 'x²', text: 'x^2', select: [2, 3], title: t('editor.formula.power') },
      { label: 'xₙ', text: 'x_n', select: [2, 3], title: t('editor.formula.index') },
      { label: '√x', text: 'sqrt(x)', select: [5, 6], title: t('editor.formula.root') },
      { label: '∛x', text: 'root(3)(x)', select: [5, 6], title: t('editor.formula.nthRoot') },
      { label: '|x|', text: 'abs(x)', select: [4, 5], title: t('editor.formula.abs') },
      { label: 'AB⃗', text: 'vec(AB)', select: [4, 6], title: t('editor.formula.vector') },
      { label: 'Ā', text: 'bar(A)', select: [4, 5], title: t('editor.formula.bar') },
      { label: 'ABC^', text: 'hat(ABC)', select: [4, 7], title: t('editor.formula.hat') },
    ],
  },
  {
    title: t('editor.formula.operators'),
    keys: ['×', '÷', '±', '≤', '≥', '≠', '≈', '→', '⇒', '⇔', '°', '%', '∞', 'π'].map((text) => ({ label: text, text })),
  },
  {
    title: t('editor.formula.sets'),
    keys: ['ℝ', 'ℕ', 'ℤ', 'ℚ', '∈', '∉', '⊂', '∪', '∩', '∅', '∀', '∃'].map((text) => ({ label: text, text })),
  },
  {
    title: t('editor.formula.greek'),
    keys: ['α', 'β', 'γ', 'δ', 'ε', 'θ', 'λ', 'μ', 'σ', 'φ', 'ω', 'Δ', 'Ω'].map((text) => ({ label: text, text })),
  },
  {
    title: t('editor.formula.functions'),
    keys: [
      { label: 'sin', text: 'sin(x)', select: [4, 5] }, { label: 'cos', text: 'cos(x)', select: [4, 5] }, { label: 'tan', text: 'tan(x)', select: [4, 5] },
      { label: 'ln', text: 'ln(x)', select: [3, 4] }, { label: 'eˣ', text: 'exp(x)', select: [4, 5] }, { label: 'lim', text: 'lim_(x->0) f(x)', select: [8, 9] },
      { label: '∑', text: 'sum_(i=1)^n u_i', select: [4, 7] }, { label: '∫', text: 'int_a^b f(x) dx', select: [4, 5] },
    ],
  },
  {
    title: t('editor.formula.geometry'),
    keys: [
      ...['∥', '⊥', '∠', '△'].map((text): Key => ({ label: text, text })),
      { label: '(AB)', text: '(AB)', select: [1, 3], title: t('editor.formula.line') },
      { label: '[AB]', text: '[AB]', select: [1, 3], title: t('editor.formula.segment') },
      { label: 'AB', text: 'AB', select: [0, 2], title: t('editor.formula.length') },
    ],
  },
])

function press(key: Key) {
  const field = input.value
  if (!field) return
  const start = field.selectionStart ?? typed.value.length
  const end = field.selectionEnd ?? start
  const chosen = typed.value.slice(start, end)
  let text = key.text
  // Une sélection existante prend la place de la case à remplir : « x » devient « (x)/(b) ».
  if (chosen && key.select) text = key.text.slice(0, key.select[0]) + chosen + key.text.slice(key.select[1])
  typed.value = typed.value.slice(0, start) + text + typed.value.slice(end)
  const from = start + (key.select && !chosen ? key.select[0] : text.length)
  const to = start + (key.select && !chosen ? key.select[1] : text.length)
  void nextTick(() => {
    field.focus()
    field.setSelectionRange(from, to)
  })
}

const EXAMPLES = ['(x+1)/(x-2)', 'x^2 - 5x + 6 = 0', 'sqrt(a^2 + b^2)', 'f(x) = 2x + 1', 'A = pi r^2']
const ready = computed(() => result.value.length > 0)
function confirm() {
  if (ready.value) emit('confirm', result.value)
}
onMounted(() => void nextTick(() => input.value?.focus()))
</script>

<template>
  <div class="fixed inset-0 z-50 flex overflow-y-auto bg-slate-900/50 p-3" role="dialog" aria-modal="true" :aria-label="t('editor.formula.title')" data-test="formula-dialog" @keydown.esc="emit('cancel')">
    <div class="card m-auto flex w-full max-w-2xl flex-col gap-3 bg-white">
      <h2 class="text-lg font-bold">{{ display ? t('editor.formula.titleDisplay') : t('editor.formula.title') }}</h2>
      <p class="text-sm text-slate-600">{{ advanced ? t('editor.formula.advancedNote') : t('editor.formula.help') }}</p>

      <textarea v-if="advanced" ref="input" v-model="typed" class="input font-mono" dir="ltr" rows="3" :aria-label="t('editor.formula.title')" data-test="formula-input" />
      <input v-else ref="input" v-model="typed" class="input text-lg" dir="ltr" :placeholder="t('editor.formula.placeholder')" :aria-label="t('editor.formula.title')" data-test="formula-input" @keydown.enter.prevent="confirm" />

      <div class="min-h-16 rounded-xl border border-slate-200 bg-slate-50 p-3" data-test="formula-preview">
        <span class="mb-1 block text-xs text-slate-500">{{ t('common.preview') }}</span>
        <MathView v-if="result" :latex="result" :display="true" />
        <p v-else class="text-sm text-slate-400">{{ t('editor.formula.empty') }}</p>
      </div>

      <template v-if="!advanced">
        <div v-for="group in GROUPS" :key="group.title" class="flex flex-wrap items-center gap-1">
          <span class="w-full text-xs font-semibold text-slate-500 sm:w-24">{{ group.title }}</span>
          <button v-for="key in group.keys" :key="key.label" type="button" class="min-w-9 rounded-lg border border-slate-200 bg-white px-2 py-1 text-base hover:border-indigo-400 hover:bg-indigo-50" :title="key.title" @mousedown.prevent @click="press(key)">{{ key.label }}</button>
        </div>
        <div class="flex flex-wrap items-center gap-2 text-sm">
          <span class="text-xs font-semibold text-slate-500">{{ t('editor.formula.examples') }}</span>
          <button v-for="example in EXAMPLES" :key="example" type="button" class="rounded-full bg-slate-100 px-3 py-1 hover:bg-indigo-100" dir="ltr" @click="typed = example">{{ example }}</button>
        </div>
      </template>

      <div class="flex flex-wrap justify-end gap-2">
        <button type="button" class="btn-light" data-test="formula-cancel" @click="emit('cancel')">{{ t('common.cancel') }}</button>
        <button type="button" class="btn" :disabled="!ready" data-test="formula-confirm" @click="confirm">{{ props.latex ? t('editor.formula.update') : t('editor.formula.insert') }}</button>
      </div>
    </div>
  </div>
</template>
