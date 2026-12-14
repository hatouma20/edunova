import { describe, expect, it } from 'vitest'
import { fakeApi, session, visit } from './test-utils'

describe('access to the portals', () => {
  it('shows the home page inside the public layout', async () => {
    fakeApi({})

    const { wrapper } = await visit('/')

    expect(wrapper.find('header').exists()).toBe(true)
    expect(wrapper.get('h1').text()).toContain('EduNova')
  })

  it('shows a not found page for unknown addresses', async () => {
    fakeApi({})

    const { wrapper } = await visit('/does-not-exist')

    expect(wrapper.get('h1').text()).toBe('Page not found')
  })

  it('sends visitors to the login page and remembers where they were going', async () => {
    fakeApi({})

    const { router } = await visit('/bookings')

    expect(router.currentRoute.value.fullPath).toBe('/login?next=/bookings')
  })

  it('keeps a student out of the administration', async () => {
    fakeApi({ 'GET /auth/me': session('student') })

    const { router, wrapper } = await visit('/admin/profiles')

    expect(router.currentRoute.value.path).toBe('/')
    expect(wrapper.find('nav').text()).not.toContain('Profiles to review')
  })

  it('shows each role its own navigation', async () => {
    fakeApi({ 'GET /auth/me': session('parent'), 'GET /bookings': [] })

    const { wrapper } = await visit('/bookings')

    expect(wrapper.get('nav').text()).toContain('My children')
    expect(wrapper.get('nav').text()).not.toContain('My time slots')
  })
})
