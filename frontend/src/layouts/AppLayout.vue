<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, RouterView, useRouter } from 'vue-router'
import type { Role } from '../api/types'
import LanguageSwitcher from '../components/LanguageSwitcher.vue'
import { LEVEL_CODES } from '../features/levels/levels'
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
    <header class="border-b border-slate-200 bg-white sm:sticky sm:top-0 sm:z-20 print:hidden">
      <div class="mx-auto flex max-w-6xl flex-wrap items-center gap-3 px-4 py-3">
        <RouterLink to="/" class="flex items-center gap-2 text-xl font-extrabold text-brand-700">
          <span aria-hidden="true" class="grid size-9 place-items-center rounded-xl bg-brand-600 text-white">E</span>
          EduNova
        </RouterLink>
        <p v-if="auth.user" class="text-sm text-slate-500">
          {{ auth.user.full_name }} · {{ t(`roles.${auth.user.role}`) }}
        </p>
        <div class="ms-auto flex flex-wrap items-center gap-2">
          <LanguageSwitcher />
          <template v-if="!auth.user">
            <RouterLink to="/login" class="btn-light">{{ t('nav.login') }}</RouterLink>
            <RouterLink to="/register" class="rounded-lg bg-brand-600 px-3 py-1.5 text-sm font-semibold text-white hover:bg-brand-700">{{ t('nav.register') }}</RouterLink>
          </template>
          <button v-else type="button" data-test="logout" class="btn-light" @click="logout">{{ t('nav.logout') }}</button>
        </div>
      </div>
      <nav :aria-label="t('nav.main')" class="mx-auto flex max-w-6xl flex-wrap gap-1 px-3 pb-2">
        <RouterLink
          v-for="[to, key] in links"
          :key="to"
          :to="to!"
          class="rounded-lg px-3 py-1.5 text-sm font-medium text-slate-600 hover:bg-slate-100"
          active-class="bg-brand-50 text-brand-700"
        >
          {{ t(`nav.${key}`) }}
        </RouterLink>
      </nav>
    </header>
    <main id="content" class="mx-auto w-full max-w-6xl flex-1 px-4 py-8">
      <RouterView :key="$route.fullPath" />
    </main>
    <footer class="border-t border-slate-200 bg-slate-50 print:hidden">
      <div class="mx-auto grid max-w-6xl gap-8 px-4 py-10 sm:grid-cols-3">
        <div>
          <p class="text-lg font-extrabold text-brand-700">EduNova</p>
          <p class="mt-2 text-sm text-slate-600">{{ t('footer.about') }}</p>
        </div>
        <div>
          <p class="text-sm font-bold">{{ t('home.levelsTitle') }}</p>
          <ul class="mt-3 flex flex-wrap gap-2 text-sm">
            <li v-for="code in LEVEL_CODES" :key="code">
              <RouterLink :to="`/levels/${code}`" class="inline-block rounded-full border border-slate-200 bg-white px-3 py-1 hover:border-brand-600">{{ t(`badge.${code}`) }}</RouterLink>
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
