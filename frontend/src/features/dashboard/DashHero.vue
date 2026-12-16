<script setup lang="ts">
/** Bandeau d'accueil clair des maquettes : titre, actions, illustration à droite (ou à gauche avec `flip`) et chiffres en bas. */
defineProps<{ title: string; subtitle: string; flip?: boolean; wide?: boolean; narrow?: boolean }>()
</script>

<template>
  <header class="hero-soft relative isolate mb-5 overflow-hidden rounded-3xl">
    <div v-if="$slots.art" class="pointer-events-none absolute inset-y-0 hidden w-[17rem] md:block lg:w-[22rem]" :class="[flip ? 'start-0' : 'end-0', wide ? '2xl:w-[32rem]' : '', narrow ? 'md:w-[13rem]! lg:w-[14rem]! xl:w-[19rem]!' : '']"><slot name="art" /></div>
    <div class="min-w-0 px-6 pb-5 pt-7 sm:px-8" :class="$slots.art ? (narrow ? 'md:pe-[12rem] lg:pe-[14.5rem]' : flip ? 'md:ps-[18rem] lg:ps-[23rem]' : 'md:pe-[18rem] lg:pe-[23rem]') + (wide ? ' 2xl:pe-[33rem]' : '') : ''">
      <h1 class="text-3xl font-extrabold tracking-tight sm:text-4xl">{{ title }}</h1>
      <p class="mt-2 max-w-xl text-base font-medium opacity-80">{{ subtitle }}</p>
      <div v-if="$slots.default" class="mt-5 flex flex-wrap items-center gap-3"><slot /></div>
    </div>
    <ul v-if="$slots.tiles" class="grid grid-cols-2 gap-3 px-4 pb-5 sm:px-6 lg:grid-cols-4" :class="$slots.art ? (narrow ? 'md:pe-[12rem] lg:pe-[14.5rem] xl:max-w-[54rem] 2xl:max-w-[58rem]' : flip ? 'md:ps-[18rem] lg:ps-[23rem]' : 'md:pe-[18rem] lg:pe-[23rem]') + (wide ? ' 2xl:pe-[33rem]' : '') : ''"><slot name="tiles" /></ul>
  </header>
</template>
