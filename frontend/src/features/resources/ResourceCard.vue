<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Resource } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import { formatKilobytes } from '../../lib/format'
import { subjectStyle } from '../../lib/subjects'
import { useCatalog } from '../../stores/catalog'

/** Une carte par contenu : vidéo (lien externe), livre ou document PDF (téléchargement). */
const props = defineProps<{ item: Resource; manage?: boolean }>()
const emit = defineEmits<{ hide: [Resource]; remove: [Resource] }>()
const { t, locale } = useI18n()
const { label } = useCatalog()
const covers = ['from-brand-700 to-brand-400', 'from-emerald-700 to-emerald-400', 'from-rose-700 to-pink-400', 'from-amber-600 to-amber-300']
const cover = computed(() => covers[props.item.subject.length % covers.length])
/** Première page du PDF ; si le serveur n'en a pas (PDF illisible), la couverture générique reste. */
const noCover = ref(false)
const tint = computed(() => subjectStyle(props.item.subject).tint)
</script>

<template>
  <article class="card flex flex-col overflow-hidden p-0" :class="item.hidden ? 'opacity-60' : ''">
    <div v-if="item.kind === 'video'" class="relative grid h-36 place-items-center bg-gradient-to-br" :class="cover" aria-hidden="true">
      <span class="grid size-12 place-items-center rounded-full bg-white/90 text-brand-700"><AppIcon name="play" class="size-6" /></span>
    </div>
    <div v-else class="relative grid h-48 place-items-center overflow-hidden bg-slate-100" aria-hidden="true">
      <span class="flex h-28 w-20 flex-col justify-between rounded-e-xl rounded-s-sm bg-gradient-to-br p-2 text-white shadow-lift" :class="cover">
        <span class="text-[9px] font-bold uppercase tracking-widest opacity-90">{{ t(`resources.kind${item.kind === 'book' ? 'Book' : 'Document'}`) }}</span>
        <AppIcon name="book" class="size-6" />
      </span>
      <img v-if="!noCover" :src="`/api/v1/resources/${item.id}/cover`" alt="" loading="lazy" class="absolute inset-0 size-full bg-white object-cover object-top" @error="noCover = true" />
    </div>
    <div class="flex flex-1 flex-col gap-2 p-4">
      <h3 class="font-bold leading-snug" dir="auto">{{ item.title }}</h3>
      <p v-if="item.description" class="line-clamp-2 text-sm text-slate-600" dir="auto">{{ item.description }}</p>
      <div class="flex flex-wrap items-center gap-1.5">
        <span class="pill" :class="tint">{{ label('subjects', item.subject) }}</span>
        <span class="pill pill-neutral">{{ label('levels', item.level) }}</span>
        <span v-if="item.hidden" class="pill pill-warn">{{ t('resources.hidden') }}</span>
      </div>
      <p class="muted text-xs">
        <span :class="item.by_admin ? 'font-semibold text-brand-700' : ''">{{ item.by_admin ? `★ ${t('resources.admin')}` : t('resources.author', { name: item.author_name }) }}</span>
        <template v-if="item.size"> · {{ formatKilobytes(item.size, locale) }}</template>
      </p>
      <div class="mt-auto flex flex-wrap gap-2 pt-2">
        <a v-if="item.kind === 'video'" :href="item.url!" target="_blank" rel="noopener noreferrer" class="btn-light">{{ t('resources.watch') }}</a>
        <template v-else>
          <a :href="`/api/v1/resources/${item.id}/file?view=true`" target="_blank" rel="noopener" class="btn-light" data-test="read">{{ t('resources.read') }}</a>
          <a :href="`/api/v1/resources/${item.id}/file`" download class="btn-light">{{ t('resources.download') }}</a>
        </template>
        <button v-if="manage && !item.mine" type="button" class="btn-light" data-test="hide" @click="emit('hide', item)">{{ item.hidden ? t('resources.show') : t('resources.hide') }}</button>
        <button v-if="manage" type="button" class="btn-light" data-test="remove" @click="emit('remove', item)">{{ t('resources.remove') }}</button>
      </div>
    </div>
  </article>
</template>
