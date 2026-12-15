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

/** Menu public, comme sur la maquette : le lien « Accueil » n'est actif que sur la page d'accueil. */
const publicLinks: readonly (readonly [string, string, IconName])[] = [
  ['/', 'home', 'home'],
  ['/courses', 'courses', 'book'],
  ['/teachers', 'tutors', 'teacher'],
  ['/library', 'library', 'inbox'],
  ['/games', 'gamesAi', 'trophy'],
]
const query = ref('')
function search() {
  const q = query.value.trim()
  router.push({ path: '/courses', query: q ? { q } : {} })
  open.value = false
}
/** L'accueil du visiteur occupe toute la largeur : le bandeau et les rangées gèrent leurs marges. */
const wide = computed(() => !auth.user && route.path === '/')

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
      <header v-else class="sticky top-0 z-30 border-b border-brand-100 bg-surface/95 backdrop-blur print:hidden">
        <div class="mx-auto flex max-w-none flex-wrap items-center gap-x-3 gap-y-1 px-4 py-3 sm:px-6 xl:px-8">
          <RouterLink to="/" class="flex items-center gap-3 xl:order-1">
            <span aria-hidden="true" class="grid size-10 place-items-center rounded-xl bg-gradient-to-br from-brand-600 to-violet-600 text-lg font-extrabold text-white shadow-md shadow-brand-600/30">E</span>
            <span class="leading-tight">
              <span class="block text-xl font-extrabold text-brand-800">EduNova</span>
              <span class="block text-[11px] font-medium text-slate-500">{{ t('home.tagline') }}</span>
            </span>
          </RouterLink>
          <button ref="burger" type="button" class="btn-light ms-auto size-11 p-0 xl:hidden" :aria-label="t('nav.menu')" :aria-expanded="open" aria-controls="site-menu" data-test="menu" @click="open = !open">
            <AppIcon :name="open ? 'close' : 'menu'" />
          </button>

          <div id="site-menu" class="max-h-[calc(100dvh-5rem)] basis-full flex-col gap-3 overflow-y-auto pb-3 pt-2 xl:contents xl:max-h-none xl:overflow-visible" :class="open ? 'flex' : 'hidden'">
            <div class="order-2 flex flex-wrap items-center gap-3 xl:order-3 xl:ms-auto">
              <form role="search" class="relative w-full 2xl:w-64 xl:hidden 2xl:block" @submit.prevent="search">
                <AppIcon name="search" class="pointer-events-none absolute start-3 top-1/2 size-4 -translate-y-1/2 text-slate-500" />
                <input v-model="query" type="search" maxlength="80" class="input h-10 w-full rounded-full ps-9 text-sm" :placeholder="t('home.searchPlaceholder')" :aria-label="t('home.searchPlaceholder')" />
              </form>
              <LanguageSwitcher />
              <ThemeSwitcher />
              <RouterLink to="/login" class="btn-light min-h-10 whitespace-nowrap rounded-full px-5 py-1.5 text-sm">{{ t('nav.login') }}</RouterLink>
              <RouterLink to="/register" class="btn min-h-10 whitespace-nowrap rounded-full px-5 py-1.5 text-sm">{{ t('nav.register') }}</RouterLink>
            </div>
            <nav :aria-label="t('nav.main')" class="order-1 flex flex-col gap-1 xl:order-2 xl:flex-1 xl:flex-row xl:items-center xl:justify-center">
              <RouterLink v-for="[to, key, icon] in publicLinks" :key="to" :to="to" class="inline-flex items-center gap-2 whitespace-nowrap rounded-full px-3.5 py-2 text-sm font-semibold text-slate-700 transition hover:bg-brand-50 hover:text-brand-800" :active-class="to === '/' ? '' : 'bg-brand-600! text-white! hover:bg-brand-700!'" exact-active-class="bg-brand-600! text-white! hover:bg-brand-700!">
                <AppIcon :name="icon" class="size-4 xl:hidden 2xl:block" />{{ t(`nav.${key}`) }}
              </RouterLink>
            </nav>
          </div>
        </div>
      </header>

      <main id="content" class="mx-auto w-full flex-1" :class="wide ? '' : 'max-w-6xl px-4 py-6 sm:px-8 sm:py-8'">
        <RouterView :key="$route.fullPath" />
      </main>

      <footer v-if="auth.user" class="border-t border-slate-200 bg-surface px-4 py-3 sm:px-8 print:hidden">
        <ApiStatus />
      </footer>
      <footer v-else class="bg-gradient-to-r from-[#0b1b4d] to-[#14286b] text-white print:hidden">
        <div class="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-x-8 gap-y-4 px-4 py-6 sm:px-8">
          <RouterLink to="/" class="flex items-center gap-3">
            <span aria-hidden="true" class="grid size-10 place-items-center rounded-xl bg-gradient-to-br from-brand-500 to-violet-500 text-lg font-extrabold">E</span>
            <span class="leading-tight">
              <span class="block text-xl font-extrabold">EduNova</span>
              <span class="block text-[11px] text-white/70">{{ t('home.tagline') }}</span>
            </span>
          </RouterLink>
          <nav :aria-label="t('footer.links')" class="flex flex-wrap items-center gap-x-6 gap-y-2 text-sm text-white/85">
            <RouterLink to="/courses" class="hover:underline">{{ t('nav.courses') }}</RouterLink>
            <RouterLink to="/teachers" class="hover:underline">{{ t('nav.tutors') }}</RouterLink>
            <RouterLink to="/games" class="hover:underline">{{ t('nav.gamesAi') }}</RouterLink>
            <RouterLink to="/register" class="hover:underline">{{ t('nav.register') }}</RouterLink>
          </nav>
          <p class="text-sm text-white/85">{{ t('home.together') }} <span aria-hidden="true" class="text-rose-400">♥</span></p>
        </div>
        <ul class="mx-auto flex max-w-7xl flex-wrap gap-2 border-t border-white/10 px-4 py-3 text-sm sm:px-8">
          <li v-for="code in LEVEL_CODES" :key="code">
            <RouterLink :to="`/levels/${code}`" class="inline-flex min-h-9 items-center rounded-full border border-white/20 px-3 text-white/85 hover:bg-white/10">{{ t(`badge.${code}`) }}</RouterLink>
          </li>
        </ul>
        <div class="mx-auto max-w-7xl border-t border-white/10 px-4 py-3 sm:px-8 [&_p]:text-white/70!">
          <ApiStatus />
        </div>
      </footer>
    </div>
  </div>
</template>
