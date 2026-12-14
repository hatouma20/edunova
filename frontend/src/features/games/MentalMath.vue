<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { makeQuestion, type Level, type Question } from './games'

const ROUNDS = 10
const levels: Level[] = ['easy', 'medium', 'hard']

const { t } = useI18n()
const level = ref<Level>()
const current = ref<Question>()
const given = ref('')
const done = ref(0)
const score = ref(0)
const feedback = ref('')
const seconds = ref(0)
let startedAt = 0
const input = ref<HTMLInputElement>()
// Le joueur enchaîne au clavier : le curseur revient dans le champ après chaque calcul.
const focusAnswer = () => nextTick(() => input.value?.focus())

const best = ref(Object.fromEntries(levels.map((l) => [l, Number(localStorage.getItem(`edunova.best.${l}`) ?? 0)])))
const finished = computed(() => done.value === ROUNDS)

function start(chosen: Level) {
  level.value = chosen
  done.value = score.value = 0
  given.value = feedback.value = ''
  startedAt = Date.now()
  current.value = makeQuestion(chosen)
  focusAnswer()
}

function answer() {
  if (!current.value || !level.value || String(given.value).trim() === '') return
  const right = Number(given.value) === current.value.answer
  if (right) score.value++
  feedback.value = right ? t('courses.right') : t('games.was', { answer: current.value.answer })
  given.value = ''
  done.value++
  if (!finished.value) {
    current.value = makeQuestion(level.value)
    focusAnswer()
    return
  }
  seconds.value = Math.round((Date.now() - startedAt) / 1000)
  if (score.value > best.value[level.value]) {
    best.value[level.value] = score.value
    localStorage.setItem(`edunova.best.${level.value}`, String(score.value))
  }
}
</script>

<template>
  <section class="card flex flex-col gap-3">
    <h2 class="text-xl font-semibold">{{ t('games.mental') }}</h2>
    <p class="text-sm text-slate-600">{{ t('games.mentalHelp') }}</p>
    <div class="flex flex-wrap gap-2">
      <button v-for="item in levels" :key="item" type="button" class="btn-light" :data-test="`start-${item}`" @click="start(item)">
        {{ t(`games.${item}`) }}
        <span v-if="best[item]" class="block text-xs">{{ t('games.best', { score: best[item] }) }}</span>
      </button>
    </div>

    <form v-if="current && !finished" data-test="answer-form" class="flex flex-col items-start gap-2" @submit.prevent="answer">
      <p class="text-sm"><bdi dir="ltr" data-test="round">{{ done + 1 }} / {{ ROUNDS }}</bdi></p>
      <p class="text-3xl font-bold" dir="ltr" data-test="question">{{ current.text }}</p>
      <label class="field">{{ t('games.yourAnswer') }}
        <input ref="input" v-model="given" name="answer" type="number" inputmode="numeric" class="input w-32" required />
      </label>
      <button class="btn">{{ t('games.check') }}</button>
    </form>
    <p v-if="feedback" role="status">{{ feedback }}</p>
    <p v-if="finished" class="text-lg font-semibold">{{ t('games.result', { score, total: ROUNDS, seconds }) }}</p>
  </section>
</template>
