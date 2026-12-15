<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { type Locale, locales, rememberLocale } from '../i18n'

const { locale, t } = useI18n()
const labels: Record<Locale, string> = { ar: 'العربية', fr: 'FR', en: 'EN' }

function choose(next: Locale) {
  locale.value = next
  rememberLocale(next)
}
</script>

<template>
  <div role="group" :aria-label="t('nav.language')" class="flex gap-1">
    <button
      v-for="code in locales"
      :key="code"
      type="button"
      :lang="code"
      :aria-pressed="locale === code"
      class="inline-flex min-h-9 min-w-9 items-center justify-center rounded-lg px-2 text-sm font-semibold text-slate-600 hover:bg-slate-100 pointer-coarse:min-h-11 pointer-coarse:min-w-11 aria-pressed:bg-brand-600 aria-pressed:text-white"
      @click="choose(code)"
    >
      {{ labels[code] }}
    </button>
  </div>
</template>
