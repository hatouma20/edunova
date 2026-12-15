<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { isolateMath } from '../lib/format'

const props = defineProps<{ text: string; label?: string }>()
const { t } = useI18n()
// Dans un champ de saisie, le navigateur inverse un calcul en arabe pendant la frappe ; l'aperçu
// montre le rendu final. Rien à afficher s'il n'y a pas de calcul.
const shown = computed(() => {
  const isolated = isolateMath(props.text)
  return isolated === props.text ? '' : isolated
})
</script>

<template>
  <p v-if="shown" class="whitespace-pre-line rounded-lg bg-slate-50 p-2 text-sm" dir="auto">
    <span class="block text-xs text-slate-500">{{ label ?? t('common.preview') }}</span>
    {{ shown }}
  </p>
</template>
