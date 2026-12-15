import { ref } from 'vue'

export type Theme = 'light' | 'dark'
const KEY = 'edunova-theme'

/** Choix enregistré sur cet appareil ; à défaut, la préférence du système. */
export function detectTheme(saved: string | null, prefersDark: boolean): Theme {
  if (saved === 'light' || saved === 'dark') return saved
  return prefersDark ? 'dark' : 'light'
}

export function applyTheme(theme: Theme) {
  document.documentElement.classList.toggle('dark', theme === 'dark')
}

const current = ref<Theme>('light')

/** À appeler avant d'afficher la page, pour éviter un éclair clair. */
export function initTheme() {
  let saved: string | null = null
  try {
    saved = localStorage.getItem(KEY)
  } catch {
    /* stockage indisponible : on suit le système */
  }
  const prefersDark = typeof matchMedia === 'function' && matchMedia('(prefers-color-scheme: dark)').matches
  current.value = detectTheme(saved, prefersDark)
  applyTheme(current.value)
}

export function useTheme() {
  function toggle() {
    current.value = current.value === 'dark' ? 'light' : 'dark'
    applyTheme(current.value)
    try {
      localStorage.setItem(KEY, current.value)
    } catch {
      /* le choix vaut pour cette visite seulement */
    }
  }
  return { theme: current, toggle }
}
