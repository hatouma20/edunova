<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { RouterLink, RouterView } from 'vue-router'
import LanguageSwitcher from '../components/LanguageSwitcher.vue'
import ApiStatus from '../features/system/ApiStatus.vue'

const { t } = useI18n()
</script>

<template>
  <div class="flex min-h-screen flex-col bg-white text-slate-900">
    <a href="#content" class="sr-only focus:not-sr-only focus:p-2">{{ t('nav.skip') }}</a>
    <header class="border-b border-slate-200">
      <div class="mx-auto flex max-w-5xl items-center justify-between px-4 py-3">
        <RouterLink to="/" class="text-lg font-bold text-brand-700">EduNova</RouterLink>
        <LanguageSwitcher />
      </div>
    </header>
    <main id="content" class="mx-auto w-full max-w-5xl flex-1 px-4 py-10">
      <RouterView />
    </main>
    <footer class="border-t border-slate-200">
      <div class="mx-auto max-w-5xl px-4 py-3">
        <ApiStatus />
      </div>
    </footer>
  </div>
</template>
