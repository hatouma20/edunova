<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { buildQuery, defaults, FIGURE_FORMS, formFor, GROUPS, labelOf, pick, readQuery, type Field, type FigureForm, type Row, type Values } from '../../lib/figureforms'
import FigureView from '../FigureView.vue'

/**
 * L'outil « Figure » : on choisit un type de figure, on remplit des cases (noms des points, longueurs,
 * valeurs) et la figure se dessine en direct. Aucune syntaxe à connaître.
 */
const props = defineProps<{ figure?: { name: string; query: string; alt: string } }>()
const emit = defineEmits<{ confirm: [figure: { name: string; query: string; alt: string }]; cancel: [] }>()
const { t, locale } = useI18n()

const existing = props.figure ? formFor(props.figure.name, props.figure.query) : undefined
const form = ref<FigureForm | undefined>(existing)
const values = reactive<Values>(existing && props.figure ? readQuery(existing, props.figure.query) : {})
const alt = ref(props.figure?.alt ?? '')

function choose(next: FigureForm) {
  form.value = next
  for (const key of Object.keys(values)) delete values[key]
  Object.assign(values, defaults(next))
  alt.value = ''
}

const query = computed(() => (form.value ? buildQuery(form.value, values) : ''))
const cleanAlt = computed(() => alt.value.replace(/[\]\n]/g, ' ').trim())
const visible = computed(() => (form.value?.fields ?? []).filter((field) => !field.show || field.show(values)))
const label = (field: Field): string => labelOf(field, values, locale.value)

const rowsOf = (field: Extract<Field, { type: 'rows' }>): Row[] => values[field.key] as Row[]
function addRow(field: Extract<Field, { type: 'rows' }>) {
  const rows = rowsOf(field)
  if (field.max && rows.length >= field.max) return
  rows.push(Object.fromEntries(field.cols.map((col) => [col.key, col.options?.[0]?.[0] ?? ''])))
}
const names = (key: string): string[] => values[key] as string[]
const checks = (key: string): string[] => values[key] as string[]
function toggle(key: string, option: string) {
  const list = checks(key)
  const at = list.indexOf(option)
  if (at >= 0) list.splice(at, 1)
  else list.push(option)
}
const range = (key: string): string[] => values[key] as string[]

function confirm() {
  if (form.value) emit('confirm', { name: form.value.name, query: query.value, alt: cleanAlt.value })
}
</script>

<template>
  <div class="fixed inset-0 z-50 flex overflow-y-auto bg-slate-900/50 p-3" role="dialog" aria-modal="true" :aria-label="t('editor.figure.title')" data-test="figure-dialog" @keydown.esc="emit('cancel')">
    <div class="card m-auto flex w-full max-w-4xl flex-col gap-3 bg-white">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <h2 class="text-lg font-bold">{{ form ? pick(form.title, locale) : t('editor.figure.title') }}</h2>
        <button v-if="form && !figure" type="button" class="btn-light" data-test="figure-back" @click="form = undefined">← {{ t('editor.figure.otherType') }}</button>
      </div>

      <!-- Choix du type de figure -->
      <template v-if="!form">
        <p class="text-sm text-slate-600">{{ t('editor.figure.choose') }}</p>
        <section v-for="group in GROUPS" :key="group.id" class="flex flex-col gap-2">
          <h3 class="text-sm font-bold text-slate-700">{{ pick(group.title, locale) }}</h3>
          <div class="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            <button v-for="item in FIGURE_FORMS.filter((f) => f.group === group.id)" :key="item.id" type="button" class="flex flex-col items-start rounded-xl border border-slate-200 p-3 text-start hover:border-indigo-400 hover:bg-indigo-50" :data-test="`figure-type-${item.id}`" @click="choose(item)">
              <span class="font-semibold">{{ pick(item.title, locale) }}</span>
              <span class="text-xs text-slate-500">{{ pick(item.blurb, locale) }}</span>
            </button>
          </div>
        </section>
      </template>

      <!-- Formulaire et aperçu -->
      <div v-else class="grid gap-4 lg:grid-cols-[1fr_20rem]">
        <div class="flex flex-col gap-3" data-test="figure-form">
          <div v-for="field in visible" :key="field.key" class="flex flex-col gap-1">
            <span v-if="field.type !== 'flag'" class="text-sm font-medium">{{ label(field) }}</span>

            <input v-if="field.type === 'text'" v-model="values[field.key] as string" class="input" dir="auto" :placeholder="field.ph" :aria-label="label(field)" />
            <input v-else-if="field.type === 'number'" v-model="values[field.key] as string" class="input w-32" inputmode="decimal" dir="ltr" :aria-label="label(field)" />
            <label v-else-if="field.type === 'flag'" class="flex items-center gap-2 text-sm"><input v-model="values[field.key] as boolean" type="checkbox" class="size-4" />{{ label(field) }}</label>
            <div v-else-if="field.type === 'names'" class="flex flex-wrap gap-2">
              <input v-for="(_, i) in field.def" :key="i" v-model="names(field.key)[i]" class="input w-16 text-center" dir="auto" maxlength="12" :aria-label="`${label(field)} ${i + 1}`" />
            </div>
            <select v-else-if="field.type === 'select'" v-model="values[field.key] as string" class="input" :aria-label="label(field)">
              <option v-for="[value, text] in field.options" :key="value" :value="value">{{ pick(text, locale) }}</option>
            </select>
            <div v-else-if="field.type === 'checks'" class="flex flex-wrap gap-2">
              <label v-for="option in field.options" :key="option" class="flex items-center gap-1 rounded-lg border border-slate-200 px-2 py-1 text-sm"><input type="checkbox" :checked="checks(field.key).includes(option)" @change="toggle(field.key, option)" />{{ option }}</label>
            </div>
            <div v-else-if="field.type === 'range'" class="flex items-center gap-2">
              <input v-model="range(field.key)[0]" class="input w-24" inputmode="decimal" dir="ltr" :aria-label="`${label(field)} min`" />
              <span aria-hidden="true">→</span>
              <input v-model="range(field.key)[1]" class="input w-24" inputmode="decimal" dir="ltr" :aria-label="`${label(field)} max`" />
            </div>
            <div v-else class="flex flex-col gap-1">
              <div v-for="(row, index) in rowsOf(field)" :key="index" class="flex flex-wrap items-center gap-1">
                <template v-for="col in field.cols" :key="col.key">
                  <select v-if="col.options" v-model="row[col.key]" class="input w-auto" :aria-label="pick(col.label, locale)">
                    <option v-for="[value, text] in col.options" :key="value" :value="value">{{ pick(text, locale) }}</option>
                  </select>
                  <input v-else v-model="row[col.key]" class="input min-w-0 flex-1" :class="col.kind === 'number' ? 'max-w-24' : ''" :dir="col.kind === 'number' ? 'ltr' : 'auto'" :inputmode="col.kind === 'number' ? 'decimal' : undefined" :placeholder="pick(col.label, locale)" :aria-label="pick(col.label, locale)" />
                </template>
                <button type="button" class="btn-light px-2" :aria-label="t('editor.remove')" @click="rowsOf(field).splice(index, 1)">✕</button>
              </div>
              <button v-if="!field.max || rowsOf(field).length < field.max" type="button" class="btn-light self-start" @click="addRow(field)">+ {{ pick(field.add, locale) }}</button>
            </div>
            <p v-if="field.hint" class="text-xs text-slate-500">{{ pick(field.hint, locale) }}</p>
          </div>
          <label class="field">{{ t('editor.figure.caption') }}<input v-model="alt" class="input" dir="auto" maxlength="160" /></label>
        </div>

        <div class="flex flex-col gap-2 lg:sticky lg:top-2 lg:self-start" data-test="figure-preview">
          <span class="text-xs text-slate-500">{{ t('common.preview') }}</span>
          <FigureView :name="form.name" :query="query" :alt="cleanAlt" />
        </div>
      </div>

      <div class="flex flex-wrap justify-end gap-2">
        <button type="button" class="btn-light" data-test="figure-cancel" @click="emit('cancel')">{{ t('common.cancel') }}</button>
        <button v-if="form" type="button" class="btn" data-test="figure-confirm" @click="confirm">{{ figure ? t('editor.figure.update') : t('editor.figure.insert') }}</button>
      </div>
    </div>
  </div>
</template>
