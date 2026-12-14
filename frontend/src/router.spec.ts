import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'
import { createMemoryHistory } from 'vue-router'
import App from './App.vue'
import { createAppI18n } from './i18n'
import { createAppRouter } from './router'

async function visit(path: string) {
  vi.stubGlobal('fetch', () => new Promise(() => {}))
  const router = createAppRouter(createMemoryHistory())
  router.push(path)
  await router.isReady()
  const wrapper = mount(App, { global: { plugins: [router, createAppI18n('en')] } })
  await flushPromises()
  return wrapper
}

describe('routing', () => {
  it('shows the home page inside the public layout', async () => {
    const wrapper = await visit('/')

    expect(wrapper.find('header').exists()).toBe(true)
    expect(wrapper.get('h1').text()).toContain('EduNova')
  })

  it('shows a not found page for unknown addresses', async () => {
    const wrapper = await visit('/does-not-exist')

    expect(wrapper.get('h1').text()).toBe('Page not found')
  })
})
