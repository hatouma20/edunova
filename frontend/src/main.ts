import { createPinia } from 'pinia'
import { createApp } from 'vue'
import { createWebHistory } from 'vue-router'
import App from './App.vue'
import { applyLocale, createAppI18n, detectLocale, savedLocale } from './i18n'
import { initTheme } from './lib/theme'
import { createAppRouter } from './router'
import './style.css'

const locale = detectLocale(savedLocale(), navigator.language)
applyLocale(locale)
initTheme()

const pinia = createPinia()
createApp(App)
  .use(pinia)
  .use(createAppRouter(createWebHistory(), pinia))
  .use(createAppI18n(locale))
  .mount('#app')
