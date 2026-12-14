<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import MentalMath from './MentalMath.vue'
import PairsGame from './PairsGame.vue'

const { t } = useI18n()
</script>

<template>
  <h1 class="title">{{ t('nav.games') }}</h1>
  <!-- Les scores restent sur cet appareil : le serveur ne peut pas les vérifier, ils ne rapportent pas de points. -->
  <p class="mb-4 text-sm text-slate-600">{{ t('games.local') }}</p>
  <div class="flex max-w-2xl flex-col gap-4">
    <MentalMath />
    <PairsGame />
  </div>
</template>
