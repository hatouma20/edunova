import { defineStore } from 'pinia'
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../api/client'
import type { CatalogItem } from '../api/types'

type Group = 'levels' | 'subjects' | 'tracks' | 'governorates'
type Catalog = Record<Group, CatalogItem[]> & { level_tracks: Record<string, string[]> }

const useStore = defineStore('catalog', () => {
  const data = ref<Catalog>({
    levels: [],
    subjects: [],
    tracks: [],
    governorates: [],
    level_tracks: {},
  })
  let loading: Promise<void> | undefined

  function ensureLoaded() {
    loading ??= api<Partial<Catalog>>('GET', '/catalog').then(
      (catalog) => void (data.value = { ...data.value, ...catalog }),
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
  /** Filières d'un niveau (vide hors du secondaire). */
  const tracksOf = (level: string) => store.data.level_tracks[level] ?? []
  return { store, label, text, tracksOf }
}
