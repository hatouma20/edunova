<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import { api } from '../api/client'
import type { Role } from '../api/types'
import AppIcon, { type IconName } from '../components/AppIcon.vue'
import LanguageSwitcher from '../components/LanguageSwitcher.vue'
import ThemeSwitcher from '../components/ThemeSwitcher.vue'
import UserAvatar from '../components/UserAvatar.vue'
import { LEVEL_CODES } from '../features/levels/levels'
import ApiStatus from '../features/system/ApiStatus.vue'
import { useAuthStore } from '../stores/auth'

const { t } = useI18n()
const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

/** Pastille des notifications non lues, relue à chaque changement de page (rien en direct). */
const unread = ref(0)
async function refreshUnread() {
  if (!auth.user || route.path === '/notifications') {
    unread.value = 0
    return
  }
  try {
    unread.value = (await api<{ unread: number }>('GET', '/notifications')).unread
  } catch {
    unread.value = 0 // la pastille est un confort : une erreur ne doit rien bloquer
  }
}
watch(() => [auth.user?.id, route.path], refreshUnread, { immediate: true })

const common = [
  ['/notifications', 'notifications'],
  ['/account', 'account'],
]
const admin = [
  ['/dashboard', 'dashboard'],
  ['/library', 'library'],
  ['/admin/profiles', 'reviewProfiles'],
  ['/admin/users', 'users'],
  ['/admin/reports', 'reports'],
  ['/admin/audit', 'audit'],
  ...common,
]
const menus: Record<Role, string[][]> = {
  teacher: [['/dashboard', 'dashboard'], ['/library', 'library'], ['/teacher/profile', 'profile'], ['/teacher/courses', 'teacherCourses'], ['/teacher/slots', 'slots'], ['/bookings', 'bookings'], ...common],
  student: [['/dashboard', 'dashboard'], ['/library', 'library'], ['/courses', 'courses'], ['/my/assessments', 'assessments'], ['/my/courses', 'myCourses'], ['/games', 'games'], ['/teachers', 'teachers'], ['/bookings', 'bookings'], ...common],
  parent: [['/dashboard', 'dashboard'], ['/library', 'library'], ['/courses', 'courses'], ['/my/assessments', 'assessments'], ['/my/courses', 'myCourses'], ['/games', 'games'], ['/teachers', 'teachers'], ['/children', 'children'], ['/bookings', 'bookings'], ...common],
  admin,
  super_admin: admin,
}
/** Une icône par entrée du menu latéral. */
const ICONS: Record<string, IconName> = {
  dashboard: 'grid',
  profile: 'user',
  teacherCourses: 'book',
  slots: 'clock',
  bookings: 'calendar',
  notifications: 'bell',
  account: 'cog',
  courses: 'book',
  library: 'inbox',
  assessments: 'exam',
  myCourses: 'trend',
  games: 'trophy',
  teachers: 'teacher',
  children: 'family',
  reviewProfiles: 'shield',
  users: 'family',
  reports: 'flag',
  audit: 'list',
}
const links = computed(() =>
  auth.user
    ? menus[auth.user.role]
    : [
        ['/courses', 'courses'],
        ['/teachers', 'teachers'],
      ],
)

// Menu replié sur petit écran : un seul jeu de liens, mis en page par le CSS.
const open = ref(false)
const burger = ref<HTMLButtonElement>()
watch(() => route.fullPath, () => (open.value = false))

function closeWithEscape() {
  if (!open.value) return
  open.value = false
  nextTick(() => burger.value?.focus())
}

async function logout() {
  await auth.logout()
  router.push('/')
}
</script>

<template>
  <!-- Une seule arborescence pour les deux états : la page affichée ne doit pas être recréée à la connexion ni à la déconnexion. -->
  <div class="min-h-screen bg-slate-50 text-slate-900" :class="auth.user ? 'lg:ps-64' : 'flex flex-col'" @keydown.esc="closeWithEscape">
    <a href="#content" class="sr-only focus:not-sr-only focus:p-2">{{ t('nav.skip') }}</a>

    <template v-if="auth.user">
      <div v-if="open" class="fixed inset-0 z-30 bg-slate-950/50 lg:hidden" aria-hidden="true" @click="open = false" />
      <aside
        id="site-menu"
        class="fixed inset-y-0 start-0 z-40 flex w-64 flex-col bg-gradient-to-b from-ink to-brand-900 text-white shadow-lift transition-transform duration-200 lg:visible lg:translate-x-0 lg:shadow-none lg:rtl:translate-x-0 print:hidden"
        :class="open ? 'translate-x-0' : 'invisible -translate-x-full rtl:translate-x-full'"
      >
        <RouterLink to="/" class="flex h-16 shrink-0 items-center gap-3 px-5 text-xl font-extrabold">
          <span aria-hidden="true" class="grid size-9 place-items-center rounded-xl bg-gradient-to-br from-brand-400 to-violet-500 text-white shadow-lg shadow-brand-900/50">E</span>
          EduNova
        </RouterLink>
        <button type="button" class="absolute end-3 top-3 grid size-10 place-items-center rounded-xl text-white/70 hover:bg-white/10 hover:text-white lg:hidden" :aria-label="t('nav.menu')" @click="closeWithEscape">
          <AppIcon name="close" class="size-5" />
        </button>
        <nav :aria-label="t('nav.main')" class="flex flex-1 flex-col gap-1 overflow-y-auto px-3 py-3">
          <template v-for="[to, key] in links" :key="to">
            <div v-if="key === 'notifications'" class="my-2 border-t border-white/10" aria-hidden="true" />
            <RouterLink
              :to="to!"
              class="group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold text-white/70 transition hover:bg-white/10 hover:text-white"
              active-class="bg-white/15! text-white! shadow-sm"
            >
              <AppIcon :name="ICONS[key!] ?? 'arrow'" class="size-5 opacity-80 group-hover:opacity-100" />
              <span class="min-w-0 flex-1 truncate">{{ t(`nav.${key}`) }}</span>
              <span v-if="key === 'notifications' && unread" class="rounded-full bg-rose-500 px-1.5 py-0.5 text-xs font-bold text-white" dir="ltr" :aria-label="t('nav.unread', { count: unread })">{{ unread }}</span>
            </RouterLink>
          </template>
        </nav>
        <div class="shrink-0 border-t border-white/10 p-3">
          <div class="flex items-center gap-3 rounded-xl bg-white/5 p-3">
            <UserAvatar :name="auth.user.full_name" size="sm" />
            <p class="min-w-0 flex-1 leading-tight">
              <span class="block truncate text-sm font-semibold">{{ auth.user.full_name }}</span>
              <span class="block truncate text-xs text-white/60">{{ t(`roles.${auth.user.role}`) }}</span>
            </p>
          </div>
          <button type="button" data-test="logout" class="mt-2 flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold text-white/70 transition hover:bg-white/10 hover:text-white" @click="logout">
            <AppIcon name="logout" class="size-5 opacity-80" />
            {{ t('nav.logout') }}
          </button>
        </div>
      </aside>
    </template>

    <div :class="auth.user ? 'flex min-h-screen flex-col' : 'contents'">
      <header v-if="auth.user" class="sticky top-0 z-20 flex h-16 items-center gap-3 border-b border-slate-200 bg-surface/90 px-4 backdrop-blur sm:px-8 print:hidden">
        <button ref="burger" type="button" class="btn-light size-11 p-0 lg:hidden" :aria-label="t('nav.menu')" :aria-expanded="open" aria-controls="site-menu" data-test="menu" @click="open = !open">
          <AppIcon :name="open ? 'close' : 'menu'" />
        </button>
        <RouterLink to="/" class="flex items-center gap-2 text-lg font-extrabold text-brand-700 lg:hidden">EduNova</RouterLink>
        <div class="ms-auto flex items-center gap-2">
          <LanguageSwitcher />
          <ThemeSwitcher />
        </div>
      </header>
      <header v-else class="sticky top-0 z-30 border-b border-slate-200 bg-surface lg:bg-surface/95 lg:backdrop-blur print:hidden">
        <div class="mx-auto flex max-w-6xl flex-wrap items-center gap-x-3 gap-y-1 px-4 py-3">
          <RouterLink to="/" class="flex items-center gap-2 text-xl font-extrabold text-brand-700 lg:order-1">
            <span aria-hidden="true" class="grid size-9 place-items-center rounded-xl bg-brand-600 text-white">E</span>
            EduNova
          </RouterLink>
          <button ref="burger" type="button" class="btn-light ms-auto size-11 p-0 lg:hidden" :aria-label="t('nav.menu')" :aria-expanded="open" aria-controls="site-menu" data-test="menu" @click="open = !open">
            <AppIcon :name="open ? 'close' : 'menu'" />
          </button>

          <div id="site-menu" class="max-h-[calc(100dvh-5rem)] basis-full flex-col gap-3 overflow-y-auto pb-3 pt-2 lg:contents lg:max-h-none lg:overflow-visible" :class="open ? 'flex' : 'hidden'">
            <div class="order-2 flex flex-wrap items-center gap-3 lg:order-3 lg:ms-auto">
              <LanguageSwitcher />
              <ThemeSwitcher />
              <RouterLink to="/login" class="btn-light">{{ t('nav.login') }}</RouterLink>
              <RouterLink to="/register" class="btn min-h-10 px-4 py-1.5 text-sm">{{ t('nav.register') }}</RouterLink>
            </div>
            <nav :aria-label="t('nav.main')" class="order-1 flex flex-col gap-1 lg:order-2 lg:flex-1 lg:flex-row lg:ps-6">
              <RouterLink v-for="[to, key] in links" :key="to" :to="to!" class="rounded-xl px-3 py-2.5 text-sm font-semibold text-slate-600 transition hover:bg-slate-100 hover:text-slate-900 lg:py-1.5" active-class="bg-brand-50! text-brand-700!">
                {{ t(`nav.${key}`) }}
              </RouterLink>
            </nav>
          </div>
        </div>
      </header>

      <main id="content" class="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-8 sm:py-8">
        <RouterView :key="$route.fullPath" />
      </main>

      <footer v-if="auth.user" class="border-t border-slate-200 bg-surface px-4 py-3 sm:px-8 print:hidden">
        <ApiStatus />
      </footer>
      <footer v-else class="border-t border-slate-200 bg-surface print:hidden">
        <div class="mx-auto grid max-w-6xl gap-8 px-4 py-10 sm:grid-cols-3">
          <div>
            <p class="text-lg font-extrabold text-brand-700">EduNova</p>
            <p class="mt-2 text-sm text-slate-600">{{ t('footer.about') }}</p>
          </div>
          <div>
            <p class="text-sm font-bold">{{ t('home.levelsTitle') }}</p>
            <ul class="mt-3 flex flex-wrap gap-2 text-sm">
              <li v-for="code in LEVEL_CODES" :key="code">
                <RouterLink :to="`/levels/${code}`" class="inline-flex min-h-9 items-center rounded-full border border-slate-200 bg-surface px-3 hover:border-brand-600">{{ t(`badge.${code}`) }}</RouterLink>
              </li>
            </ul>
          </div>
          <div>
            <p class="text-sm font-bold">{{ t('footer.links') }}</p>
            <ul class="mt-3 flex flex-col gap-1 text-sm text-slate-600">
              <li><RouterLink to="/courses" class="hover:underline">{{ t('nav.courses') }}</RouterLink></li>
              <li><RouterLink to="/teachers" class="hover:underline">{{ t('nav.teachers') }}</RouterLink></li>
            </ul>
          </div>
        </div>
        <div class="mx-auto max-w-6xl border-t border-slate-200 px-4 py-3">
          <ApiStatus />
        </div>
      </footer>
    </div>
  </div>
</template>
