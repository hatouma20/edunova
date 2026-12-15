<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { type Locale, locales, rememberLocale } from '../i18n'
import AppIcon from './AppIcon.vue'

/** Choix de la langue en menu déroulant (barre supérieure de l'espace connecté). */
defineProps<{ small?: boolean }>()
const { locale, t } = useI18n()
const labels: Record<Locale, string> = { ar: 'العربية', fr: 'FR', en: 'EN' }
const open = ref(false)
const root = ref<HTMLElement>()

function choose(next: Locale) {
  locale.value = next
  rememberLocale(next)
  open.value = false
}
const outside = (event: Event) => {
  if (open.value && !root.value?.contains(event.target as Node)) open.value = false
}
onMounted(() => document.addEventListener('click', outside))
onBeforeUnmount(() => document.removeEventListener('click', outside))
</script>

<template>
  <div ref="root" class="relative" @keydown.esc="open = false">
    <button type="button" :aria-label="t('nav.language')" aria-haspopup="true" :aria-expanded="open" class="inline-flex items-center gap-2 bg-surface/80 text-slate-700 shadow-sm ring-1 ring-slate-200/70 backdrop-blur transition hover:bg-surface" :class="small ? 'h-9 rounded-full px-3 text-[0.8rem] font-semibold' : 'h-11 rounded-xl px-3 text-sm font-bold'" @click="open = !open">
      <AppIcon name="globe" class="size-5 text-brand-700" />
      <span>{{ labels[locale as Locale] }}</span>
      <AppIcon name="chevron" class="size-4 text-slate-500" />
    </button>
    <ul v-if="open" class="absolute end-0 top-full z-30 mt-2 w-36 rounded-xl border border-slate-200 bg-surface p-1 shadow-lift">
      <li v-for="code in locales" :key="code">
        <button type="button" :lang="code" :aria-pressed="locale === code" class="flex min-h-10 w-full items-center rounded-lg px-3 text-start text-sm font-semibold text-slate-700 hover:bg-slate-100 aria-pressed:bg-brand-600 aria-pressed:text-white" @click="choose(code)">{{ labels[code] }}</button>
      </li>
    </ul>
  </div>
</template>
