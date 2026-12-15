import { flushPromises, mount } from '@vue/test-utils'
import { createPinia } from 'pinia'
import { vi } from 'vitest'
import { createMemoryHistory } from 'vue-router'
import App from './App.vue'
import { createAppI18n, type Locale } from './i18n'
import { createAppRouter } from './router'

type Reply = unknown | ((body: unknown) => unknown)

/** Faux serveur : « MÉTHODE /chemin » → réponse JSON. Une route absente répond 404. */
export function fakeApi(routes: Record<string, Reply>) {
  const calls: { key: string; url: string; body: unknown; headers: Record<string, string> }[] = []
  vi.stubGlobal('fetch', async (url: string, init: RequestInit = {}) => {
    const key = `${init.method ?? 'GET'} ${url.split('?')[0].replace('/api/v1', '')}`
    const body = typeof init.body === 'string' ? JSON.parse(init.body) : (init.body ?? undefined)
    calls.push({ key, url, body, headers: (init.headers ?? {}) as Record<string, string> })
    if (!(key in routes)) {
      const status = key === 'GET /auth/me' ? 401 : 404
      return new Response(JSON.stringify({ error: { code: 'not_found' } }), { status })
    }
    const reply = routes[key]
    const value = typeof reply === 'function' ? reply(body) : reply
    return value instanceof Response ? value : new Response(JSON.stringify(value), { status: 200 })
  })
  return calls
}

export function failure(status: number, code: string) {
  return () => new Response(JSON.stringify({ error: { code, message: code } }), { status })
}

export async function visit(path: string, locale: Locale = 'en') {
  const pinia = createPinia()
  const router = createAppRouter(createMemoryHistory(), pinia)
  await router.push(path)
  const wrapper = mount(App, {
    global: { plugins: [pinia, router, createAppI18n(locale)] },
  })
  await settle()
  return { wrapper, router }
}

export async function settle() {
  for (let i = 0; i < 5; i++) {
    await flushPromises()
    await new Promise((resolve) => setTimeout(resolve))
  }
}

export const session = (role: string, extra: object = {}) => ({
  csrf_token: 'token-123',
  user: { id: 'u1', full_name: 'Amal', role, locale: 'en', is_minor: false, ...extra },
})

export const catalog = {
  levels: [{ code: 'b9', ar: 'التاسعة', fr: '9ème', en: '9th year' }],
  subjects: [{ code: 'math', ar: 'الرياضيات', fr: 'Mathématiques', en: 'Mathematics' }],
  governorates: [{ code: 'sfax', ar: 'صفاقس', fr: 'Sfax', en: 'Sfax' }],
  tracks: [],
  level_tracks: {},
}

export const teacher = {
  id: 't1',
  full_name: 'Sami Ben Ali',
  headline: 'Maths teacher',
  bio: '',
  diplomas: '',
  experience_years: 6,
  subjects: ['math'],
  levels: ['b9'],
  languages: ['ar'],
  price_millimes: 30000,
  mode: 'online',
  governorate: null,
  video_url: null,
  photo_url: null,
  status: 'approved',
  rating: null,
  review_count: 0,
}

export const slot = {
  id: 's1',
  starts_at: '2027-01-05T09:00:00Z',
  ends_at: '2027-01-05T10:00:00Z',
  capacity: 1,
  remaining: 1,
  mode: 'online',
}
