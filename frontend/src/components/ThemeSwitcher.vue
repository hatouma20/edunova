<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { useTheme } from '../lib/theme'
import AppIcon from './AppIcon.vue'

const { t } = useI18n()
const { theme, toggle } = useTheme()
</script>

<template>
  <button type="button" class="btn-light size-10 p-0 pointer-coarse:size-11" :aria-pressed="theme === 'dark'" :aria-label="t('nav.darkMode')" data-test="theme" @click="toggle">
    <AppIcon :name="theme === 'dark' ? 'sun' : 'moon'" />
  </button>
</template>
