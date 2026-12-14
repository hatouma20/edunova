<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, RouterView, useRouter } from 'vue-router'
import type { Role } from '../api/types'
import LanguageSwitcher from '../components/LanguageSwitcher.vue'
import ApiStatus from '../features/system/ApiStatus.vue'
import { useAuthStore } from '../stores/auth'

const { t } = useI18n()
const auth = useAuthStore()
const router = useRouter()

const common = [
  ['/notifications', 'notifications'],
  ['/account', 'account'],
]
const admin = [
  ['/admin/profiles', 'reviewProfiles'],
  ['/admin/users', 'users'],
  ['/admin/reports', 'reports'],
  ...common,
]
const menus: Record<Role, string[][]> = {
  teacher: [['/teacher/profile', 'profile'], ['/teacher/courses', 'teacherCourses'], ['/teacher/slots', 'slots'], ['/bookings', 'bookings'], ...common],
  student: [['/courses', 'courses'], ['/my/assessments', 'assessments'], ['/my/courses', 'myCourses'], ['/games', 'games'], ['/teachers', 'teachers'], ['/bookings', 'bookings'], ...common],
  parent: [['/courses', 'courses'], ['/my/assessments', 'assessments'], ['/my/courses', 'myCourses'], ['/games', 'games'], ['/teachers', 'teachers'], ['/children', 'children'], ['/bookings', 'bookings'], ...common],
  admin,
  super_admin: admin,
}
const links = computed(() =>
  auth.user
    ? menus[auth.user.role]
    : [
        ['/courses', 'courses'],
        ['/teachers', 'teachers'],
        ['/login', 'login'],
        ['/register', 'register'],
      ],
)

async function logout() {
  await auth.logout()
  router.push('/')
}
</script>

<template>
  <div class="flex min-h-screen flex-col bg-white text-slate-900">
    <a href="#content" class="sr-only focus:not-sr-only focus:p-2">{{ t('nav.skip') }}</a>
    <header class="border-b border-slate-200 print:hidden">
      <div class="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-4 py-3">
        <RouterLink to="/" class="text-lg font-bold text-brand-700">EduNova</RouterLink>
        <p v-if="auth.user" class="text-sm text-slate-500">
          {{ auth.user.full_name }} · {{ t(`roles.${auth.user.role}`) }}
        </p>
        <LanguageSwitcher />
      </div>
      <nav :aria-label="t('nav.main')" class="mx-auto flex max-w-5xl flex-wrap gap-1 px-3 pb-2">
        <RouterLink
          v-for="[to, key] in links"
          :key="to"
          :to="to!"
          class="rounded-lg px-3 py-1.5 text-sm font-medium text-slate-600 hover:bg-slate-100"
          active-class="bg-brand-50 text-brand-700"
        >
          {{ t(`nav.${key}`) }}
        </RouterLink>
        <button v-if="auth.user" type="button" data-test="logout" class="btn-light ms-auto" @click="logout">
          {{ t('nav.logout') }}
        </button>
      </nav>
    </header>
    <main id="content" class="mx-auto w-full max-w-5xl flex-1 px-4 py-8">
      <RouterView :key="$route.fullPath" />
    </main>
    <footer class="border-t border-slate-200 print:hidden">
      <div class="mx-auto max-w-5xl px-4 py-3">
        <ApiStatus />
      </div>
    </footer>
  </div>
</template>
