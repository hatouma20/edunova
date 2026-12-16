<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRoute } from 'vue-router'
import { api } from '../../api/client'
import type { Slot, Teacher, User } from '../../api/types'
import AppIcon from '../../components/AppIcon.vue'
import ErrorMessage from '../../components/ErrorMessage.vue'
import StateBlock from '../../components/StateBlock.vue'
import UserAvatar from '../../components/UserAvatar.vue'
import { subjectStyle } from '../../lib/subjects'
import { useAction, useFormat, useLoad } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import { useCatalog } from '../../stores/catalog'

const { t } = useI18n()
const auth = useAuthStore()
const { label } = useCatalog()
const { price, date } = useFormat()
const id = String(useRoute().params.id)
const childId = ref('')
const booked = ref(false)
const asked = ref(false)
const request = reactive({ subject: '', message: '' })

const isParent = computed(() => auth.user?.role === 'parent')
const minor = computed(() => auth.user?.role === 'student' && auth.user.is_minor)
const canBook = computed(() => (isParent.value && childId.value) || (auth.user?.role === 'student' && !minor.value))

const { data, error, loading, reload } = useLoad(async () => {
  const [teacher, slots, reviews, children] = await Promise.all([
    api<Teacher>('GET', `/teachers/${id}`),
    api<Slot[]>('GET', `/teachers/${id}/slots`),
    api<{ rating: number; comment: string }[]>('GET', `/teachers/${id}/reviews`),
    isParent.value ? api<User[]>('GET', '/family/children') : [],
  ])
  childId.value ||= children[0]?.id ?? ''
  return { teacher, slots, reviews, children }
})

const action = useAction()

/** Pas de créneau qui convient : la famille écrit à l'enseignant, qui ouvrira un créneau s'il accepte. */
async function ask() {
  asked.value = false
  const body = {
    teacher_id: id,
    student_id: isParent.value ? childId.value : null,
    subject: request.subject || data.value!.teacher.subjects[0],
    message: request.message,
  }
  if (await action.run(() => api('POST', '/session-requests', body))) {
    asked.value = true
    request.message = ''
  }
}

async function book(slot: Slot) {
  booked.value = false
  const body = { slot_id: slot.id, student_id: isParent.value ? childId.value : null }
  if (await action.run(() => api('POST', '/bookings', body))) {
    booked.value = true
    await reload()
  }
}
</script>

<template>
  <StateBlock :loading="loading && !data" :error="error">
    <template v-if="data">
      <header class="card flex flex-col gap-5 p-5 sm:flex-row sm:items-center sm:p-8">
        <UserAvatar :name="data.teacher.full_name" :src="data.teacher.photo_url" :alt="data.teacher.full_name" size="lg" />
        <div class="min-w-0 flex-1">
          <h1 class="text-2xl font-extrabold sm:text-3xl">{{ data.teacher.full_name }}</h1>
          <p class="mt-1 text-lg text-slate-600">{{ data.teacher.headline }}</p>
          <p class="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-slate-600">
            <span v-if="data.reviews.length"><span class="text-amber-500" aria-hidden="true">★</span> {{ data.teacher.rating }} ({{ data.teacher.review_count }})</span>
            <span>{{ t('teachers.experience', { years: data.teacher.experience_years }) }}</span>
            <span>
              {{ t(`teachers.${data.teacher.mode}`) }}
              <template v-if="data.teacher.governorate"> · {{ label('governorates', data.teacher.governorate) }}</template>
            </span>
          </p>
          <div class="mt-3 flex flex-wrap gap-1.5">
            <span v-for="subject in data.teacher.subjects" :key="subject" class="pill" :class="subjectStyle(subject).tint">
              <AppIcon :name="subjectStyle(subject).icon" class="size-3.5" />{{ label('subjects', subject) }}
            </span>
            <span v-for="level in data.teacher.levels" :key="level" class="pill pill-neutral">{{ label('levels', level) }}</span>
            <span v-for="language in data.teacher.languages" :key="language" class="pill pill-neutral">{{ t(`languages.${language}`) }}</span>
          </div>
        </div>
        <p class="shrink-0 rounded-2xl bg-brand-50 px-5 py-3 text-center sm:text-end">
          <span class="block text-2xl font-extrabold text-brand-800">{{ price(data.teacher.price_millimes) }}</span>
          <span class="text-sm text-slate-600">{{ t('teachers.perHour') }}</span>
        </p>
      </header>

      <div class="mt-8 grid gap-8 lg:grid-cols-[3fr_2fr]">
        <div class="flex flex-col gap-8">
          <section v-if="data.teacher.bio || data.teacher.diplomas || data.teacher.video_url" class="card flex flex-col gap-5">
            <div v-if="data.teacher.bio">
              <h2 class="mb-2 text-xl font-bold">{{ t('teachers.about') }}</h2>
              <p class="whitespace-pre-line leading-relaxed text-slate-700">{{ data.teacher.bio }}</p>
            </div>
            <div v-if="data.teacher.diplomas">
              <h2 class="mb-2 text-xl font-bold">{{ t('teachers.diplomas') }}</h2>
              <p class="whitespace-pre-line leading-relaxed text-slate-700">{{ data.teacher.diplomas }}</p>
            </div>
            <a v-if="data.teacher.video_url" :href="data.teacher.video_url" rel="noopener noreferrer" target="_blank" class="btn-light self-start">
              <AppIcon name="play" class="size-4" />{{ t('teachers.video') }}
            </a>
          </section>

          <section>
            <h2 class="mb-3 text-xl font-bold">{{ t('teachers.reviews') }}</h2>
            <p v-if="!data.reviews.length" class="card text-slate-600">{{ t('teachers.noReviews') }}</p>
            <ul class="flex flex-col gap-3">
              <li v-for="(review, index) in data.reviews" :key="index" class="card">
                <p class="font-bold"><span class="text-amber-500" aria-hidden="true">★</span> {{ review.rating }}/5</p>
                <p class="mt-1 whitespace-pre-line text-slate-700">{{ review.comment }}</p>
              </li>
            </ul>
          </section>
        </div>

        <section class="lg:sticky lg:top-32 lg:self-start">
          <h2 class="mb-3 text-xl font-bold">{{ t('teachers.availability') }}</h2>
          <p v-if="!auth.user" class="mb-3">
            <RouterLink :to="`/login?next=/teachers/${id}`" class="btn">{{ t('teachers.loginToBook') }}</RouterLink>
          </p>
          <p v-if="minor" class="mb-3 rounded-xl border border-brand-200 bg-brand-50 p-4 text-brand-900">{{ t('teachers.askParent') }}</p>
          <template v-if="isParent">
            <label v-if="data.children.length" class="field mb-3">
              {{ t('teachers.bookFor') }}
              <select v-model="childId" class="input">
                <option v-for="child in data.children" :key="child.id" :value="child.id">{{ child.full_name }}</option>
              </select>
            </label>
            <RouterLink v-else to="/children" class="mb-3 block font-semibold text-brand-700 underline">{{ t('teachers.addChildFirst') }}</RouterLink>
          </template>
          <p v-if="booked" role="status" class="mb-3 rounded-xl bg-emerald-50 p-3 font-medium text-emerald-900">{{ t('teachers.booked') }}</p>
          <ErrorMessage :code="action.error.value" class="mb-3" />
          <p v-if="!data.slots.length" class="card text-slate-600">{{ t('teachers.noSlots') }}</p>
          <ul class="flex flex-col gap-3">
            <li v-for="slot in data.slots" :key="slot.id" class="card flex flex-wrap items-center justify-between gap-3 p-4">
              <div class="flex items-start gap-3">
                <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-sky-100 text-sky-800"><AppIcon name="calendar" class="size-5" /></span>
                <div>
                  <p class="font-semibold">{{ date(slot.starts_at) }}</p>
                  <p class="muted">{{ t(`teachers.${slot.mode}`) }} · {{ t('teachers.places', { count: slot.remaining }) }}</p>
                </div>
              </div>
              <button v-if="canBook" data-test="book" class="btn" :disabled="!slot.remaining || action.busy.value" @click="book(slot)">
                {{ t('teachers.book') }}
              </button>
            </li>
          </ul>
          <form v-if="canBook" class="card mt-5 flex flex-col gap-3" data-test="request-form" @submit.prevent="ask">
            <h3 class="font-bold">{{ t('teachers.requestTitle') }}</h3>
            <p class="muted">{{ t('teachers.requestHint') }}</p>
            <label v-if="data.teacher.subjects.length > 1" class="field">
              {{ t('teachers.requestSubject') }}
              <select v-model="request.subject" class="input">
                <option v-for="subject in data.teacher.subjects" :key="subject" :value="subject">{{ label('subjects', subject) }}</option>
              </select>
            </label>
            <label class="field">
              {{ t('teachers.requestMessage') }}
              <textarea v-model="request.message" class="input" rows="3" maxlength="500" dir="auto" />
            </label>
            <button class="btn w-fit" :disabled="action.busy.value">{{ t('teachers.requestSend') }}</button>
            <p v-if="asked" role="status" class="rounded-xl bg-emerald-50 p-3 font-medium text-emerald-900">{{ t('teachers.requestSent') }}</p>
          </form>
        </section>
      </div>
    </template>
  </StateBlock>
</template>
