import { createApp } from 'vue'
import { createWebHistory } from 'vue-router'
import App from './App.vue'
import { applyLocale, createAppI18n, detectLocale, savedLocale } from './i18n'
import { createAppRouter } from './router'
import './style.css'

const locale = detectLocale(savedLocale(), navigator.language)
applyLocale(locale)

createApp(App)
  .use(createAppRouter(createWebHistory()))
  .use(createAppI18n(locale))
  .mount('#app')
