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
      class="rounded px-2 py-1 text-sm font-medium text-slate-600 hover:bg-slate-100 aria-pressed:bg-brand-600 aria-pressed:text-white"
      @click="choose(code)"
    >
      {{ labels[code] }}
    </button>
  </div>
</template>
