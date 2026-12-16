<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(defineProps<{ name: string; src?: string | null; size?: 'sm' | 'md' | 'xl' | 'lg'; alt?: string }>(), { src: null, size: 'md', alt: '' })

const TINTS = ['bg-brand-100 text-brand-800', 'bg-emerald-100 text-emerald-800', 'bg-amber-100 text-amber-900', 'bg-rose-100 text-rose-800', 'bg-sky-100 text-sky-800', 'bg-violet-100 text-violet-800']

const initials = computed(() =>
  props.name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => [...part][0])
    .join('')
    .toUpperCase(),
)
// Même nom, même couleur : la teinte vient d'une somme des caractères.
const tint = computed(() => TINTS[[...props.name].reduce((sum, char) => sum + char.codePointAt(0)!, 0) % TINTS.length])
const box = computed(() => ({ sm: 'size-9 text-sm', md: 'size-12 text-base', xl: 'size-16 text-xl', lg: 'size-24 text-3xl' })[props.size])
</script>

<template>
  <img v-if="src" :src="src" :alt="alt" loading="lazy" class="shrink-0 rounded-full object-cover" :class="box" />
  <span v-else aria-hidden="true" class="grid shrink-0 place-items-center rounded-full font-bold" :class="[box, tint]">{{ initials }}</span>
</template>
