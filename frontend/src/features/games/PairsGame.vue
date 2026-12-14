<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { makeDeck, type Card } from './games'

const { t } = useI18n()
const deck = ref<Card[]>([])
const matched = ref(new Set<number>())
const shown = ref<number[]>([])
const moves = ref(0)
const complete = computed(() => deck.value.length > 0 && matched.value.size === deck.value.length)

function start() {
  deck.value = makeDeck()
  matched.value = new Set()
  shown.value = []
  moves.value = 0
}

const faceUp = (index: number) => matched.value.has(index) || shown.value.includes(index)

function flip(index: number) {
  if (matched.value.has(index)) return
  // Une paire ratée reste visible le temps de la mémoriser : le clic suivant la cache.
  if (shown.value.length === 2) shown.value = []
  if (shown.value.includes(index)) return
  shown.value.push(index)
  if (shown.value.length < 2) return
  moves.value++
  const [a, b] = shown.value.map((i) => deck.value[i])
  if (a.value === b.value && a.kind !== b.kind) {
    shown.value.forEach((i) => matched.value.add(i))
    shown.value = []
  }
}
</script>

<template>
  <section class="card flex flex-col gap-3">
    <h2 class="text-xl font-semibold">{{ t('games.pairs') }}</h2>
    <p class="text-sm text-slate-600">{{ t('games.pairsHelp') }}</p>
    <button v-if="!deck.length" type="button" class="btn self-start" data-test="start-pairs" @click="start">{{ t('games.play') }}</button>
    <template v-else>
      <ul class="grid grid-cols-3 gap-2 sm:grid-cols-4">
        <li v-for="(card, index) in deck" :key="index">
          <button
            type="button"
            data-test="card"
            dir="ltr"
            class="h-16 w-full cursor-pointer rounded-lg border-2 text-lg font-semibold"
            :class="matched.has(index) ? 'border-emerald-600 bg-emerald-50' : faceUp(index) ? 'border-brand-700 bg-brand-50' : 'border-slate-300 bg-slate-100'"
            :aria-label="faceUp(index) ? card.text : t('games.hidden', { number: index + 1 })"
            @click="flip(index)"
          >
            {{ faceUp(index) ? card.text : '?' }}
          </button>
        </li>
      </ul>
      <p v-if="complete" role="status" class="text-lg font-semibold">{{ t('games.complete', { moves }) }}</p>
      <button type="button" class="btn-light self-start" data-test="start-pairs-again" @click="start">{{ t('games.again') }}</button>
    </template>
  </section>
</template>
