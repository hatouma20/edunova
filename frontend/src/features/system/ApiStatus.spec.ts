import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'
import { createAppI18n } from '../../i18n'
import ApiStatus from './ApiStatus.vue'

const mountStatus = () => mount(ApiStatus, { global: { plugins: [createAppI18n('en')] } })

describe('ApiStatus', () => {
  it('shows a loading state while the server has not answered', () => {
    vi.stubGlobal('fetch', () => new Promise(() => {}))

    expect(mountStatus().text()).toContain('Checking')
  })

  it('reports the service as available when the server is ready', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response('{}', { status: 200 }))
    vi.stubGlobal('fetch', fetchMock)

    const wrapper = mountStatus()
    await flushPromises()

    expect(fetchMock).toHaveBeenCalledWith('/api/v1/health/ready', expect.anything())
    expect(wrapper.text()).toContain('Service available')
  })

  it.each([
    ['the server answers 503', () => Promise.resolve(new Response('{}', { status: 503 }))],
    ['the network fails', () => Promise.reject(new TypeError('offline'))],
  ])('reports the service as unavailable when %s', async (_, respond) => {
    vi.stubGlobal('fetch', respond)

    const wrapper = mountStatus()
    await flushPromises()

    expect(wrapper.text()).toContain('Service unavailable')
  })
})
