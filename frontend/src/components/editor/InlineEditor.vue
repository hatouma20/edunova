<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { fromRuns, toRuns, type Run } from '../../lib/richdoc'

/**
 * Un champ de texte « comme dans un traitement de texte » : gras, italique et formules s'affichent tels
 * quels, sans le moindre symbole de balisage. Le contenu est relu en balisage (`**gras**`, `$formule$`)
 * pour l'enregistrement ; rien n'est jamais interprété comme du HTML.
 */
const props = defineProps<{ modelValue: string; placeholder?: string; multiline?: boolean; label?: string; autofocus?: boolean; plain?: boolean }>()
const emit = defineEmits<{
  'update:modelValue': [value: string]
  /** Entrée : la fin du texte (après le curseur) part dans un nouveau bloc. */
  enter: [tail: string]
  backspaceEmpty: []
  focus: [api: InlineApi]
  editMath: [payload: { latex: string; apply: (latex: string) => void }]
  pasteLines: [lines: string[]]
}>()

export interface InlineApi {
  bold: () => void
  italic: () => void
  insertMath: (latex: string) => void
  insertText: (text: string) => void
  saveSelection: () => void
  focus: () => void
  focusEnd: () => void
}

const el = ref<HTMLElement>()
let last = props.modelValue
let saved: Range | null = null
const ZERO = '\u200b'

/** KaTeX n'est chargé qu'à la première formule ; d'ici là, la formule s'affiche en clair. */
let katexPromise: Promise<typeof import('katex')> | undefined
async function drawChip(chip: HTMLElement) {
  const latex = chip.dataset['latex'] ?? ''
  chip.textContent = latex
  katexPromise ??= import('katex')
  const { default: katex } = await katexPromise
  if (!chip.isConnected && !el.value?.contains(chip)) return
  katex.render(latex, chip, { output: 'mathml', throwOnError: false, strict: 'ignore', trust: false, maxSize: 20, maxExpand: 200 })
}

function makeChip(latex: string): HTMLElement {
  const chip = document.createElement('span')
  chip.className = 'math-chip mx-0.5 inline-block cursor-pointer rounded bg-indigo-50 px-1 align-middle text-indigo-950 ring-1 ring-indigo-100 hover:ring-indigo-400'
  chip.contentEditable = 'false'
  chip.dataset['latex'] = latex
  chip.setAttribute('dir', 'ltr')
  chip.title = '✎'
  void drawChip(chip)
  return chip
}

function render(markup: string) {
  const root = el.value
  if (!root) return
  root.replaceChildren()
  const runs = toRuns(markup)
  runs.forEach((run, index) => {
    if (run.math) {
      root.append(makeChip(run.text))
      // Un point d'arrêt pour le curseur après une formule en fin de ligne.
      const next = runs[index + 1]
      if (!next || next.math) root.append(document.createTextNode(ZERO))
      return
    }
    let node: Node = document.createDocumentFragment()
    const parts = run.text.split('\n')
    parts.forEach((part, i) => {
      if (i) (node as DocumentFragment).append(document.createElement('br'))
      if (part) (node as DocumentFragment).append(document.createTextNode(part))
    })
    if (run.bold || run.italic) {
      const wrapper = document.createElement(run.bold ? 'b' : 'i')
      wrapper.append(node)
      node = wrapper
    }
    root.append(node)
  })
}

function collect(node: Node, state: { bold: boolean; italic: boolean }, runs: Run[], first: { value: boolean }) {
  if (node.nodeType === Node.TEXT_NODE) {
    const value = (node.nodeValue ?? '').replaceAll(ZERO, '').replaceAll('\u00a0', ' ')
    if (value) runs.push({ text: value, bold: state.bold, italic: state.italic })
    first.value = false
    return
  }
  if (!(node instanceof HTMLElement)) return
  if (node.dataset['latex'] !== undefined) {
    runs.push({ text: node.dataset['latex'] ?? '', math: true })
    first.value = false
    return
  }
  const tag = node.tagName
  if (tag === 'BR') {
    // Le <br> final que les navigateurs ajoutent à une ligne vide n'est pas un retour à la ligne.
    if (node.nextSibling || node.parentElement !== el.value) runs.push({ text: '\n' })
    return
  }
  const style = node.style
  const next = {
    bold: state.bold || tag === 'B' || tag === 'STRONG' || style.fontWeight === 'bold' || Number(style.fontWeight) >= 600,
    italic: state.italic || tag === 'I' || tag === 'EM' || style.fontStyle === 'italic',
  }
  // Un bloc interne (div, p) créé par le navigateur est une ligne de plus.
  if ((tag === 'DIV' || tag === 'P') && !first.value && props.multiline) runs.push({ text: '\n' })
  node.childNodes.forEach((child) => collect(child, next, runs, first))
}

function read(root: Node): string {
  const runs: Run[] = []
  const first = { value: true }
  root.childNodes.forEach((child) => collect(child, { bold: false, italic: false }, runs, first))
  let out = fromRuns(runs)
  if (!props.multiline) out = out.replace(/\s*\n\s*/g, ' ')
  return out
}

function sync() {
  const root = el.value
  if (!root) return
  const value = read(root)
  if (!root.textContent?.replaceAll(ZERO, '') && !root.querySelector('[data-latex]')) root.replaceChildren()
  last = value
  emit('update:modelValue', value)
}

function saveSelection() {
  const selection = window.getSelection()
  if (selection && selection.rangeCount && el.value?.contains(selection.anchorNode)) saved = selection.getRangeAt(0).cloneRange()
}

function restore() {
  const root = el.value
  if (!root) return
  root.focus()
  const selection = window.getSelection()
  if (!selection) return
  if (saved && root.contains(saved.startContainer)) {
    selection.removeAllRanges()
    selection.addRange(saved)
  } else if (!root.contains(selection.anchorNode)) focusEnd()
}

function focusEnd() {
  const root = el.value
  if (!root) return
  root.focus()
  const range = document.createRange()
  range.selectNodeContents(root)
  range.collapse(false)
  const selection = window.getSelection()
  selection?.removeAllRanges()
  selection?.addRange(range)
}

function command(name: 'bold' | 'italic') {
  restore()
  // `execCommand` reste le seul moyen portable de mettre en forme la sélection d'un champ éditable.
  if (typeof document.execCommand === 'function') document.execCommand(name)
  sync()
}

function insertNode(node: Node) {
  restore()
  const selection = window.getSelection()
  if (!selection || !selection.rangeCount) return
  const range = selection.getRangeAt(0)
  range.deleteContents()
  range.insertNode(node)
  range.setStartAfter(node)
  range.collapse(true)
  selection.removeAllRanges()
  selection.addRange(range)
}

function insertMath(latex: string) {
  const chip = makeChip(latex)
  const spacer = document.createTextNode(ZERO)
  restore()
  const selection = window.getSelection()
  if (!selection || !selection.rangeCount) return
  const range = selection.getRangeAt(0)
  range.deleteContents()
  // Le point d'arrêt d'abord, puis la formule devant lui : le curseur se place derrière.
  range.insertNode(spacer)
  range.insertNode(chip)
  const after = document.createRange()
  after.setStartAfter(spacer)
  after.collapse(true)
  selection.removeAllRanges()
  selection.addRange(after)
  sync()
}

function insertText(text: string) {
  restore()
  if (typeof document.execCommand === 'function' && document.execCommand('insertText', false, text)) sync()
  else {
    insertNode(document.createTextNode(text))
    sync()
  }
}

/** Le texte après le curseur, retiré du champ : il passera dans le bloc suivant. */
function cutTail(): string {
  const root = el.value
  const selection = window.getSelection()
  if (!root || !selection || !selection.rangeCount || !root.contains(selection.anchorNode)) return ''
  const range = selection.getRangeAt(0)
  const tail = document.createRange()
  tail.setStart(range.endContainer, range.endOffset)
  tail.setEnd(root, root.childNodes.length)
  const fragment = tail.extractContents()
  const holder = document.createElement('div')
  holder.append(fragment)
  const text = read(holder)
  if (text.trim()) sync()
  return text.trim() ? text : ''
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Enter' && !event.isComposing) {
    event.preventDefault()
    if (event.shiftKey && props.multiline) {
      restore()
      if (typeof document.execCommand === 'function') document.execCommand('insertLineBreak')
      sync()
      return
    }
    emit('enter', cutTail())
  } else if (event.key === 'Backspace' && !(el.value?.textContent ?? '').replaceAll(ZERO, '') && !el.value?.querySelector('[data-latex]')) {
    event.preventDefault()
    emit('backspaceEmpty')
  }
}

function onPaste(event: ClipboardEvent) {
  event.preventDefault()
  const text = event.clipboardData?.getData('text/plain') ?? ''
  const lines = text.replace(/\r\n?/g, '\n').split('\n')
  const [head = '', ...rest] = lines
  if (props.multiline && rest.length === 0) insertText(head)
  else if (!props.multiline && rest.length === 0) insertText(head)
  else {
    insertText(head)
    emit('pasteLines', rest.filter((line) => line.trim()))
  }
}

function onClick(event: MouseEvent) {
  const chip = (event.target as HTMLElement | null)?.closest<HTMLElement>('[data-latex]')
  if (!chip || !el.value?.contains(chip)) return
  emit('editMath', {
    latex: chip.dataset['latex'] ?? '',
    apply: (latex) => {
      chip.dataset['latex'] = latex
      void drawChip(chip)
      sync()
    },
  })
}

const api: InlineApi = { bold: () => command('bold'), italic: () => command('italic'), insertMath, insertText, saveSelection, focus: restore, focusEnd }
defineExpose(api)

function onSelection() {
  if (document.activeElement === el.value) saveSelection()
}

onMounted(() => {
  render(props.modelValue)
  document.addEventListener('selectionchange', onSelection)
  if (props.autofocus) focusEnd()
})
onBeforeUnmount(() => document.removeEventListener('selectionchange', onSelection))
// Un changement venu de l'extérieur (et non de la frappe) redessine le champ.
watch(() => props.modelValue, (value) => {
  if (value !== last) {
    last = value
    render(value)
  }
})
</script>

<template>
  <div
    ref="el"
    contenteditable="true"
    role="textbox"
    :aria-multiline="multiline ? 'true' : 'false'"
    :aria-label="label ?? placeholder"
    :data-placeholder="placeholder"
    dir="auto"
    spellcheck="true"
    class="min-h-[1.75rem] w-full whitespace-pre-wrap rounded-md px-2 py-1 outline-none focus:bg-indigo-50/40 focus:ring-2 focus:ring-indigo-300 empty:before:text-slate-400 empty:before:content-[attr(data-placeholder)]"
    :class="plain ? '' : 'leading-7'"
    data-test="inline-editor"
    @input="sync"
    @keydown="onKeydown"
    @paste="onPaste"
    @click="onClick"
    @focus="emit('focus', api)"
    @blur="saveSelection"
  />
</template>
