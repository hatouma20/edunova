<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'

/** Pages d'information du pied de page : aide, contact, conditions d'utilisation, confidentialité. */
const SECTIONS: Record<string, number> = { help: 5, contact: 3, terms: 5, privacy: 6 }
const { t } = useI18n()
const route = useRoute()
const page = computed(() => (route.meta.info as string) ?? 'help')
/** L'adresse de contact vient de la configuration du site : elle n'est jamais inventée. */
const email = (import.meta.env.VITE_CONTACT_EMAIL as string | undefined)?.trim()
const sections = computed(() => {
  const count = SECTIONS[page.value] ?? 0
  // Sur la page de contact, la dernière rubrique (e-mail) n'existe que si l'adresse est configurée.
  const last = page.value === 'contact' && !email ? count - 1 : count
  return Array.from({ length: last }, (_, index) => index + 1)
})
</script>

<template>
  <article class="mx-auto max-w-3xl px-4 py-10 sm:px-8 sm:py-14">
    <h1 class="text-3xl font-extrabold tracking-tight text-[#0b1b4d] sm:text-4xl">{{ t(`info.${page}.title`) }}</h1>
    <p class="mt-3 text-lg text-slate-600">{{ t(`info.${page}.intro`) }}</p>
    <div class="mt-8 flex flex-col gap-4">
      <section v-for="n in sections" :key="n" class="card">
        <h2 class="text-lg font-bold">{{ t(`info.${page}.h${n}`) }}</h2>
        <p class="mt-2 leading-relaxed text-slate-700">
          {{ t(`info.${page}.p${n}`) }}
          <a v-if="page === 'contact' && n === 3 && email" :href="`mailto:${email}`" class="font-semibold text-brand-700 underline" dir="ltr">{{ email }}</a>
        </p>
      </section>
    </div>
  </article>
</template>
