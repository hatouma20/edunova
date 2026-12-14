import { defineStore } from 'pinia'
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../api/client'
import type { CatalogItem } from '../api/types'

type Group = 'levels' | 'subjects' | 'governorates'

const useStore = defineStore('catalog', () => {
  const data = ref<Record<Group, CatalogItem[]>>({ levels: [], subjects: [], governorates: [] })
  let loading: Promise<void> | undefined

  function ensureLoaded() {
    loading ??= api<Record<Group, CatalogItem[]>>('GET', '/catalog').then(
      (catalog) => void (data.value = catalog),
      () => void (loading = undefined),
    )
    return loading
  }

  return { data, ensureLoaded }
})

/** Référentiel et libellés dans la langue affichée. */
export function useCatalog() {
  const store = useStore()
  const { locale } = useI18n()
  store.ensureLoaded()
  const text = (item: CatalogItem) => item[locale.value as 'ar' | 'fr' | 'en']
  const label = (group: Group, code: string) => {
    const item = store.data[group].find((entry) => entry.code === code)
    return item ? text(item) : code
  }
  return { store, label, text }
}
