<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import InlineEditor from './InlineEditor.vue'

/**
 * Les propositions d'une question à choix : une ligne par proposition, et un bouton rond pour désigner la bonne
 * réponse (au lieu d'un numéro à retenir). `modelValue` reste « une proposition par ligne », `answer` la
 * position de la bonne réponse à partir de 1.
 */
const props = defineProps<{ modelValue: string; answer: number }>()
const emit = defineEmits<{ 'update:modelValue': [value: string]; 'update:answer': [value: number] }>()
const { t } = useI18n()

const choices = computed(() => {
  const list = props.modelValue.split('\n')
  return list.length < 2 ? [...list, ...Array.from({ length: 2 - list.length }, () => '')] : list
})
const write = (list: string[]) => emit('update:modelValue', list.join('\n'))
const set = (index: number, value: string) => write(choices.value.map((c, i) => (i === index ? value : c)))
function add() {
  if (choices.value.length < 6) write([...choices.value, ''])
}
function remove(index: number) {
  if (choices.value.length <= 2) return
  write(choices.value.filter((_, i) => i !== index))
  if (props.answer - 1 === index) emit('update:answer', 1)
  else if (props.answer - 1 > index) emit('update:answer', props.answer - 1)
}
</script>

<template>
  <fieldset class="flex flex-col gap-1" data-test="choices-editor">
    <legend class="mb-1 text-sm font-medium">{{ t('editor.choices') }}</legend>
    <div v-for="(choice, index) in choices" :key="index" class="flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-2 py-1" :class="answer === index + 1 ? 'border-emerald-400 bg-emerald-50' : ''">
      <input type="radio" class="size-4 shrink-0" :checked="answer === index + 1" :aria-label="`${t('editor.correct')} : ${index + 1}`" data-test="choice-correct" @change="emit('update:answer', index + 1)" />
      <InlineEditor :model-value="choice" :placeholder="`${t('editor.choice')} ${index + 1}`" :label="`${t('editor.choice')} ${index + 1}`" plain class="flex-1" @update:model-value="set(index, $event)" @enter="add" />
      <span v-if="answer === index + 1" class="pill pill-success text-xs">{{ t('editor.correct') }}</span>
      <button type="button" class="btn-light px-2" :disabled="choices.length <= 2" :aria-label="t('editor.remove')" @click="remove(index)">✕</button>
    </div>
    <button v-if="choices.length < 6" type="button" class="btn-light self-start" data-test="choice-add" @click="add">+ {{ t('editor.addChoice') }}</button>
  </fieldset>
</template>
