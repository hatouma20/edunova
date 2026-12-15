import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api, setCsrfToken } from '../api/client'
import type { Role, Session, User } from '../api/types'

export const homeOf: Record<Role, string> = {
  teacher: '/teacher/profile',
  student: '/dashboard',
  parent: '/children',
  admin: '/admin/profiles',
  super_admin: '/admin/profiles',
}

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  let loading: Promise<void> | undefined

  function apply(session: Session | null) {
    user.value = session?.user ?? null
    setCsrfToken(session?.csrf_token ?? '')
  }

  /** Une seule requête : la session est portée par un cookie illisible en JavaScript. */
  function ensureLoaded() {
    loading ??= api<Session>('GET', '/auth/me').then(apply, () => apply(null))
    return loading
  }

  async function login(identifier: string, password: string) {
    apply(await api<Session>('POST', '/auth/login', { identifier, password }))
  }

  async function register(payload: Record<string, unknown>) {
    apply(await api<Session>('POST', '/auth/register', payload))
  }

  async function logout() {
    await api('POST', '/auth/logout').catch(() => {})
    apply(null)
  }

  return { user, ensureLoaded, login, register, logout }
})
