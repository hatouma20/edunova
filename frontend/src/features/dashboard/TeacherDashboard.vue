<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { api } from '../../api/client'
import type { TeacherDashboard } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useFormat, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import StatCard from './StatCard.vue'

const { t } = useI18n()
const auth = useAuthStore()
const { date, price } = useFormat()
const stats = useLoad(() => api<TeacherDashboard>('GET', '/dashboard/teacher'))
const firstName = computed(() => auth.user?.full_name.split(/\s+/)[0] ?? '')
/** Tant que le profil n'est pas validé, aucun cours ne peut être publié. */
const profileNotice = computed(() => {
  const status = stats.data.value?.profile_status
  return status === 'approved' ? '' : status ?? 'missing'
})
</script>

<template>
  <PageHeader :title="t('dashboard.hello', { name: firstName })" :subtitle="t('dashboard.teacher.intro')">
    <RouterLink to="/teacher/courses" class="btn">{{ t('dashboard.teacher.newCourse') }}</RouterLink>
    <RouterLink to="/teacher/slots" class="btn-light">{{ t('nav.slots') }}</RouterLink>
  </PageHeader>

  <StateBlock :loading="stats.loading.value && !stats.data.value" :error="stats.error.value">
    <template v-if="stats.data.value">
      <div v-if="profileNotice" class="card mb-6 flex flex-col items-start gap-3 border-amber-300 bg-amber-50" role="status">
        <p class="font-semibold text-amber-900">{{ t(`dashboard.teacher.profile.${profileNotice}`) }}</p>
        <RouterLink to="/teacher/profile" class="btn-light">{{ t('dashboard.teacher.profile.open') }}</RouterLink>
      </div>

      <ul class="mb-8 grid grid-cols-2 gap-3 lg:grid-cols-4">
        <StatCard icon="exam" :value="stats.data.value.copies_to_grade" :label="t('dashboard.teacher.toGrade')" :to="stats.data.value.grading[0] ? `/teacher/assessments/${stats.data.value.grading[0].assessment_id}` : '/teacher/courses'" :alert="stats.data.value.copies_to_grade > 0" />
        <StatCard icon="calendar" :value="stats.data.value.pending_bookings" :label="t('dashboard.teacher.pendingBookings')" to="/bookings" :alert="stats.data.value.pending_bookings > 0" />
        <StatCard icon="shield" :value="stats.data.value.open_reports" :label="t('dashboard.teacher.openReports')" :alert="stats.data.value.open_reports > 0" />
        <StatCard icon="star" :value="stats.data.value.rating === null ? '–' : `${stats.data.value.rating} / 5`" :label="t('dashboard.teacher.rating', { count: stats.data.value.reviews })" />
        <StatCard icon="book" :value="stats.data.value.courses_published" :label="t('dashboard.teacher.published')" to="/teacher/courses" />
        <StatCard icon="pen" :value="stats.data.value.courses_draft" :label="t('dashboard.teacher.drafts')" to="/teacher/courses" />
        <StatCard icon="family" :value="stats.data.value.students" :label="t('dashboard.teacher.students')" />
        <StatCard icon="check" :value="stats.data.value.assessments_open" :label="t('dashboard.teacher.assessmentsOpen')" />
        <StatCard icon="calendar" :value="stats.data.value.sessions_month" :label="t('dashboard.teacher.sessionsMonth')" to="/bookings" />
        <StatCard icon="coins" :value="price(stats.data.value.income_month_millimes)" :label="t('dashboard.teacher.incomeMonth')" />
      </ul>

      <section v-if="stats.data.value.grading.length" aria-labelledby="grading-title" class="mb-8">
        <h2 id="grading-title" class="mb-3 text-xl font-bold">{{ t('dashboard.teacher.grading') }}</h2>
        <ul class="flex flex-col gap-3">
          <li v-for="line in stats.data.value.grading" :key="line.assessment_id" class="card card-link flex flex-wrap items-center justify-between gap-3 border-amber-300 p-4">
            <div class="min-w-0">
              <RouterLink :to="`/teacher/assessments/${line.assessment_id}`" class="font-bold text-slate-900 hover:text-brand-700 hover:underline" dir="auto">{{ line.title }}</RouterLink>
              <p class="muted" dir="auto">{{ line.course_title }}</p>
            </div>
            <span class="pill pill-warn">{{ t('dashboard.teacher.copies', { count: line.copies }) }}</span>
          </li>
        </ul>
      </section>

      <div class="grid gap-8 lg:grid-cols-[3fr_2fr]">
        <section aria-labelledby="mycourses-title">
          <div class="mb-3 flex items-center justify-between gap-2">
            <h2 id="mycourses-title" class="text-xl font-bold">{{ t('dashboard.teacher.myCourses') }}</h2>
            <RouterLink to="/teacher/courses" class="text-sm font-semibold text-brand-700 hover:underline">{{ t('dashboard.seeAll') }}</RouterLink>
          </div>
          <div v-if="!stats.data.value.top_courses.length" class="card flex flex-col items-start gap-3">
            <p class="text-slate-600">{{ t('dashboard.teacher.noCourses') }}</p>
            <RouterLink to="/teacher/library" class="btn-light">{{ t('dashboard.teacher.library') }}</RouterLink>
          </div>
          <ul v-else class="flex flex-col gap-3">
            <li v-for="course in stats.data.value.top_courses" :key="course.id" class="card card-link flex flex-wrap items-center justify-between gap-3 p-4">
              <div class="min-w-0">
                <RouterLink :to="`/teacher/courses/${course.id}`" class="font-bold text-slate-900 hover:text-brand-700 hover:underline" dir="auto">{{ course.title }}</RouterLink>
                <p class="muted">{{ t('dashboard.teacher.courseLine', { students: course.students, lessons: course.lessons }) }}</p>
              </div>
              <span class="pill" :class="course.blocked ? 'pill-warn' : course.status === 'published' ? 'pill-success' : 'pill-neutral'">
                {{ t(course.blocked ? 'dashboard.teacher.blocked' : course.status === 'published' ? 'dashboard.teacher.live' : 'dashboard.teacher.draft') }}
              </span>
            </li>
          </ul>
        </section>

        <section aria-labelledby="sessions-title">
          <div class="mb-3 flex items-center justify-between gap-2">
            <h2 id="sessions-title" class="text-xl font-bold">{{ t('dashboard.teacher.sessions') }}</h2>
            <RouterLink to="/bookings" class="text-sm font-semibold text-brand-700 hover:underline">{{ t('dashboard.seeAll') }}</RouterLink>
          </div>
          <p v-if="!stats.data.value.next_sessions.length" class="card text-slate-600">{{ t('dashboard.noSession') }}</p>
          <ul v-else class="flex flex-col gap-3">
            <li v-for="booking in stats.data.value.next_sessions" :key="booking.id" class="card flex items-start gap-3 p-4">
              <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-sky-100 text-sky-800"><AppIcon name="calendar" class="size-5" /></span>
              <div>
                <p class="font-semibold" dir="auto">{{ booking.student_name }}</p>
                <p class="muted">{{ date(booking.starts_at) }}</p>
                <span class="pill mt-2" :class="booking.status === 'confirmed' ? 'pill-success' : 'pill-warn'">{{ t(`bookings.${booking.status}`) }}</span>
              </div>
            </li>
          </ul>
        </section>
      </div>
    </template>
  </StateBlock>
</template>
