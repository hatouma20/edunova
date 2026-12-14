import { createI18n } from 'vue-i18n'
import en from './en.json'
import fr from './fr.json'

// L'arabe s'ajoutera ici, avec dir="rtl" sur le document.
export const locales = ['fr', 'en'] as const
export type Locale = (typeof locales)[number]

const STORAGE_KEY = 'edunova.locale'

const isLocale = (value: unknown): value is Locale => locales.includes(value as Locale)

export function detectLocale(saved: string | null, browserLanguage: string): Locale {
  return [saved, browserLanguage.split('-')[0]].find(isLocale) ?? 'fr'
}

export function savedLocale(): string | null {
  return localStorage.getItem(STORAGE_KEY)
}

export function rememberLocale(locale: Locale): void {
  localStorage.setItem(STORAGE_KEY, locale)
  document.documentElement.lang = locale
}

export function createAppI18n(locale: Locale) {
  return createI18n({ legacy: false, locale, fallbackLocale: 'fr', messages: { fr, en } })
}
