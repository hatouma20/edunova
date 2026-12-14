import { createApp } from 'vue'
import { createWebHistory } from 'vue-router'
import App from './App.vue'
import { createAppI18n, detectLocale, savedLocale } from './i18n'
import { createAppRouter } from './router'
import './style.css'

const locale = detectLocale(savedLocale(), navigator.language)
document.documentElement.lang = locale

createApp(App)
  .use(createAppRouter(createWebHistory()))
  .use(createAppI18n(locale))
  .mount('#app')
