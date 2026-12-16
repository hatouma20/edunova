<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'

/**
 * Une formule LaTeX dessinée par KaTeX en MathML (aucune police à charger). KaTeX est chargé à la
 * première formule seulement ; tant qu'il n'est pas là, la formule s'affiche en clair. Seule la
 * sortie de KaTeX entre dans la page : `trust` reste désactivé (ni lien, ni HTML, ni image).
 */
const props = defineProps<{ latex: string; display?: boolean }>()
const host = ref<HTMLElement>()

async function draw() {
  const element = host.value
  if (!element) return
  element.textContent = props.latex
  const { default: katex } = await import('katex')
  if (host.value !== element) return
  katex.render(props.latex, element, {
    output: 'mathml',
    displayMode: !!props.display,
    throwOnError: false,
    strict: 'ignore',
    trust: false,
    maxSize: 20,
    maxExpand: 200,
  })
}

onMounted(draw)
watch(() => [props.latex, props.display], draw)
</script>

<template>
  <div v-if="display" ref="host" class="overflow-x-auto py-1 text-center" dir="ltr" data-test="equation" />
  <span v-else ref="host" dir="ltr" data-test="formula" />
</template>
