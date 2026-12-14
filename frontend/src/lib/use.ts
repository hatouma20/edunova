import { onMounted, ref, shallowRef } from 'vue'
import { useI18n } from 'vue-i18n'
import { ApiError } from '../api/client'
import { formatDateTime, formatPrice } from './format'

const codeOf = (error: unknown) => (error instanceof ApiError ? error.code : 'generic')

/** Exécute une action et garde le code d'erreur à afficher. */
export function useAction() {
  const error = ref('')
  const busy = ref(false)
  async function run(action: () => Promise<unknown>): Promise<boolean> {
    error.value = ''
    busy.value = true
    try {
      await action()
      return true
    } catch (caught) {
      error.value = codeOf(caught)
      return false
    } finally {
      busy.value = false
    }
  }
  return { error, busy, run }
}

export function useLoad<T>(load: () => Promise<T>) {
  const data = shallowRef<T>()
  const { error, busy, run } = useAction()
  const reload = () => run(async () => (data.value = await load()))
  onMounted(reload)
  return { data, error, loading: busy, reload }
}

export function useFormat() {
  const { locale } = useI18n()
  return {
    price: (millimes: number) => formatPrice(millimes, locale.value),
    date: (iso: string) => formatDateTime(iso, locale.value),
  }
}
