<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import { api } from '../api/client'
import type { Role } from '../api/types'
import AppIcon, { type IconName } from '../components/AppIcon.vue'
import BrandMark from '../components/BrandMark.vue'
import LanguageMenu from '../components/LanguageMenu.vue'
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
const isAdmin = computed(() => auth.user?.role === 'admin' || auth.user?.role === 'super_admin')
function search() {
  const q = query.value.trim()
  // L'administrateur cherche des comptes ; les autres cherchent dans le catalogue.
  router.push({ path: isAdmin.value ? '/admin/users' : '/courses', query: q ? { q } : {} })
  open.value = false
}
/** Mention sous le logo : « Admin Panel » et « Espace Parent » sur les maquettes, le slogan sinon. */
const space = computed(() => {
  const role = auth.user?.role
  if (role === 'admin' || role === 'super_admin') return t('shell.adminSpace')
  if (role === 'parent') return t('shell.parentSpace')
  return t('home.tagline')
})
/** Le tableau de bord occupe toute la largeur ; les autres pages restent dans une colonne lisible. */
const fluid = computed(() => !!auth.user && route.path === '/dashboard')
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
  <div class="min-h-screen text-slate-900" :class="auth.user ? 'app-bg lg:ps-52' : 'flex flex-col bg-slate-50'" @keydown.esc="closeWithEscape">
    <a href="#content" class="sr-only focus:not-sr-only focus:p-2">{{ t('nav.skip') }}</a>

    <template v-if="auth.user">
      <div v-if="open" class="fixed inset-0 z-30 bg-slate-950/50 lg:hidden" aria-hidden="true" @click="open = false" />
      <aside
        id="site-menu"
        class="fixed inset-y-0 start-0 z-40 flex w-56 flex-col bg-[radial-gradient(320px_220px_at_30%_0%,rgb(67_56_202/0.55),transparent_70%),linear-gradient(180deg,#0b1a63_0%,#0a1552_55%,#0b1b66_100%)] text-white shadow-lift transition-transform duration-200 lg:visible lg:w-52 lg:translate-x-0 lg:shadow-none lg:rtl:translate-x-0 print:hidden"
        :class="open ? 'translate-x-0' : 'invisible -translate-x-full rtl:translate-x-full'"
      >
        <RouterLink to="/" class="flex shrink-0 flex-col items-center px-4 pb-4 pt-5 text-center">
          <BrandMark class="size-14 drop-shadow-[0_6px_14px_rgba(59,130,246,0.55)]" />
          <span class="mt-1 text-[1.7rem] font-extrabold leading-tight tracking-tight">EduNova</span>
          <span class="text-xs font-medium text-white/85">{{ space }}</span>
        </RouterLink>
        <button type="button" class="absolute end-3 top-3 grid size-10 place-items-center rounded-xl text-white/70 hover:bg-white/10 hover:text-white lg:hidden" :aria-label="t('nav.menu')" @click="closeWithEscape">
          <AppIcon name="close" class="size-5" />
        </button>
        <nav :aria-label="t('nav.main')" class="flex flex-1 flex-col gap-1 overflow-y-auto px-3 py-2">
          <template v-for="[to, key] in links" :key="to">
            <RouterLink
              :to="to!"
              class="group flex min-h-11 items-center gap-3 rounded-xl px-3 text-[0.9rem] font-medium text-white/90 transition hover:bg-white/10"
              active-class="bg-gradient-to-r! from-[#2f6bff]! to-[#1f4fe0]! text-white! shadow-[0_0_22px_rgba(59,130,246,0.55)] ring-1 ring-white/25"
            >
              <AppIcon :name="ICONS[key!] ?? 'arrow'" class="size-5 shrink-0" />
              <span class="min-w-0 flex-1 truncate">{{ t(`nav.${key}`) }}</span>
              <span v-if="key === 'notifications' && unread" class="grid min-w-5 place-items-center rounded-full bg-rose-500 px-1.5 text-xs font-bold leading-5 text-white" dir="ltr" :aria-label="t('nav.unread', { count: unread })">{{ unread }}</span>
            </RouterLink>
          </template>
        </nav>
        <div class="shrink-0 px-3 pb-4 pt-2">
          <button type="button" data-test="logout" class="flex min-h-11 w-full items-center gap-3 rounded-xl px-3 text-[0.9rem] font-medium text-white/90 transition hover:bg-white/10" @click="logout">
            <AppIcon name="logout" class="size-5" />
            {{ t('nav.logout') }}
          </button>
        </div>
      </aside>
    </template>

    <div :class="auth.user ? 'flex min-h-screen flex-col' : 'contents'">
      <header v-if="auth.user" class="sticky top-0 z-20 flex h-[4.25rem] items-center gap-3 px-4 print:hidden sm:px-7">
        <button ref="burger" type="button" class="btn-light size-11 p-0 lg:hidden" :aria-label="t('nav.menu')" :aria-expanded="open" aria-controls="site-menu" data-test="menu" @click="open = !open">
          <AppIcon :name="open ? 'close' : 'menu'" />
        </button>
        <div role="search" class="relative hidden min-w-0 max-w-[29rem] flex-1 sm:block">
          <AppIcon name="search" class="pointer-events-none absolute z-10 start-4 top-1/2 size-5 -translate-y-1/2 text-brand-800" />
          <input v-model="query" type="text" enterkeyhint="search" data-test="shell-search" maxlength="80" class="h-11 w-full rounded-xl border-0 bg-surface/80 ps-12 pe-4 text-sm text-slate-900 shadow-sm ring-1 ring-slate-200/70 backdrop-blur placeholder:text-slate-500 focus:ring-2 focus:ring-brand-600 focus:outline-none" :placeholder="isAdmin ? t('shell.searchAdmin') : t('shell.search')" :aria-label="isAdmin ? t('shell.searchAdmin') : t('shell.search')" @keydown.enter.prevent="search" />
        </div>
        <div class="ms-auto flex items-center gap-2.5">
          <LanguageMenu />
          <ThemeSwitcher />
          <RouterLink to="/notifications" class="relative grid size-11 place-items-center rounded-xl bg-surface/80 text-slate-700 shadow-sm ring-1 ring-slate-200/70 backdrop-blur hover:bg-surface" :aria-label="t('nav.notifications')">
            <AppIcon name="bell" class="size-5" />
            <span v-if="unread" class="absolute -end-1.5 -top-1.5 grid min-w-5 place-items-center rounded-full bg-rose-500 px-1 text-[0.7rem] font-bold leading-5 text-white ring-2 ring-white" dir="ltr">{{ unread }}</span>
          </RouterLink>
          <RouterLink to="/account" class="flex items-center gap-3 rounded-xl py-1 ps-1 pe-2 hover:bg-surface/60">
            <UserAvatar :name="auth.user.full_name" size="sm" />
            <span class="hidden min-w-0 leading-tight md:block">
              <span class="block max-w-40 truncate text-sm font-bold">{{ auth.user.full_name }}</span>
              <span class="block text-xs text-slate-600">{{ t(`roles.${auth.user.role}`) }}</span>
            </span>
            <AppIcon name="chevron" class="hidden size-4 text-slate-600 md:block" />
          </RouterLink>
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

      <main id="content" class="mx-auto w-full flex-1" :class="wide ? '' : fluid ? 'px-4 pb-8 pt-2 sm:px-7' : 'max-w-6xl px-4 py-6 sm:px-8 sm:py-8'">
        <RouterView :key="$route.fullPath" />
      </main>

      <footer v-if="auth.user" class="px-4 py-3 sm:px-7 print:hidden">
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
