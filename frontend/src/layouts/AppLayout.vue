<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import { api } from '../api/client'
import type { Role } from '../api/types'
import AppIcon from '../components/AppIcon.vue'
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
  ['/admin/profiles', 'reviewProfiles'],
  ['/admin/users', 'users'],
  ['/admin/reports', 'reports'],
  ['/admin/audit', 'audit'],
  ...common,
]
const menus: Record<Role, string[][]> = {
  teacher: [['/dashboard', 'dashboard'], ['/teacher/profile', 'profile'], ['/teacher/courses', 'teacherCourses'], ['/teacher/slots', 'slots'], ['/bookings', 'bookings'], ...common],
  student: [['/dashboard', 'dashboard'], ['/courses', 'courses'], ['/my/assessments', 'assessments'], ['/my/courses', 'myCourses'], ['/games', 'games'], ['/teachers', 'teachers'], ['/bookings', 'bookings'], ...common],
  parent: [['/dashboard', 'dashboard'], ['/courses', 'courses'], ['/my/assessments', 'assessments'], ['/my/courses', 'myCourses'], ['/games', 'games'], ['/teachers', 'teachers'], ['/children', 'children'], ['/bookings', 'bookings'], ...common],
  admin,
  super_admin: admin,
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
  <div class="flex min-h-screen flex-col bg-slate-50 text-slate-900" @keydown.esc="closeWithEscape">
    <a href="#content" class="sr-only focus:not-sr-only focus:p-2">{{ t('nav.skip') }}</a>
    <header class="sticky top-0 z-30 border-b border-slate-200 bg-surface lg:bg-surface/95 lg:backdrop-blur print:hidden">
      <div class="mx-auto flex max-w-6xl flex-wrap items-center gap-x-3 gap-y-1 px-4 py-2.5">
        <RouterLink to="/" class="flex items-center gap-2 text-xl font-extrabold text-brand-700 lg:order-1">
          <span aria-hidden="true" class="grid size-9 place-items-center rounded-xl bg-brand-600 text-white">E</span>
          EduNova
        </RouterLink>
        <button
          ref="burger"
          type="button"
          class="btn-light ms-auto size-11 p-0 lg:hidden"
          :aria-label="t('nav.menu')"
          :aria-expanded="open"
          aria-controls="site-menu"
          data-test="menu"
          @click="open = !open"
        >
          <AppIcon :name="open ? 'close' : 'menu'" />
        </button>

        <div id="site-menu" class="max-h-[calc(100dvh-5rem)] basis-full flex-col gap-3 overflow-y-auto pb-3 pt-2 lg:contents lg:max-h-none lg:overflow-visible" :class="open ? 'flex' : 'hidden'">
          <div class="order-2 flex flex-wrap items-center gap-3 lg:order-2 lg:ms-auto">
            <div v-if="auth.user" class="flex min-w-0 items-center gap-2 text-sm text-slate-600 lg:me-2">
              <UserAvatar :name="auth.user.full_name" size="sm" />
              <p class="min-w-0 truncate">
                <span class="font-semibold text-slate-900">{{ auth.user.full_name }}</span>
                · {{ t(`roles.${auth.user.role}`) }}
              </p>
            </div>
            <LanguageSwitcher />
            <ThemeSwitcher />
            <template v-if="!auth.user">
              <RouterLink to="/login" class="btn-light">{{ t('nav.login') }}</RouterLink>
              <RouterLink to="/register" class="btn min-h-10 px-4 py-1.5 text-sm">{{ t('nav.register') }}</RouterLink>
            </template>
            <button v-else type="button" data-test="logout" class="btn-light" @click="logout">{{ t('nav.logout') }}</button>
          </div>
          <nav :aria-label="t('nav.main')" class="order-1 flex flex-col gap-1 lg:order-3 lg:basis-full lg:flex-row lg:flex-wrap">
            <RouterLink
              v-for="[to, key] in links"
              :key="to"
              :to="to!"
              class="rounded-xl px-3 py-2.5 text-sm font-semibold text-slate-600 transition hover:bg-slate-100 hover:text-slate-900 lg:py-1.5"
              active-class="bg-brand-50! text-brand-700!"
            >
              {{ t(`nav.${key}`) }}
              <span v-if="key === 'notifications' && unread" class="ms-1 rounded-full bg-rose-600 px-1.5 py-0.5 text-xs font-bold text-white" dir="ltr" :aria-label="t('nav.unread', { count: unread })">{{ unread }}</span>
            </RouterLink>
          </nav>
        </div>
      </div>
    </header>
    <main id="content" class="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:py-10">
      <RouterView :key="$route.fullPath" />
    </main>
    <footer class="border-t border-slate-200 bg-surface print:hidden">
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
</template>
