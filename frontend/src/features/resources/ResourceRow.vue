<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import type { Resource } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import { formatKilobytes } from '../../lib/format'

/** Une ligne compacte pour un contenu : pastille de type, titre, taille et lien d'ouverture ou de téléchargement. */
defineProps<{ item: Resource }>()
const { t, locale } = useI18n()
const TONES: Record<string, string> = { document: 'bg-rose-100 text-rose-800', book: 'bg-brand-50 text-brand-700', video: 'bg-violet-100 text-violet-800' }
</script>

<template>
  <div class="flex items-center gap-3 py-2">
    <span class="grid size-11 shrink-0 place-items-center rounded-xl text-[10px] font-extrabold uppercase" :class="TONES[item.kind]" aria-hidden="true">
      <AppIcon :name="item.kind === 'video' ? 'play' : 'book'" class="size-5" />
    </span>
    <div class="min-w-0 flex-1">
      <p class="truncate text-sm font-bold" dir="auto">{{ item.title }}</p>
      <p class="muted truncate">{{ t(`resources.kind${item.kind === 'video' ? 'Video' : item.kind === 'book' ? 'Book' : 'Document'}`) }}<template v-if="item.size"> · {{ formatKilobytes(item.size, locale) }}</template></p>
    </div>
    <a v-if="item.kind === 'video'" :href="item.url!" target="_blank" rel="noopener noreferrer" class="grid size-9 shrink-0 place-items-center rounded-lg text-brand-700 hover:bg-brand-50" :aria-label="t('resources.watch')"><AppIcon name="play" class="size-5" /></a>
    <a v-else :href="`/api/v1/resources/${item.id}/file?view=true`" target="_blank" rel="noopener" class="grid size-9 shrink-0 place-items-center rounded-lg text-brand-700 hover:bg-brand-50" :aria-label="t('resources.read')"><AppIcon name="book" class="size-5" /></a>
  </div>
</template>
