import { createI18n } from 'vue-i18n'
import ar from './ar.json'
import en from './en.json'
import fr from './fr.json'

export const locales = ['ar', 'fr', 'en'] as const
export type Locale = (typeof locales)[number]

const STORAGE_KEY = 'edunova.locale'

const isLocale = (value: unknown): value is Locale => locales.includes(value as Locale)

export function detectLocale(saved: string | null, browserLanguage: string): Locale {
  return [saved, browserLanguage.split('-')[0]].find(isLocale) ?? 'fr'
}

export function savedLocale(): string | null {
  return localStorage.getItem(STORAGE_KEY)
}

export function applyLocale(locale: Locale): void {
  document.documentElement.lang = locale
  document.documentElement.dir = locale === 'ar' ? 'rtl' : 'ltr'
}

export function rememberLocale(locale: Locale): void {
  localStorage.setItem(STORAGE_KEY, locale)
  applyLocale(locale)
}

export function createAppI18n(locale: Locale) {
  return createI18n({ legacy: false, locale, fallbackLocale: 'fr', messages: { ar, fr, en } })
}
