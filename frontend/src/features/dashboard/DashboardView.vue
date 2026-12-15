<script setup lang="ts">
import { computed } from 'vue'
import { useAuthStore } from '../../stores/auth'
import AdminDashboard from './AdminDashboard.vue'
import ParentDashboard from './ParentDashboard.vue'
import StudentDashboard from './StudentDashboard.vue'
import TeacherDashboard from './TeacherDashboard.vue'

/** Un seul chemin, `/dashboard` ; le contenu dépend du rôle (le serveur contrôle chaque donnée). */
const auth = useAuthStore()
const view = computed(() => {
  switch (auth.user?.role) {
    case 'teacher':
      return TeacherDashboard
    case 'parent':
      return ParentDashboard
    case 'admin':
    case 'super_admin':
      return AdminDashboard
    default:
      return StudentDashboard
  }
})
</script>

<template>
  <component :is="view" />
</template>
