<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { AdminDashboard } from '../../api/types'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useFormat, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import StatCard from './StatCard.vue'

const { t } = useI18n()
const auth = useAuthStore()
const { date } = useFormat()
const stats = useLoad(() => api<AdminDashboard>('GET', '/dashboard/admin'))
const firstName = computed(() => auth.user?.full_name.split(/\s+/)[0] ?? '')
const total = computed(() => Object.values(stats.data.value?.users ?? {}).reduce((sum, n) => sum + n, 0))
</script>

<template>
  <PageHeader :title="t('dashboard.hello', { name: firstName })" :subtitle="t('dashboard.admin.intro')" />

  <StateBlock :loading="stats.loading.value && !stats.data.value" :error="stats.error.value">
    <template v-if="stats.data.value">
      <section aria-labelledby="attention-title" class="mb-8">
        <h2 id="attention-title" class="mb-3 text-xl font-bold">{{ t('dashboard.admin.attention') }}</h2>
        <ul class="grid grid-cols-2 gap-3 lg:grid-cols-4">
          <StatCard icon="teacher" :value="stats.data.value.profiles_pending" :label="t('dashboard.admin.profiles')" to="/admin/profiles" :alert="stats.data.value.profiles_pending > 0" />
          <StatCard icon="shield" :value="stats.data.value.open_reports" :label="t('dashboard.admin.reports')" to="/admin/reports" :alert="stats.data.value.open_reports > 0" />
          <StatCard icon="lock" :value="stats.data.value.courses_blocked" :label="t('dashboard.admin.blocked')" to="/admin/reports" />
          <StatCard icon="user" :value="stats.data.value.users_suspended" :label="t('dashboard.admin.suspended')" to="/admin/users" />
        </ul>
      </section>

      <section aria-labelledby="platform-title" class="mb-8">
        <h2 id="platform-title" class="mb-3 text-xl font-bold">{{ t('dashboard.admin.platform') }}</h2>
        <ul class="grid grid-cols-2 gap-3 lg:grid-cols-4">
          <StatCard icon="user" :value="total" :label="t('dashboard.admin.users')" to="/admin/users" />
          <StatCard icon="family" :value="stats.data.value.users.student ?? 0" :label="t('roles.student')" />
          <StatCard icon="teacher" :value="stats.data.value.users.teacher ?? 0" :label="t('roles.teacher')" />
          <StatCard icon="family" :value="stats.data.value.users.parent ?? 0" :label="t('roles.parent')" />
          <StatCard icon="book" :value="stats.data.value.courses_published" :label="t('dashboard.admin.published')" />
          <StatCard icon="pen" :value="stats.data.value.courses_draft" :label="t('dashboard.admin.drafts')" />
          <StatCard icon="check" :value="stats.data.value.enrollments" :label="t('dashboard.admin.enrollments')" />
          <StatCard icon="exam" :value="stats.data.value.quizzes_taken" :label="t('dashboard.admin.quizzes')" />
          <StatCard icon="calendar" :value="stats.data.value.bookings_upcoming" :label="t('dashboard.admin.bookings')" />
          <StatCard icon="clock" :value="stats.data.value.bookings_pending" :label="t('dashboard.admin.bookingsPending')" />
          <StatCard icon="star" :value="stats.data.value.users_new_week" :label="t('dashboard.admin.newWeek')" />
          <StatCard icon="book" :value="stats.data.value.lessons" :label="t('dashboard.admin.lessons')" />
        </ul>
      </section>

      <section aria-labelledby="recent-title">
        <div class="mb-3 flex items-center justify-between gap-2">
          <h2 id="recent-title" class="text-xl font-bold">{{ t('dashboard.admin.recent') }}</h2>
          <RouterLink to="/admin/users" class="text-sm font-semibold text-brand-700 hover:underline">{{ t('dashboard.seeAll') }}</RouterLink>
        </div>
        <ul class="flex flex-col gap-2">
          <li v-for="user in stats.data.value.recent_users" :key="user.id" class="card flex flex-wrap items-center justify-between gap-2 p-4">
            <span class="font-semibold" dir="auto">{{ user.full_name }}</span>
            <span class="flex items-center gap-3">
              <span class="pill pill-neutral">{{ t(`roles.${user.role}`) }}</span>
              <span class="muted">{{ date(user.created_at) }}</span>
            </span>
          </li>
        </ul>
      </section>
    </template>
  </StateBlock>
</template>
