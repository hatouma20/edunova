<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import AppIcon from '../../components/AppIcon.vue'

const { t } = useI18n()
const points = [
  ['book', 'courses'],
  ['exam', 'exams'],
  ['family', 'parents'],
] as const
</script>

<template>
  <div class="mx-auto grid max-w-4xl overflow-hidden rounded-3xl border border-slate-200 bg-surface shadow-lift lg:grid-cols-[2fr_3fr]">
    <aside class="relative hidden flex-col justify-between gap-8 overflow-hidden bg-linear-to-br from-brand-900 via-brand-700 to-brand-600 p-8 text-white lg:flex">
      <div aria-hidden="true" class="absolute -end-16 -top-16 size-52 rounded-full bg-white/10" />
      <div class="relative">
        <p class="text-2xl font-extrabold">EduNova</p>
        <p class="mt-2 text-brand-100">{{ t('home.kicker') }}</p>
      </div>
      <ul class="relative flex flex-col gap-5">
        <li v-for="[icon, key] in points" :key="key" class="flex items-start gap-3">
          <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-white/15"><AppIcon :name="icon" class="size-5" /></span>
          <span>
            <span class="block font-bold">{{ t(`features.${key}`) }}</span>
            <span class="text-sm text-brand-100">{{ t(`features.${key}Text`) }}</span>
          </span>
        </li>
      </ul>
    </aside>
    <div class="p-6 sm:p-10"><slot /></div>
  </div>
</template>
