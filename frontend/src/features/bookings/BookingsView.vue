<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../../api/client'
import type { Booking } from '../../api/types'
import PageHeader from '../../components/PageHeader.vue'
import StateBlock from '../../components/StateBlock.vue'
import { useLoad } from '../../lib/use'
import BookingCard from './BookingCard.vue'
import SessionRequests from './SessionRequests.vue'

const { t } = useI18n()
const { data, error, loading, reload } = useLoad(() => api<Booking[]>('GET', '/bookings'))

type Tab = 'upcoming' | 'past' | 'cancelled'
const tab = ref<Tab>('upcoming')
const tabs: Tab[] = ['upcoming', 'past', 'cancelled']
const kindOf = (booking: Booking): Tab =>
  booking.status === 'cancelled' ? 'cancelled' : new Date(booking.starts_at) > new Date() ? 'upcoming' : 'past'
/** À venir : la plus proche d'abord ; le reste : la plus récente d'abord. */
const groups = computed(() => {
  const all = data.value ?? []
  const pick = (kind: Tab) => all.filter((booking) => kindOf(booking) === kind)
  return {
    upcoming: pick('upcoming').sort((a, b) => a.starts_at.localeCompare(b.starts_at)),
    past: pick('past').sort((a, b) => b.starts_at.localeCompare(a.starts_at)),
    cancelled: pick('cancelled').sort((a, b) => b.starts_at.localeCompare(a.starts_at)),
  }
})
const shown = computed(() => groups.value[tab.value])
</script>

<template>
  <PageHeader :title="t('nav.bookings')" />
  <SessionRequests />
  <StateBlock :loading="loading && !data" :error="error" :empty="!data?.length" :empty-text="t('bookings.empty')">
    <div class="mb-4 flex flex-wrap gap-2" role="group" :aria-label="t('nav.bookings')">
      <button v-for="item in tabs" :key="item" type="button" class="btn-light" :aria-pressed="tab === item" :class="tab === item ? 'border-brand-600 bg-brand-50 text-brand-800' : ''" @click="tab = item">
        {{ t(`bookings.tab.${item}`) }} <span class="muted" dir="ltr">({{ groups[item].length }})</span>
      </button>
    </div>
    <p v-if="!shown.length" class="card text-center text-slate-600">{{ t('bookings.emptyTab') }}</p>
    <ul v-else class="flex flex-col gap-3">
      <BookingCard v-for="booking in shown" :key="booking.id" :booking="booking" @changed="reload" />
    </ul>
  </StateBlock>
</template>
