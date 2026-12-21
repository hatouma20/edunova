<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import { api } from '../api/client'
import type { Role } from '../api/types'
import AppIcon, { type IconName } from '../components/AppIcon.vue'
import BrandMark from '../components/BrandMark.vue'
import LanguageMenu from '../components/LanguageMenu.vue'
import ThemeSwitcher from '../components/ThemeSwitcher.vue'
import UserAvatar from '../components/UserAvatar.vue'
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
/** Devoirs encore à rendre (élève) : pastille du menu, relue avec les notifications. */
const due = ref(0)
async function refreshDue() {
  if (auth.user?.role !== 'student') {
    due.value = 0
    return
  }
  try {
    due.value = (await api<{ status: string }[]>('GET', '/my/assessments')).filter((item) => item.status === 'todo' || item.status === 'in_progress').length
  } catch {
    due.value = 0
  }
}
watch(() => [auth.user?.id, route.path], () => void Promise.all([refreshUnread(), refreshDue()]), { immediate: true })

const admin = [
  ['/dashboard', 'dashboard'],
  ['/admin/users', 'users'],
  ['/admin/users?role=teacher', 'tutors'],
  ['/admin/users?role=student', 'students'],
  ['/courses', 'content'],
  ['/library', 'library'],
  ['/bookings', 'meetings'],
  ['/games', 'gamesAi'],
  ['/admin/audit', 'activities'],
  ['/admin/profiles', 'reviewProfiles'],
  ['/admin/reports', 'reports'],
  ['/account', 'settings'],
  ['/help', 'support'],
]
const menus: Record<Role, string[][]> = {
  teacher: [['/dashboard', 'dashboard'], ['/teacher/courses', 'teacherCourses'], ['/teacher/assessments', 'teacherAssessments'], ['/bookings', 'mySessions'], ['/teacher/students', 'myStudents'], ['/library', 'library'], ['/teacher/slots', 'slots'], ['/teacher/profile', 'myProfile'], ['/account', 'settings']],
  student: [['/dashboard', 'home'], ['/my/courses', 'studentCourses'], ['/courses', 'catalog'], ['/teachers', 'myTeachers'], ['/library', 'library'], ['/games', 'games'], ['/courses?subject=computer_science', 'coding'], ['/my/assessments', 'myHomework'], ['/bookings', 'myMeetings'], ['/account', 'settings'], ['/help', 'helpSupport']],
  parent: [['/dashboard', 'dashboard'], ['/children', 'children'], ['/my/courses', 'followUp'], ['/courses', 'coursesActivities'], ['/my/assessments', 'assessments'], ['/library', 'library'], ['/teachers', 'teachers'], ['/bookings', 'meetings'], ['/games', 'games'], ['/account', 'settings'], ['/help', 'helpSupport']],
  admin,
  super_admin: admin,
}
/** Une icône par entrée du menu latéral. */
const ICONS: Record<string, IconName> = {
  dashboard: 'grid',
  profile: 'user',
  teacherCourses: 'book',
  teacherAssessments: 'exam',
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
  followUp: 'trend',
  coursesActivities: 'book',
  helpSupport: 'support',
  myProfile: 'user',
  mySessions: 'calendar',
  myStudents: 'family',
  tutors: 'teacher',
  students: 'family',
  content: 'book',
  settings: 'cog',
  support: 'support',
  meetings: 'calendar',
  activities: 'list',
  gamesAi: 'gamepad',
  home: 'home',
  studentCourses: 'trend',
  catalog: 'book',
  myTeachers: 'teacher',
  coding: 'code',
  myHomework: 'exam',
  myMeetings: 'calendar',
}
/** Entrée active du menu : le chemin, et le filtre `role` quand l'entrée en porte un (Enseignants, Élèves). */
function isCurrent(to: string) {
  const [path, search] = to.split('?')
  if (route.path !== path && !route.path.startsWith(`${path}/`)) return false
  const params = new URLSearchParams(search ?? '')
  const subject = params.get('subject')
  if (subject) return route.query.subject === subject
  if (path === '/courses' && route.query.subject) return false
  const wanted = params.get('role')
  return wanted ? route.query.role === wanted : !(path === '/admin/users' && route.query.role)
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
  ['/teachers', 'tutors', 'family'],
  ['/library', 'library', 'inbox'],
  ['/games', 'gamesAi', 'gamepad'],
  ['/about', 'about', 'shield'],
]
const query = ref('')
const isAdmin = computed(() => auth.user?.role === 'admin' || auth.user?.role === 'super_admin')
/** Maquettes administrateur et parent : carte du compte en bas du menu, déconnexion en icône dans la barre du haut. */
/** Maquette enseignant : la barre du haut flotte sur la photo du bandeau, qui commence tout en haut de la page. */
const overlay = computed(() => (auth.user?.role === 'teacher' || auth.user?.role === 'student') && route.path === '/dashboard')
const isParent = computed(() => auth.user?.role === 'parent')
const card = computed(() => isAdmin.value || auth.user?.role === 'parent')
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
  if (role === 'teacher') return t('shell.teacherSpace')
  if (role === 'student') return t('shell.studentSpace')
  return t('home.tagline')
})
/** Connecté, on voit la coque (barre latérale) partout sauf sur l'accueil public, qui garde l'en-tête de la maquette. */
const shell = computed(() => !!auth.user && route.path !== '/')
const home = computed(() => route.path === '/')
/** Le tableau de bord occupe toute la largeur ; les autres pages restent dans une colonne lisible. */
const fluid = computed(() => !!auth.user && route.path === '/dashboard')
/** L'accueil du visiteur occupe toute la largeur : le bandeau et les rangées gèrent leurs marges. */
const wide = computed(() => !shell.value && route.path === '/')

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
  <div class="min-h-screen text-slate-900" :class="shell ? 'app-bg lg:ps-60' : 'flex flex-col bg-[#e9effe]'" @keydown.esc="closeWithEscape">
    <a href="#content" class="sr-only focus:not-sr-only focus:p-2">{{ t('nav.skip') }}</a>

    <template v-if="shell">
      <div v-if="open" class="fixed inset-0 z-30 bg-slate-950/50 lg:hidden" aria-hidden="true" @click="open = false" />
      <aside
        id="site-menu"
        class="fixed inset-y-0 start-0 z-40 flex w-56 flex-col bg-[radial-gradient(320px_220px_at_30%_0%,rgb(67_56_202/0.55),transparent_70%),linear-gradient(180deg,#0b1a63_0%,#0a1552_55%,#0b1b66_100%)] text-white shadow-lift transition-transform duration-200 lg:visible lg:w-60 lg:translate-x-0 lg:shadow-none lg:rtl:translate-x-0 print:hidden"
        :class="open ? 'translate-x-0' : 'invisible -translate-x-full rtl:translate-x-full'"
      >
        <RouterLink to="/" class="flex shrink-0 flex-col items-center px-4 pb-4 pt-5 text-center [@media(max-height:700px)]:pb-1 [@media(max-height:700px)]:pt-2.5">
          <BrandMark class="size-14 [@media(max-height:700px)]:size-9 drop-shadow-[0_6px_14px_rgba(59,130,246,0.55)]" />
          <span class="mt-1 text-[1.7rem] font-extrabold leading-tight tracking-tight [@media(max-height:700px)]:mt-0 [@media(max-height:700px)]:text-xl">EduNova</span>
          <span class="text-xs font-medium text-white/85">{{ space }}</span>
        </RouterLink>
        <button type="button" class="absolute end-3 top-3 grid size-10 place-items-center rounded-xl text-white/70 hover:bg-white/10 hover:text-white lg:hidden" :aria-label="t('nav.menu')" @click="closeWithEscape">
          <AppIcon name="close" class="size-5" />
        </button>
        <nav :aria-label="t('nav.main')" class="flex flex-1 flex-col gap-1 overflow-y-auto px-3 py-2 [@media(max-height:700px)]:gap-0.5 [@media(max-height:700px)]:py-1">
          <template v-for="[to, key] in links" :key="to">
            <RouterLink
              :to="to!"
              class="group flex min-h-11 [@media(max-height:700px)]:min-h-9 items-center gap-3 rounded-xl px-3 text-[0.88rem] font-medium text-white/90 transition hover:bg-white/10"
              active-class=""
              exact-active-class=""
              :class="isCurrent(to!) ? 'bg-gradient-to-r from-[#2f6bff] to-[#1f4fe0] text-white shadow-[0_0_22px_rgba(59,130,246,0.55)] ring-1 ring-white/25' : ''"
            >
              <AppIcon :name="ICONS[key!] ?? 'arrow'" class="size-5 shrink-0" />
              <span class="min-w-0 flex-1 truncate">{{ t(`nav.${key}`) }}</span>
              <span v-if="key === 'myHomework' && due" class="grid min-w-5 place-items-center rounded-full bg-rose-500 px-1.5 text-xs font-bold leading-5 text-white" dir="ltr" :aria-label="`${due} ${t('dashboard.todo')}`">{{ due }}</span>
              <span v-if="key === 'notifications' && unread" class="grid min-w-5 place-items-center rounded-full bg-rose-500 px-1.5 text-xs font-bold leading-5 text-white" dir="ltr" :aria-label="t('nav.unread', { count: unread })">{{ unread }}</span>
            </RouterLink>
          </template>
        </nav>
        <div v-if="isParent" class="mx-3 mb-3 hidden shrink-0 rounded-2xl [@media(min-height:960px)]:block bg-gradient-to-br from-[#3b3fd1] to-[#5b3fd1] p-3 text-center shadow-lg ring-1 ring-white/20">
          <span class="mx-auto mb-1 grid size-9 place-items-center rounded-full bg-amber-300/90 text-[#0b1a63]"><AppIcon name="family" class="size-5" /></span>
          <p class="text-sm font-extrabold">{{ t('shell.familyTitle') }}</p>
          <p class="mt-0.5 text-[0.7rem] leading-snug text-white/80">{{ t('shell.familyText') }}</p>
          <RouterLink to="/about" class="mt-2 inline-flex min-h-8 items-center rounded-lg bg-[#0b1a63]/80 px-3 text-[0.72rem] font-semibold hover:bg-[#0b1a63]">{{ t('shell.familyMore') }}</RouterLink>
        </div>
        <div class="shrink-0 px-3 pb-4 pt-2 [@media(max-height:700px)]:pb-2">
          <div v-if="card && auth.user" class="flex items-center gap-2.5 rounded-xl bg-white/5 px-2.5 py-2 ring-1 ring-white/10">
            <UserAvatar :name="auth.user.full_name" size="sm" />
            <span class="min-w-0 flex-1 leading-tight">
              <span class="block truncate text-xs font-bold" dir="auto">{{ auth.user.full_name }}</span>
              <span class="block truncate text-[0.7rem] text-white/70">{{ t(`roles.${auth.user.role}`) }}</span>
            </span>
            <RouterLink to="/account" class="grid size-8 shrink-0 place-items-center rounded-lg text-white/70 hover:bg-white/10 hover:text-white" :aria-label="t('nav.account')"><AppIcon name="cog" class="size-4" /></RouterLink>
          </div>
          <button v-else type="button" data-test="logout" class="flex min-h-11 w-full items-center gap-3 rounded-xl px-3 text-[0.9rem] font-medium text-white/90 transition hover:bg-white/10" @click="logout">
            <AppIcon name="logout" class="size-5" />
            {{ t('nav.logout') }}
          </button>
        </div>
      </aside>
    </template>

    <div :class="shell ? 'relative flex min-h-screen flex-col' : 'contents'">
      <header v-if="shell && auth.user" class="z-20 flex h-[4.25rem] items-center gap-3 px-4 print:hidden sm:px-7" :class="overlay ? 'absolute inset-x-0 top-0' : 'topbar sticky top-0'">
        <button ref="burger" type="button" class="btn-light size-11 p-0 lg:hidden" :aria-label="t('nav.menu')" :aria-expanded="open" aria-controls="site-menu" data-test="menu" @click="open = !open">
          <AppIcon :name="open ? 'close' : 'menu'" />
        </button>
        <div role="search" class="relative hidden min-w-0 max-w-[29rem] flex-1 sm:block">
          <AppIcon name="search" class="pointer-events-none absolute z-10 start-4 top-1/2 size-5 -translate-y-1/2 text-brand-800" />
          <input v-model="query" type="text" enterkeyhint="search" data-test="shell-search" maxlength="80" class="h-11 w-full rounded-xl border-0 bg-surface/80 ps-12 pe-4 text-sm text-slate-900 shadow-sm ring-1 ring-slate-200/70 backdrop-blur placeholder:text-slate-500 focus:ring-2 focus:ring-brand-600 focus:outline-none" :placeholder="isAdmin ? t('shell.searchAdmin') : isParent ? t('shell.searchShort') : auth.user?.role === 'teacher' ? t('shell.searchTeacher') : t('shell.search')" :aria-label="isAdmin ? t('shell.searchAdmin') : isParent ? t('shell.searchShort') : auth.user?.role === 'teacher' ? t('shell.searchTeacher') : t('shell.search')" @keydown.enter.prevent="search" />
        </div>
        <div class="ms-auto flex items-center gap-2.5">
          <LanguageMenu />
          <ThemeSwitcher />
          <RouterLink to="/notifications" class="relative grid size-11 place-items-center rounded-xl bg-surface/80 text-slate-700 shadow-sm ring-1 ring-slate-200/70 backdrop-blur hover:bg-surface" :aria-label="t('nav.notifications')">
            <AppIcon name="bell" class="size-5" />
            <span v-if="unread" class="absolute -end-1.5 -top-1.5 grid min-w-5 place-items-center rounded-full bg-rose-500 px-1 text-[0.7rem] font-bold leading-5 text-white ring-2 ring-white" dir="ltr">{{ unread }}</span>
          </RouterLink>
          <button v-if="card" type="button" data-test="logout" class="grid size-11 place-items-center rounded-xl text-slate-700 hover:bg-surface/70" :aria-label="t('nav.logout')" :title="t('nav.logout')" @click="logout">
            <AppIcon name="logout" class="size-5" />
          </button>
          <RouterLink v-else to="/account" class="flex items-center gap-3 rounded-xl py-1 ps-1 pe-2 hover:bg-surface/60">
            <UserAvatar :name="auth.user.full_name" size="sm" />
            <span class="hidden min-w-0 leading-tight md:block">
              <span class="block max-w-40 truncate text-sm font-bold">{{ auth.user.full_name }}</span>
              <span class="block text-xs text-slate-600">{{ t(`roles.${auth.user.role}`) }}</span>
            </span>
            <AppIcon name="chevron" class="hidden size-4 text-slate-600 md:block" />
          </RouterLink>
        </div>
      </header>
      <header v-else class="z-30 print:hidden" :class="home ? 'absolute inset-x-0 top-0' : 'sticky top-0 border-b border-white/70 bg-[#e4ebff]/90 backdrop-blur'">
        <div class="mx-auto flex max-w-[1672px] flex-wrap items-center gap-x-3 gap-y-1 px-4 py-2.5 sm:px-6 xl:min-h-[72px] xl:flex-nowrap xl:px-6 2xl:px-8 3xl:px-10">
          <RouterLink to="/" class="flex shrink-0 items-center gap-2.5">
            <BrandMark light class="size-12 drop-shadow-[0_4px_8px_rgba(31,79,216,0.35)]" />
            <span class="leading-none">
              <span class="block text-[1.55rem] font-extrabold tracking-tight text-[#0f1f6b]">EduNova</span>
              <span class="mt-0.5 block text-[0.62rem] font-semibold text-[#1b2859]">{{ t('home.tagline') }}</span>
            </span>
          </RouterLink>
          <button ref="burger" type="button" class="btn-light ms-auto size-11 p-0 xl:hidden" :aria-label="t('nav.menu')" :aria-expanded="open" aria-controls="site-menu" data-test="menu" @click="open = !open">
            <AppIcon :name="open ? 'close' : 'menu'" />
          </button>

          <div id="site-menu" class="max-h-[calc(100dvh-5rem)] basis-full flex-col gap-3 overflow-y-auto rounded-2xl bg-white/90 p-3 pb-3 xl:contents xl:max-h-none xl:overflow-visible" :class="open ? 'flex' : 'hidden'">
            <nav :aria-label="t('nav.main')" class="order-1 flex flex-col gap-1 xl:order-none xl:ms-4 xl:flex-1 xl:flex-row xl:items-center xl:gap-0.5 2xl:ms-8 3xl:ms-[6rem] 3xl:gap-1">
              <RouterLink v-for="[to, key, icon] in publicLinks" :key="key" :to="to" class="inline-flex items-center gap-2 whitespace-nowrap rounded-full px-3.5 py-2 text-[0.8rem] font-semibold text-[#0b1b4d] xl:px-2.5 2xl:px-3 3xl:px-3.5 transition hover:bg-white/70" active-class="" :exact-active-class="to === '/' ? 'bg-gradient-to-b! from-[#3b82f6]! to-[#1d4ed8]! text-white! shadow-[0_6px_16px_-4px_rgba(29,78,216,0.7)]' : ''">
                <AppIcon :name="icon" class="size-[1.1rem] text-[#1f4fd8] [.router-link-exact-active_&]:text-white" />{{ t(`nav.${key}`) }}
              </RouterLink>
            </nav>
            <div class="order-2 flex flex-wrap items-center gap-2 xl:order-none xl:shrink-0 xl:flex-nowrap">
              <div class="relative w-full xl:h-9 xl:w-9 2xl:w-[232px] 3xl:w-[268px]">
              <form role="search" class="w-full xl:absolute xl:end-0 xl:top-0 xl:z-10 xl:w-9 xl:transition-[width] xl:focus-within:w-72 2xl:static 2xl:w-full 2xl:focus-within:w-full" @submit.prevent="search">
                <AppIcon name="search" class="pointer-events-none absolute z-10 start-3.5 top-1/2 size-4 -translate-y-1/2 text-[#1f4fd8] xl:start-2.5 2xl:start-3.5" />
                <input v-model="query" type="search" maxlength="80" class="h-9 w-full rounded-full border-0 bg-white/85 ps-10 pe-3 text-xs xl:px-0 xl:focus:ps-10 xl:focus:pe-3 2xl:ps-10 2xl:pe-3 text-slate-900 shadow-sm ring-1 ring-white placeholder:text-slate-500 xl:cursor-pointer xl:placeholder-transparent xl:focus:cursor-text xl:focus:placeholder:text-slate-500 2xl:cursor-text 2xl:placeholder:text-slate-500 focus:ring-2 focus:ring-brand-600 focus:outline-none" :placeholder="t('home.searchPlaceholder')" :aria-label="t('home.searchPlaceholder')" />
              </form>
              </div>
              <LanguageMenu small />
              <template v-if="auth.user">
                <RouterLink to="/dashboard" class="inline-flex h-9 items-center whitespace-nowrap rounded-full bg-gradient-to-b from-[#1b63f5] to-[#0a3fd6] px-5 text-[0.8rem] font-semibold text-white shadow-md transition hover:brightness-110">{{ t('home.mySpace') }}</RouterLink>
              </template>
              <template v-else>
                <RouterLink to="/login" class="inline-flex h-9 items-center whitespace-nowrap rounded-full border border-[#1f4fd8]/50 bg-white/90 px-5 text-[0.8rem] font-semibold text-[#1f4fd8] transition hover:bg-white">{{ t('nav.login') }}</RouterLink>
                <RouterLink to="/register" class="inline-flex h-9 items-center whitespace-nowrap rounded-full bg-gradient-to-b from-[#1b63f5] to-[#0a3fd6] px-5 text-[0.8rem] font-semibold text-white shadow-md transition hover:brightness-110">{{ t('home.signUp') }}</RouterLink>
              </template>
            </div>
          </div>
        </div>
      </header>

      <main id="content" class="mx-auto w-full flex-1" :class="wide ? '' : fluid ? (overlay ? 'px-4 pb-8 sm:px-7' : 'px-4 pb-8 pt-2 sm:px-7') : 'max-w-6xl px-4 py-6 sm:px-8 sm:py-8'">
        <RouterView :key="$route.fullPath" />
      </main>

      <footer v-if="shell" class="px-4 py-3 sm:px-7 print:hidden">
        <ApiStatus />
      </footer>
      <footer v-else class="bg-gradient-to-r from-[#02165f] to-[#00144f] text-white print:hidden">
        <div class="mx-auto flex max-w-[1672px] flex-wrap items-center justify-between gap-x-10 gap-y-3 px-5 py-4 xl:min-h-[73px] xl:px-6">
          <RouterLink to="/" class="flex items-center gap-2.5">
            <BrandMark class="size-11 shrink-0" />
            <span class="leading-none">
              <span class="block text-xl font-extrabold">EduNova</span>
              <span class="mt-0.5 block text-[0.6rem] text-white/80">{{ t('home.tagline') }}</span>
            </span>
          </RouterLink>
          <nav :aria-label="t('footer.links')" class="flex flex-wrap items-center gap-x-5 gap-y-2 text-[0.8rem] text-white/95 xl:me-auto xl:ms-24">
            <RouterLink to="/about" class="hover:underline">{{ t('nav.about') }}</RouterLink>
            <RouterLink to="/help" class="border-s border-white/30 ps-5 hover:underline">{{ t('footer.help') }}</RouterLink>
            <RouterLink to="/contact" class="border-s border-white/30 ps-5 hover:underline">{{ t('footer.contact') }}</RouterLink>
            <RouterLink to="/terms" class="border-s border-white/30 ps-5 hover:underline">{{ t('footer.terms') }}</RouterLink>
            <RouterLink to="/privacy" class="border-s border-white/30 ps-5 hover:underline">{{ t('footer.privacy') }}</RouterLink>
          </nav>
          <p class="text-[0.8rem] text-white/95">{{ t('home.together') }} <span aria-hidden="true" class="text-rose-400">♥</span></p>
        </div>
        <div v-if="!home" class="mx-auto max-w-[1672px] border-t border-white/10 px-5 py-2 [&_p]:text-white/70!">
          <ApiStatus />
        </div>
      </footer>
    </div>
  </div>
</template>
