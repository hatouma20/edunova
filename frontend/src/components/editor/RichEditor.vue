<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { nextId, parseBlocks, serializeBlocks, type Block } from '../../lib/richdoc'
import RichText from '../RichText.vue'
import FigureDialog from './FigureDialog.vue'
import FormulaDialog from './FormulaDialog.vue'
import InlineEditor, { type InlineApi } from './InlineEditor.vue'

/**
 * Éditeur de contenu pour l'enseignant : une barre d'outils (titres, gras, listes, tableaux, formules,
 * figures, encadrés « Théorème / Définition… ») et un texte qui s'affiche exactement comme pour l'élève,
 * sans aucun symbole. L'enregistrement reste le balisage habituel (`modelValue`).
 */
const props = defineProps<{ modelValue: string; courseId?: string; imagePath?: string; compact?: boolean; label?: string; placeholder?: string; minHeight?: string }>()
const emit = defineEmits<{ 'update:modelValue': [value: string] }>()
const { t } = useI18n()

const empty = (): Block => ({ id: nextId(), kind: 'p', text: '' })
const read = (value: string): Block[] => {
  const blocks = parseBlocks(value)
  return blocks.length ? blocks : [empty()]
}
const blocks = ref<Block[]>(read(props.modelValue))
let last = props.modelValue
const mode = ref<'visual' | 'code'>('visual')
const code = ref('')
const activeIndex = ref(-1)
const activeApi = ref<InlineApi>()
const focusKey = ref('')
const root = ref<HTMLElement>()

watch(blocks, () => {
  const value = serializeBlocks(blocks.value)
  if (value !== last) {
    last = value
    emit('update:modelValue', value)
  }
}, { deep: true })
watch(() => props.modelValue, (value) => {
  if (value !== last) {
    last = value
    blocks.value = read(value)
    code.value = value
  }
})

/* ---------- Édition des blocs ---------- */

const isEmptyParagraph = (block: Block | undefined): boolean => block?.kind === 'p' && !block.text.trim()
const TEXTUAL: Block['kind'][] = ['p', 'h', 'ul', 'ol', 'callout']

function insertBlock(block: Block, focus = true) {
  const list = blocks.value
  let index = activeIndex.value >= 0 && activeIndex.value < list.length ? activeIndex.value : list.length - 1
  if (isEmptyParagraph(list[index])) list.splice(index, 1, block)
  else {
    index += 1
    list.splice(index, 0, block)
  }
  // Après une figure, une formule ou un tableau, on garde toujours une ligne pour continuer à écrire.
  if (!TEXTUAL.includes(block.kind) && index === list.length - 1) list.push(empty())
  activeIndex.value = index
  if (focus) focusKey.value = block.kind === 'ul' || block.kind === 'ol' ? `${block.id}:0` : block.kind === 'table' ? `${block.id}:0:0` : String(block.id)
}

function remove(index: number) {
  const list = blocks.value
  list.splice(index, 1)
  if (!list.length) list.push(empty())
  activeIndex.value = Math.max(0, Math.min(index - 1, list.length - 1))
}

function move(index: number, by: -1 | 1) {
  const list = blocks.value
  const to = index + by
  if (to < 0 || to >= list.length) return
  const [item] = list.splice(index, 1)
  if (item) list.splice(to, 0, item)
  activeIndex.value = to
}

/** Met le curseur à la fin du champ précédent après la suppression d'un bloc ou d'un élément. */
async function focusBefore(editorIndex: number) {
  await nextTick()
  const editors = [...(root.value?.querySelectorAll<HTMLElement>('[data-test="inline-editor"]') ?? [])]
  const target = editors[Math.max(0, editorIndex - 1)]
  if (!target) return
  target.focus()
  const range = document.createRange()
  range.selectNodeContents(target)
  range.collapse(false)
  window.getSelection()?.removeAllRanges()
  window.getSelection()?.addRange(range)
}
function editorIndexOf(element: Element | null | undefined): number {
  const editors = [...(root.value?.querySelectorAll('[data-test="inline-editor"]') ?? [])]
  return element ? editors.indexOf(element.closest('[data-test="inline-editor"]') ?? element) : -1
}

function onEnter(index: number, tail: string, item?: number) {
  const list = blocks.value
  const block = list[index]
  if (!block) return
  if ((block.kind === 'ul' || block.kind === 'ol') && item !== undefined) {
    // Entrée sur un élément vide : on sort de la liste.
    if (!block.items[item]?.trim() && !tail) {
      block.items.splice(item, 1)
      const fresh = empty()
      list.splice(index + 1, 0, fresh)
      if (!block.items.length) list.splice(index, 1)
      focusKey.value = String(fresh.id)
      activeIndex.value = block.items.length ? index + 1 : index
      return
    }
    block.items.splice(item + 1, 0, tail)
    focusKey.value = `${block.id}:${item + 1}`
    return
  }
  const fresh: Block = { id: nextId(), kind: 'p', text: tail }
  list.splice(index + 1, 0, fresh)
  activeIndex.value = index + 1
  focusKey.value = String(fresh.id)
}

function onBackspaceEmpty(index: number, item?: number) {
  const block = blocks.value[index]
  if (!block) return
  const at = editorIndexOf(document.activeElement)
  if ((block.kind === 'ul' || block.kind === 'ol') && item !== undefined) {
    block.items.splice(item, 1)
    if (!block.items.length) remove(index)
  } else remove(index)
  void focusBefore(at)
}

function onPasteLines(index: number, lines: string[]) {
  const fresh = lines.map((text): Block => ({ id: nextId(), kind: 'p', text }))
  blocks.value.splice(index + 1, 0, ...fresh)
}

function setText(block: Block, value: string) {
  if (block.kind === 'p' || block.kind === 'h' || block.kind === 'callout') block.text = value
}

/* ---------- Barre d'outils ---------- */

function addHeading(level: 2 | 3) {
  const block = blocks.value[activeIndex.value]
  // Sur un paragraphe, le bouton le transforme en titre sans retaper le texte.
  if (block && (block.kind === 'p' || block.kind === 'h')) {
    blocks.value.splice(activeIndex.value, 1, { id: block.id, kind: 'h', level, text: block.text })
    if (block.kind === 'h' && block.level === level) blocks.value.splice(activeIndex.value, 1, { id: block.id, kind: 'p', text: block.text })
    return
  }
  insertBlock({ id: nextId(), kind: 'h', level, text: '' })
}
const addParagraph = () => {
  const block = blocks.value[activeIndex.value]
  if (block && (block.kind === 'h' || block.kind === 'callout')) blocks.value.splice(activeIndex.value, 1, { id: block.id, kind: 'p', text: block.text })
  else insertBlock(empty())
}
const addList = (ordered: boolean) => insertBlock({ id: nextId(), kind: ordered ? 'ol' : 'ul', items: [''] })
const addTable = () => insertBlock({ id: nextId(), kind: 'table', rows: [['', '', ''], ['', '', '']] })

const calloutKinds = computed(() => ['theorem', 'definition', 'property', 'remark', 'example', 'warning'].map((key) => ({ key, text: t(`editor.callouts.${key}`) })))
const calloutOpen = ref(false)
function addCallout(label: string) {
  calloutOpen.value = false
  insertBlock({ id: nextId(), kind: 'callout', text: `**${label} :** ` })
}

/* ---------- Formules et figures ---------- */

type FormulaTarget =
  | { type: 'inline'; api: InlineApi | undefined }
  | { type: 'edit'; apply: (latex: string) => void; latex: string }
  | { type: 'block'; block?: Extract<Block, { kind: 'equation' }> }
const formulaTarget = ref<FormulaTarget>()
const figureTarget = ref<{ block?: Extract<Block, { kind: 'fig' }> } | undefined>()

function openInlineFormula() {
  activeApi.value?.saveSelection()
  formulaTarget.value = { type: 'inline', api: activeApi.value }
}
const openBlockFormula = () => (formulaTarget.value = { type: 'block' })

function confirmFormula(latex: string) {
  const target = formulaTarget.value
  formulaTarget.value = undefined
  if (!target) return
  if (target.type === 'inline') {
    if (target.api) target.api.insertMath(latex)
    else insertBlock({ id: nextId(), kind: 'p', text: `$${latex}$` }, false)
  } else if (target.type === 'edit') target.apply(latex)
  else if (target.block) target.block.latex = latex
  else insertBlock({ id: nextId(), kind: 'equation', latex }, false)
}

function confirmFigure(figure: { name: string; query: string; alt: string }) {
  const target = figureTarget.value
  figureTarget.value = undefined
  if (target?.block) Object.assign(target.block, figure)
  else insertBlock({ id: nextId(), kind: 'fig', ...figure }, false)
}

/* ---------- Tableau ---------- */

function tableAdd(block: Extract<Block, { kind: 'table' }>, axis: 'row' | 'col') {
  if (axis === 'row') block.rows.push(Array.from({ length: block.rows[0]?.length ?? 2 }, () => ''))
  else block.rows.forEach((row) => row.push(''))
}
function tableRemove(block: Extract<Block, { kind: 'table' }>, axis: 'row' | 'col') {
  if (axis === 'row' && block.rows.length > 1) block.rows.pop()
  else if (axis === 'col' && (block.rows[0]?.length ?? 0) > 1) block.rows.forEach((row) => row.pop())
}
function onCellEnter(block: Extract<Block, { kind: 'table' }>, r: number, c: number) {
  if (r + 1 >= block.rows.length) tableAdd(block, 'row')
  focusKey.value = `${block.id}:${r + 1}:${c}`
}

/* ---------- Mode code (avancé) ---------- */

function toggleMode() {
  if (mode.value === 'visual') {
    code.value = serializeBlocks(blocks.value)
    mode.value = 'code'
  } else {
    blocks.value = read(code.value)
    last = serializeBlocks(blocks.value)
    mode.value = 'visual'
  }
}
watch(code, (value) => {
  if (mode.value === 'code' && value !== last) {
    last = value
    emit('update:modelValue', value)
  }
})

const placeholderText = computed(() => props.placeholder ?? t('editor.placeholder'))
onMounted(() => (activeIndex.value = -1))

/** Un bloc non textuel (formule, figure, image) est affiché par le rendu même de l'élève. */
const preview = (block: Block): string => serializeBlocks([block])
const BTN = 'inline-flex min-h-9 min-w-9 items-center justify-center gap-1 rounded-lg border border-transparent px-2 py-1 text-sm font-medium text-slate-700 hover:border-slate-300 hover:bg-white focus-visible:ring-2 focus-visible:ring-indigo-400'
</script>

<template>
  <div ref="root" class="flex flex-col overflow-visible rounded-xl border border-slate-300 bg-white font-normal text-slate-800" data-test="rich-editor">
    <div class="sticky top-0 z-20 flex flex-wrap items-center gap-1 rounded-t-xl border-b border-slate-200 bg-slate-50 p-1.5" role="toolbar" :aria-label="t('editor.toolbar')" data-test="editor-toolbar">
      <template v-if="mode === 'visual'">
        <button type="button" :class="BTN" :title="t('editor.title')" data-test="tool-h2" @mousedown.prevent @click="addHeading(2)"><span class="text-base font-extrabold">T</span><span class="hidden sm:inline">{{ t('editor.title') }}</span></button>
        <button type="button" :class="BTN" :title="t('editor.subtitle')" data-test="tool-h3" @mousedown.prevent @click="addHeading(3)"><span class="font-bold">T</span><span class="hidden sm:inline">{{ t('editor.subtitle') }}</span></button>
        <button type="button" :class="BTN" :title="t('editor.paragraph')" data-test="tool-p" @mousedown.prevent @click="addParagraph"><span>¶</span><span class="hidden lg:inline">{{ t('editor.paragraph') }}</span></button>
        <span class="mx-1 h-6 w-px bg-slate-300" aria-hidden="true" />
        <button type="button" :class="BTN" :title="t('editor.bold')" data-test="tool-bold" :disabled="!activeApi" @mousedown.prevent @click="activeApi?.bold()"><b>B</b></button>
        <button type="button" :class="BTN" :title="t('editor.italic')" data-test="tool-italic" :disabled="!activeApi" @mousedown.prevent @click="activeApi?.italic()"><i>I</i></button>
        <span class="mx-1 h-6 w-px bg-slate-300" aria-hidden="true" />
        <button type="button" :class="BTN" :title="t('editor.bullets')" data-test="tool-ul" @mousedown.prevent @click="addList(false)">• <span class="hidden lg:inline">{{ t('editor.bullets') }}</span></button>
        <button type="button" :class="BTN" :title="t('editor.numbered')" data-test="tool-ol" @mousedown.prevent @click="addList(true)">1. <span class="hidden lg:inline">{{ t('editor.numbered') }}</span></button>
        <button type="button" :class="BTN" :title="t('editor.table')" data-test="tool-table" @mousedown.prevent @click="addTable">▦ <span class="hidden lg:inline">{{ t('editor.table') }}</span></button>
        <span class="mx-1 h-6 w-px bg-slate-300" aria-hidden="true" />
        <button type="button" :class="BTN" :title="t('editor.formulaInline')" data-test="tool-formula" @mousedown.prevent @click="openInlineFormula"><span class="font-serif italic">fx</span><span class="hidden sm:inline">{{ t('editor.formula.button') }}</span></button>
        <button type="button" :class="BTN" :title="t('editor.formulaBlock')" data-test="tool-equation" @mousedown.prevent @click="openBlockFormula"><span class="font-serif">∑</span><span class="hidden lg:inline">{{ t('editor.formulaBlock') }}</span></button>
        <button type="button" :class="BTN" :title="t('editor.figure.title')" data-test="tool-figure" @mousedown.prevent @click="figureTarget = {}">△ <span class="hidden sm:inline">{{ t('editor.figure.button') }}</span></button>
        <div class="relative">
          <button type="button" :class="BTN" :aria-expanded="calloutOpen" :title="t('editor.callout')" data-test="tool-callout" @mousedown.prevent @click="calloutOpen = !calloutOpen">▭ <span class="hidden sm:inline">{{ t('editor.callout') }}</span> ▾</button>
          <ul v-if="calloutOpen" class="absolute start-0 top-full z-30 mt-1 w-44 rounded-xl border border-slate-200 bg-white p-1 shadow-lg" role="menu">
            <li v-for="item in calloutKinds" :key="item.key" role="none"><button type="button" role="menuitem" class="w-full rounded-lg px-3 py-2 text-start text-sm hover:bg-indigo-50" :data-test="`callout-${item.key}`" @mousedown.prevent @click="addCallout(item.text)">{{ item.text }}</button></li>
          </ul>
        </div>
      </template>
      <button type="button" class="btn-light ms-auto text-xs" data-test="tool-mode" @click="toggleMode">{{ mode === 'visual' ? t('editor.codeMode') : t('editor.visualMode') }}</button>
    </div>

    <!-- Éditeur visuel -->
    <div v-if="mode === 'visual'" class="flex flex-col gap-1 p-3" :class="compact ? '' : 'text-lg'" :style="minHeight ? { minHeight } : undefined" data-test="editor-body">
      <div
        v-for="(block, index) in blocks"
        :key="block.id"
        class="group relative rounded-lg border border-transparent px-1 py-0.5 hover:border-slate-200 focus-within:border-indigo-200"
        :data-test="`block-${block.kind}`"
        @focusin="activeIndex = index"
        @click="activeIndex = index"
      >
        <div class="absolute -top-3 end-1 z-10 hidden gap-0.5 rounded-lg border border-slate-200 bg-white p-0.5 shadow-sm group-focus-within:flex group-hover:flex">
          <button type="button" class="rounded px-1.5 text-xs hover:bg-slate-100" :aria-label="t('editor.moveUp')" :disabled="index === 0" @mousedown.prevent @click="move(index, -1)">↑</button>
          <button type="button" class="rounded px-1.5 text-xs hover:bg-slate-100" :aria-label="t('editor.moveDown')" :disabled="index === blocks.length - 1" @mousedown.prevent @click="move(index, 1)">↓</button>
          <button v-if="block.kind === 'equation'" type="button" class="rounded px-1.5 text-xs hover:bg-slate-100" data-test="edit-equation" @click="formulaTarget = { type: 'block', block }">✎ {{ t('editor.edit') }}</button>
          <button v-if="block.kind === 'fig'" type="button" class="rounded px-1.5 text-xs hover:bg-slate-100" data-test="edit-figure" @click="figureTarget = { block }">✎ {{ t('editor.edit') }}</button>
          <button type="button" class="rounded px-1.5 text-xs text-rose-700 hover:bg-rose-50" :aria-label="t('editor.remove')" data-test="block-remove" @mousedown.prevent @click="remove(index)">✕</button>
        </div>

        <InlineEditor v-if="block.kind === 'p'" :model-value="block.text" multiline :placeholder="placeholderText" :label="label" :autofocus="focusKey === String(block.id)" @update:model-value="setText(block, $event)" @enter="onEnter(index, $event)" @backspace-empty="onBackspaceEmpty(index)" @focus="activeApi = $event" @edit-math="formulaTarget = { type: 'edit', ...$event }" @paste-lines="onPasteLines(index, $event)" />

        <InlineEditor v-else-if="block.kind === 'h'" :model-value="block.text" :placeholder="t('editor.titlePlaceholder')" :autofocus="focusKey === String(block.id)" :class="block.level === 2 ? 'text-2xl font-extrabold text-slate-900' : 'text-xl font-bold text-slate-900'" @update:model-value="setText(block, $event)" @enter="onEnter(index, $event)" @backspace-empty="onBackspaceEmpty(index)" @focus="activeApi = $event" @edit-math="formulaTarget = { type: 'edit', ...$event }" />

        <component :is="block.kind" v-else-if="block.kind === 'ul' || block.kind === 'ol'" class="ps-6" :class="block.kind === 'ol' ? 'list-decimal' : 'list-disc'">
          <li v-for="(_, item) in block.items" :key="item">
            <InlineEditor :model-value="block.items[item] ?? ''" :placeholder="t('editor.itemPlaceholder')" :autofocus="focusKey === `${block.id}:${item}`" @update:model-value="block.items[item] = $event" @enter="onEnter(index, $event, item)" @backspace-empty="onBackspaceEmpty(index, item)" @focus="activeApi = $event" @edit-math="formulaTarget = { type: 'edit', ...$event }" />
          </li>
        </component>

        <aside v-else-if="block.kind === 'callout'" class="rounded-xl border-s-4 border-indigo-500 bg-indigo-50 px-3 py-2 text-indigo-950">
          <InlineEditor :model-value="block.text" multiline :placeholder="t('editor.calloutPlaceholder')" :autofocus="focusKey === String(block.id)" @update:model-value="setText(block, $event)" @enter="onEnter(index, $event)" @backspace-empty="onBackspaceEmpty(index)" @focus="activeApi = $event" @edit-math="formulaTarget = { type: 'edit', ...$event }" />
        </aside>

        <div v-else-if="block.kind === 'table'" class="flex flex-col gap-2">
          <div class="overflow-x-auto">
            <table class="w-full border-collapse text-start">
              <tbody>
                <tr v-for="(row, r) in block.rows" :key="r" :class="r === 0 && block.rows.length > 1 ? 'bg-slate-50 font-semibold' : ''">
                  <td v-for="(_, c) in row" :key="c" class="min-w-24 border border-slate-300 p-0 align-top">
                    <InlineEditor :model-value="row[c] ?? ''" plain :label="`${r + 1}-${c + 1}`" :autofocus="focusKey === `${block.id}:${r}:${c}`" @update:model-value="row[c] = $event" @enter="onCellEnter(block, r, c)" @focus="activeApi = $event" @edit-math="formulaTarget = { type: 'edit', ...$event }" />
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="flex flex-wrap gap-1 text-xs">
            <button type="button" class="btn-light" @click="tableAdd(block, 'row')">+ {{ t('editor.row') }}</button>
            <button type="button" class="btn-light" @click="tableAdd(block, 'col')">+ {{ t('editor.column') }}</button>
            <button type="button" class="btn-light" :disabled="block.rows.length < 2" @click="tableRemove(block, 'row')">− {{ t('editor.row') }}</button>
            <button type="button" class="btn-light" :disabled="(block.rows[0]?.length ?? 0) < 2" @click="tableRemove(block, 'col')">− {{ t('editor.column') }}</button>
          </div>
        </div>

        <div v-else class="cursor-default py-1" data-test="block-preview">
          <RichText :text="preview(block)" :course-id="courseId" :image-path="imagePath" small />
        </div>
      </div>
    </div>

    <!-- Mode code, pour qui connaît le balisage -->
    <div v-else class="flex flex-col gap-2 p-3">
      <p class="text-xs text-amber-800">{{ t('editor.codeNote') }}</p>
      <textarea v-model="code" class="input font-mono text-sm" dir="auto" rows="12" :aria-label="label ?? t('courses.content')" data-test="editor-code" />
    </div>

    <FormulaDialog v-if="formulaTarget" :latex="formulaTarget.type === 'edit' ? formulaTarget.latex : formulaTarget.type === 'block' ? formulaTarget.block?.latex : undefined" :display="formulaTarget.type === 'block'" @confirm="confirmFormula" @cancel="formulaTarget = undefined" />
    <FigureDialog v-if="figureTarget" :figure="figureTarget.block ? { name: figureTarget.block.name, query: figureTarget.block.query, alt: figureTarget.block.alt } : undefined" @confirm="confirmFigure" @cancel="figureTarget = undefined" />
  </div>
</template>
