<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import ErrorMessage from '../../components/ErrorMessage.vue'
import { useAction } from '../../lib/use'
import { useAuthStore } from '../../stores/auth'
import { useCatalog } from '../../stores/catalog'

/** Un élève qui n'a pas encore choisi sa classe la choisit ici ; la bibliothèque s'adapte ensuite. */
const { t } = useI18n()
const auth = useAuthStore()
const { store, text } = useCatalog()
const choice = ref(auth.user?.level ?? '')
const action = useAction()
</script>

<template>
  <form class="flex flex-col gap-3 sm:flex-row sm:items-end" @submit.prevent="action.run(() => auth.setLevel(choice))">
    <label class="field min-w-0 flex-1">
      {{ t('resources.pickTitle') }}
      <select v-model="choice" class="input" required>
        <option value="" disabled>{{ t('resources.level') }}</option>
        <option v-for="item in store.data.levels" :key="item.code" :value="item.code">{{ text(item) }}</option>
      </select>
    </label>
    <button class="btn" :disabled="action.busy.value || !choice">{{ t('resources.pickSave') }}</button>
    <ErrorMessage :code="action.error.value" class="sm:col-span-2" />
  </form>
  <p class="muted mt-2">{{ t('resources.pickHint') }}</p>
</template>
