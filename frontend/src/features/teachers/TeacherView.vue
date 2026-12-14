<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRoute } from 'vue-router'
import { api } from '../../api/client'
import type { Slot, Teacher, User } from '../../api/types'
import ErrorMessage from '../../components/ErrorMessage.vue'
import StateBlock from '../../components/StateBlock.vue'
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
      <img v-if="data.teacher.photo_url" :src="data.teacher.photo_url" :alt="data.teacher.full_name" class="mb-3 h-32 w-32 rounded-full object-cover" />
      <h1 class="text-2xl font-bold">{{ data.teacher.full_name }}</h1>
      <p class="text-lg text-slate-600">{{ data.teacher.headline }}</p>
      <p class="mt-2 font-medium">{{ price(data.teacher.price_millimes) }} {{ t('teachers.perHour') }}</p>
      <ul class="mt-3 text-sm text-slate-600">
        <li>{{ data.teacher.subjects.map((s) => label('subjects', s)).join(' · ') }}</li>
        <li>{{ data.teacher.levels.map((l) => label('levels', l)).join(' · ') }}</li>
        <li>{{ data.teacher.languages.map((l) => t(`languages.${l}`)).join(' · ') }}</li>
        <li>
          {{ t(`teachers.${data.teacher.mode}`) }}
          <span v-if="data.teacher.governorate"> · {{ label('governorates', data.teacher.governorate) }}</span>
        </li>
        <li>{{ t('teachers.experience', { years: data.teacher.experience_years }) }}</li>
      </ul>
      <section v-if="data.teacher.bio" class="mt-6">
        <h2 class="font-semibold">{{ t('teachers.about') }}</h2>
        <p class="whitespace-pre-line">{{ data.teacher.bio }}</p>
      </section>
      <section v-if="data.teacher.diplomas" class="mt-4">
        <h2 class="font-semibold">{{ t('teachers.diplomas') }}</h2>
        <p class="whitespace-pre-line">{{ data.teacher.diplomas }}</p>
      </section>
      <a v-if="data.teacher.video_url" :href="data.teacher.video_url" rel="noopener noreferrer" target="_blank" class="mt-3 inline-block text-brand-700 underline">
        {{ t('teachers.video') }}
      </a>

      <section class="mt-8">
        <h2 class="mb-3 text-xl font-semibold">{{ t('teachers.availability') }}</h2>
        <p v-if="!auth.user" class="mb-3">
          <RouterLink :to="`/login?next=/teachers/${id}`" class="text-brand-700 underline">{{ t('teachers.loginToBook') }}</RouterLink>
        </p>
        <p v-if="minor" class="mb-3 rounded-lg bg-brand-50 p-3">{{ t('teachers.askParent') }}</p>
        <template v-if="isParent">
          <label v-if="data.children.length" class="field mb-3 max-w-xs">
            {{ t('teachers.bookFor') }}
            <select v-model="childId" class="input">
              <option v-for="child in data.children" :key="child.id" :value="child.id">{{ child.full_name }}</option>
            </select>
          </label>
          <RouterLink v-else to="/children" class="mb-3 block text-brand-700 underline">{{ t('teachers.addChildFirst') }}</RouterLink>
        </template>
        <p v-if="booked" role="status" class="mb-3 rounded-lg bg-emerald-50 p-3">{{ t('teachers.booked') }}</p>
        <ErrorMessage :code="action.error.value" class="mb-3" />
        <p v-if="!data.slots.length" class="card text-slate-500">{{ t('teachers.noSlots') }}</p>
        <ul class="flex flex-col gap-2">
          <li v-for="slot in data.slots" :key="slot.id" class="card flex flex-wrap items-center justify-between gap-2">
            <span>{{ date(slot.starts_at) }} · {{ t(`teachers.${slot.mode}`) }} · {{ t('teachers.places', { count: slot.remaining }) }}</span>
            <button v-if="canBook" data-test="book" class="btn" :disabled="!slot.remaining || action.busy.value" @click="book(slot)">
              {{ t('teachers.book') }}
            </button>
          </li>
        </ul>
      </section>

      <section class="mt-8">
        <h2 class="mb-3 text-xl font-semibold">{{ t('teachers.reviews') }}</h2>
        <p v-if="!data.reviews.length" class="text-slate-500">{{ t('teachers.noReviews') }}</p>
        <ul class="flex flex-col gap-2">
          <li v-for="(review, index) in data.reviews" :key="index" class="card">
            ★ {{ review.rating }}/5
            <p class="whitespace-pre-line">{{ review.comment }}</p>
          </li>
        </ul>
      </section>
    </template>
  </StateBlock>
</template>
