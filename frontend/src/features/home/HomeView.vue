<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { Course, Teacher } from '../../api/types'
import AppIcon, { type IconName } from '../../components/AppIcon.vue'
import UserAvatar from '../../components/UserAvatar.vue'
import { useLoad } from '../../lib/use'
import { subjectStyle } from '../../lib/subjects'
import { homeOf, useAuthStore } from '../../stores/auth'
import { useCatalog } from '../../stores/catalog'

/** Illustrations de la maquette, dans le dossier public : Vite les sert telles quelles. */
const HERO = '/home/hero-full.jpg'
const GIFT = '/home/gift.jpg'
const TROPHY = '/home/trophy.jpg'
const JOIN = '/home/join-full.jpg'
const THUMBS: Record<string, string> = {
  math: '/home/c-math.jpg',
  physics: '/home/c-physics.jpg',
  french: '/home/c-french.jpg',
  arabic: '/home/c-french.jpg',
  english: '/home/c-french.jpg',
  computer_science: '/home/c-computing.jpg',
}
const { t } = useI18n()
const auth = useAuthStore()
const { label } = useCatalog()
const space = computed(() => (auth.user ? homeOf[auth.user.role] : null))

/** Univers : chacun ouvre la page qui existe, ou une recherche dans le catalogue. */
const universes: { key: string; icon: IconName; tone: string; to: string }[] = [
  { key: 'games', icon: 'gamepad', tone: 'from-[#33c3fb] to-[#2a8bfd] shadow-[#2a8bfd]/40', to: '/games' },
  { key: 'coding', icon: 'code', tone: 'from-[#9b5ff9] to-[#6f40f6] shadow-[#7543f8]/40', to: '/courses?subject=computer_science' },
  { key: 'robotics', icon: 'robot', tone: 'from-[#30dede] to-[#2bbcc6] shadow-[#2bbcc6]/40', to: '/courses?q=robot' },
  { key: 'web', icon: 'monitor', tone: 'from-[#fed56b] to-[#feaf5e] shadow-[#feb661]/50', to: '/courses?q=web' },
  { key: 'ai', icon: 'brain', tone: 'from-[#8f63f8] to-[#ae9cfb] shadow-[#9871fc]/40', to: '/courses?q=intelligence' },
]

/** Cours publiés et enseignants validés : des données réelles. */
const courses = useLoad(() => api<Course[]>('GET', '/courses'))
const teachers = useLoad(() => api<{ items: Teacher[]; total: number }>('GET', '/teachers?page_size=12'))
const popular = computed(() => (courses.data.value ?? []).slice(0, 8))
const best = computed(() =>
  [...(teachers.data.value?.items ?? [])].sort((a, b) => (b.rating ?? 0) - (a.rating ?? 0) || b.review_count - a.review_count).slice(0, 3),
)
const stats = computed(() => {
  const count = courses.data.value?.length ?? 0
  const people = teachers.data.value?.total ?? 0
  return [
    { icon: 'exam' as IconName, value: '7', key: 'statLevels' },
    people ? { icon: 'teacher' as IconName, value: String(people), key: 'statTeachers' } : { icon: 'shield' as IconName, value: '✓', key: 'trust4' },
    count ? { icon: 'play' as IconName, value: String(count), key: 'statCourses' } : { icon: 'globe' as IconName, value: '3', key: 'statLangs' },
    { icon: 'star' as IconName, value: '/20', key: 'statGrades' },
  ]
})

const rail = ref<HTMLElement>()
const scrollRail = (direction: 1 | -1) => rail.value?.scrollBy({ left: direction * 300, behavior: 'smooth' })
const arrow = 'rtl:rotate-180'
</script>

<template>
  <div class="pb-[15px]">
    <!-- Bandeau : le fond de la maquette passe derrière l'en-tête ; le texte est à gauche, l'illustration à droite. -->
    <section class="relative isolate overflow-hidden bg-[linear-gradient(100deg,#e4ebff_0%,#dce6fe_40%,#cfddfd_60%)] text-[#0b1b4d] xl:min-h-[24.75rem]">
      <img :src="HERO" alt="" aria-hidden="true" width="972" height="398" class="pointer-events-none absolute end-0 top-0 -z-10 hidden h-[24.75rem] w-auto max-w-none object-cover object-right [mask-image:linear-gradient(to_right,transparent,black_9%)] lg:block" />
      <span aria-hidden="true" class="pointer-events-none absolute start-7 top-28 hidden grid-cols-2 gap-x-3.5 gap-y-3 xl:grid">
        <i v-for="n in 10" :key="n" class="size-2 rounded-full bg-[#3b82f6]" :style="{ opacity: 0.95 - Math.floor((n - 1) / 2) * 0.17 }" />
      </span>
      <div class="px-5 pb-10 pt-28 sm:px-8 xl:ps-[6vw] xl:pb-5 xl:pt-[6.1rem]">
        <h1 class="text-[clamp(2.25rem,3.15vw,3.3rem)] font-extrabold leading-[1.06] tracking-tight">
          <span class="sr-only">EduNova : </span>{{ t('home.heroLine1') }}
          <span class="relative block w-fit text-[#1f5be0]">
            {{ t('home.heroLine2') }}
            <svg viewBox="0 0 200 12" preserveAspectRatio="none" class="absolute -bottom-1 end-0 h-3 w-[42%] text-[#6d3fe6]" aria-hidden="true"><path d="M2 9C50 2 120 2 198 5" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" /></svg>
          </span>
        </h1>
        <p class="mt-4 max-w-[32rem] text-[1.06rem] leading-[1.45] text-[#1b2859]">{{ t('home.heroText') }}</p>
        <div class="mt-5 flex flex-wrap gap-4">
          <RouterLink :to="space ?? '/register'" class="inline-flex h-[46px] items-center gap-2.5 rounded-full bg-gradient-to-b from-[#1b63f5] to-[#0a3fd6] px-7 text-[0.95rem] font-semibold text-white shadow-[0_8px_20px_-6px_rgba(10,63,214,0.7)] transition hover:brightness-110">
            <AppIcon name="rocket" class="size-5" />{{ space ? t('home.mySpace') : t('home.start') }}<span :class="arrow"><AppIcon name="arrow" class="size-4" /></span>
          </RouterLink>
          <RouterLink to="/about" class="inline-flex h-[46px] items-center gap-2.5 rounded-full border-2 border-[#1f4fd8] bg-white/60 px-6 text-[0.95rem] font-semibold text-[#0b1b4d] backdrop-blur transition hover:bg-white">
            <span class="grid size-5 place-items-center rounded-full bg-[#1f4fd8] text-white"><AppIcon name="play" class="size-3" /></span>{{ t('home.discover') }}
          </RouterLink>
        </div>
      </div>
    </section>

    <div class="mx-auto flex max-w-[1672px] flex-col gap-[15px] px-4 pt-3 sm:px-6 xl:px-8">
      <!-- Univers à explorer. -->
      <section class="relative z-10 grid gap-4 rounded-[26px] xl:h-[169px] bg-white/75 p-[10px] shadow-[0_10px_30px_-12px_rgba(30,64,175,0.25)] ring-1 ring-white/80 backdrop-blur lg:grid-cols-[17rem_1fr] lg:items-stretch xl:ps-0">
        <div class="flex flex-col justify-center gap-2 py-2 ps-6 pe-2">
          <h2 class="relative text-[1.3rem] font-extrabold leading-[1.1] text-[#0b1b4d]">
            <span aria-hidden="true" class="absolute -start-[0.85rem] top-0.5 h-7 w-1 rounded-full bg-[#6d3fe6]" />{{ t('home.universesTitle') }}
          </h2>
          <p class="text-[0.8rem] leading-snug text-slate-600">{{ t('home.universesText') }}</p>
          <RouterLink to="/games" class="mt-1 inline-flex h-7 items-center gap-1.5 self-start rounded-full bg-gradient-to-b from-[#1b63f5] to-[#0a3fd6] px-4 text-xs font-semibold text-white shadow-md transition hover:brightness-110">
            {{ t('home.exploreAll') }}<span :class="arrow"><AppIcon name="arrow" class="size-3.5" /></span>
          </RouterLink>
        </div>
        <ul class="grid grid-cols-2 gap-[14px] md:grid-cols-3 xl:grid-cols-5 xl:gap-[18px]">
          <li v-for="item in universes" :key="item.key">
            <RouterLink :to="item.to" class="relative flex h-full min-h-[8.75rem] flex-col items-center justify-between overflow-hidden rounded-[20px] bg-gradient-to-b px-3 pb-3 pt-4 text-center text-white shadow-lg ring-1 ring-white/50 transition hover:-translate-y-0.5" :class="item.tone">
              <AppIcon :name="item.icon" class="size-9 drop-shadow-md" />
              <span class="block text-[0.95rem] font-semibold leading-tight">{{ t(`home.u.${item.key}`) }}</span>
              <span class="block max-w-[11rem] text-xs leading-snug text-white/90">{{ t(`home.u.${item.key}Text`) }}</span>
              <span :class="arrow"><AppIcon name="arrow" class="size-5" /></span>
            </RouterLink>
          </li>
        </ul>
      </section>

      <!-- Chiffres de la plateforme (tirés de la base) et invitation aux jeux. -->
      <section class="grid gap-[26px] xl:grid-cols-[867fr_719fr]">
        <ul class="grid grid-cols-2 gap-y-3 rounded-2xl bg-white/75 px-3 py-2.5 xl:h-[62px] xl:items-center xl:py-0 shadow-[0_8px_24px_-14px_rgba(30,64,175,0.3)] ring-1 ring-white/80 backdrop-blur sm:grid-cols-4 sm:divide-x sm:divide-[#d9e2f8] rtl:sm:divide-x-reverse">
          <li v-for="item in stats" :key="item.key" class="flex items-center gap-3 px-4">
            <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-gradient-to-b from-[#e7efff] to-[#cfdcff] text-[#1f4fd8]"><AppIcon :name="item.icon" class="size-6" /></span>
            <span class="min-w-0 leading-tight">
              <span class="block text-[1.3rem] font-extrabold text-[#0b1b4d]" dir="ltr">{{ item.value }}</span>
              <span class="block text-[0.7rem] text-slate-600">{{ t(`home.${item.key}`) }}</span>
            </span>
          </li>
        </ul>
        <div class="relative flex min-h-[62px] flex-wrap items-center gap-4 rounded-2xl xl:h-[62px] xl:py-0 xl:flex-nowrap xl:pe-[9rem] bg-gradient-to-r from-[#4a35e6] via-[#6a4cf0] to-[#7b72fb] px-5 py-2 text-white shadow-[0_10px_26px_-12px_rgba(76,53,232,0.7)]">
          <img :src="TROPHY" alt="" aria-hidden="true" width="64" height="56" class="size-12 rounded-lg object-cover" />
          <span class="min-w-[11rem] flex-1">
            <span class="block text-[1.05rem] font-bold">{{ t('home.funTitle') }}</span>
            <span class="block text-[0.7rem] text-white/90">{{ t('home.funText') }}</span>
          </span>
          <RouterLink to="/games" class="inline-flex h-[30px] items-center gap-2 rounded-full bg-white px-4 text-xs font-bold text-[#2a3fd6] transition hover:bg-white/90">
            {{ t('home.discoverGames') }}<span :class="arrow"><AppIcon name="arrow" class="size-3.5" /></span>
          </RouterLink>
          <img :src="GIFT" alt="" aria-hidden="true" width="133" height="100" class="pointer-events-none absolute -top-[27px] end-0 hidden h-[100px] w-auto xl:block" />
        </div>
      </section>

      <!-- Cours, enseignants et invitation à s'inscrire : les cours et enseignants viennent de la base. -->
      <section class="grid gap-[15px] xl:grid-cols-[636fr_486fr_473fr]">
        <div class="rounded-2xl bg-white/80 px-4 pb-2 pt-3 shadow-[0_8px_24px_-14px_rgba(30,64,175,0.3)] ring-1 ring-white/80 backdrop-blur xl:h-[183px]">
          <div class="mb-2 flex items-center justify-between gap-3">
            <h2 class="flex items-center gap-2 text-base font-extrabold text-[#0b1b4d]"><span aria-hidden="true">🔥</span>{{ t('home.popularTitle') }}</h2>
            <RouterLink to="/courses" class="inline-flex shrink-0 items-center gap-1 whitespace-nowrap text-xs font-bold text-[#1f4fd8] hover:underline">{{ t('home.seeAll') }}<span :class="arrow"><AppIcon name="arrow" class="size-3.5" /></span></RouterLink>
          </div>
          <p v-if="!popular.length" class="py-8 text-center text-sm text-slate-600">{{ t('home.noCourses') }}</p>
          <div v-else class="relative">
            <button type="button" class="absolute -start-2.5 top-1/2 z-10 grid size-7 -translate-y-1/2 place-items-center rounded-full bg-white text-[#1f4fd8] shadow-lg ring-1 ring-slate-200 hover:bg-slate-50" :aria-label="t('home.prev')" @click="scrollRail(-1)"><AppIcon name="chevron" class="size-4 rotate-90 rtl:-rotate-90" /></button>
            <ul ref="rail" class="flex snap-x gap-[18px] overflow-x-auto scroll-smooth px-1 pb-1 [scrollbar-width:none]">
              <li v-for="course in popular" :key="course.id" class="w-[138px] shrink-0 snap-start">
                <RouterLink :to="`/courses/${course.id}`" class="block h-full overflow-hidden rounded-xl bg-white shadow-md ring-1 ring-slate-200/70 transition hover:-translate-y-0.5 hover:shadow-lg">
                  <img v-if="THUMBS[course.subject]" :src="THUMBS[course.subject]" alt="" aria-hidden="true" width="139" height="70" class="h-[68px] w-full object-cover" />
                  <span v-else class="grid h-[68px] place-items-center text-white" :class="subjectStyle(course.subject).band"><AppIcon :name="subjectStyle(course.subject).icon" class="size-8" /></span>
                  <span class="block px-2.5 py-2">
                    <span class="block truncate text-[0.8rem] font-bold text-[#0b1b4d]" dir="auto" :title="course.teacher_name">{{ course.title }}</span>
                    <span class="block truncate text-[0.68rem] text-slate-600">{{ t('home.levelLabel', { level: label('levels', course.level) }) }}</span>
                  </span>
                </RouterLink>
              </li>
            </ul>
            <button type="button" class="absolute -end-2.5 top-1/2 z-10 grid size-7 -translate-y-1/2 place-items-center rounded-full bg-white text-[#1f4fd8] shadow-lg ring-1 ring-slate-200 hover:bg-slate-50" :aria-label="t('home.next')" @click="scrollRail(1)"><AppIcon name="chevron" class="size-4 -rotate-90 rtl:rotate-90" /></button>
          </div>
        </div>

        <div class="rounded-2xl bg-white/80 px-4 pb-2 pt-3 shadow-[0_8px_24px_-14px_rgba(30,64,175,0.3)] ring-1 ring-white/80 backdrop-blur xl:h-[183px]">
          <div class="mb-2 flex items-center justify-between gap-3">
            <h2 class="flex items-center gap-2 text-base font-extrabold text-[#0b1b4d]"><span aria-hidden="true">👑</span>{{ t('home.bestTitle') }}</h2>
            <RouterLink to="/teachers" class="inline-flex shrink-0 items-center gap-1 whitespace-nowrap text-xs font-bold text-[#1f4fd8] hover:underline">{{ t('home.seeAll') }}<span :class="arrow"><AppIcon name="arrow" class="size-3.5" /></span></RouterLink>
          </div>
          <p v-if="!best.length" class="py-8 text-center text-sm text-slate-600">{{ t('home.noTeachers') }}</p>
          <ul v-else class="grid grid-cols-3 gap-3">
            <li v-for="teacher in best" :key="teacher.id" class="flex flex-col items-center gap-0 rounded-xl bg-white px-2 pb-2 pt-2 text-center shadow-md ring-1 ring-slate-200/70">
              <span class="relative"><UserAvatar :name="teacher.full_name" :src="teacher.photo_url" size="md" /><span aria-hidden="true" class="absolute bottom-0 end-0 size-3 rounded-full bg-emerald-400 ring-2 ring-white" /></span>
              <span class="mt-1 w-full truncate text-[0.8rem] font-bold text-[#0b1b4d]" dir="auto">{{ teacher.full_name }}</span>
              <span class="w-full truncate text-[0.68rem] text-slate-600" dir="auto">{{ label('subjects', teacher.subjects[0] ?? '') }}</span>
              <span v-if="teacher.rating !== null" class="text-[0.75rem] font-bold text-amber-600" dir="ltr">★ {{ teacher.rating }}</span>
              <RouterLink :to="`/teachers/${teacher.id}`" class="mt-1.5 inline-flex h-6 items-center gap-1 whitespace-nowrap rounded-full bg-gradient-to-b from-[#1b63f5] to-[#0a3fd6] px-3 text-[0.68rem] font-semibold text-white transition hover:brightness-110">{{ t('home.viewProfile') }}<span :class="arrow"><AppIcon name="arrow" class="size-3" /></span></RouterLink>
            </li>
          </ul>
        </div>

        <div class="relative isolate flex min-h-[11.4rem] flex-col justify-center overflow-hidden xl:h-[11.4rem] rounded-2xl bg-[linear-gradient(180deg,#c3e0fd_0%,#b5d7fc_62%,#7fb6fb_86%,#2b7dfd_100%)] p-6 shadow-[0_8px_24px_-14px_rgba(30,64,175,0.4)] ring-1 ring-white/80">
          <img :src="JOIN" alt="" aria-hidden="true" width="120" height="177" class="pointer-events-none absolute inset-y-0 end-0 -z-10 hidden h-full w-auto xl:block" />
          <h2 class="max-w-[17rem] text-[1.3rem] font-extrabold leading-tight text-[#0b1b4d]">{{ t('home.joinTitle') }}</h2>
          <p class="mt-2 max-w-[17rem] text-[0.8rem] leading-snug text-[#1b2859]">{{ t('home.joinText') }}</p>
          <RouterLink :to="space ?? '/register'" class="mt-4 inline-flex h-[38px] items-center gap-2 self-start rounded-full bg-gradient-to-b from-[#1747c9] to-[#0b2fa0] px-6 text-sm font-semibold text-white shadow-lg transition hover:brightness-110">
            {{ space ? t('home.mySpace') : t('home.createAccount') }}<span :class="arrow"><AppIcon name="arrow" class="size-4" /></span>
          </RouterLink>
        </div>
      </section>
    </div>
  </div>
</template>
