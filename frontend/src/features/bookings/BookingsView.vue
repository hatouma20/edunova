<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import type { Booking } from '../../api/types'
import StateBlock from '../../components/StateBlock.vue'
import { useLoad } from '../../lib/use'
import BookingCard from './BookingCard.vue'

const { t } = useI18n()
const { data, error, loading, reload } = useLoad(() => api<Booking[]>('GET', '/bookings'))
</script>

<template>
  <h1 class="title">{{ t('nav.bookings') }}</h1>
  <StateBlock :loading="loading && !data" :error="error" :empty="!data?.length" :empty-text="t('bookings.empty')">
    <ul class="flex flex-col gap-3">
      <BookingCard v-for="booking in data" :key="booking.id" :booking="booking" @changed="reload" />
    </ul>
  </StateBlock>
</template>
