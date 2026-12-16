import { describe, expect, it } from 'vitest'
import { catalog, fakeApi, session, visit } from '../test-utils'

describe('course search', () => {
  it('sends the typed word to the server', async () => {
    const calls = fakeApi({ 'GET /catalog': catalog, 'GET /courses': [] })
    const { wrapper } = await visit('/courses')

    await wrapper.find('input[type="search"]').setValue('fractions')
    await wrapper.find('form[role="search"]').trigger('submit')
    await new Promise((resolve) => setTimeout(resolve))

    expect(calls.filter((call) => call.key === 'GET /courses').at(-1)!.url).toContain('q=fractions')
  })
})

describe('unread notifications badge', () => {
  it('shows the number of unread notifications next to the menu entry', async () => {
    fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /dashboard/teacher': {},
      'GET /notifications': { items: [], unread: 3 },
    })
    const { wrapper } = await visit('/teacher/slots')

    expect(wrapper.find('a[href="/notifications"]').text()).toContain('3')
  })

  it('shows nothing when everything is read', async () => {
    fakeApi({ 'GET /auth/me': session('teacher'), 'GET /notifications': { items: [], unread: 0 } })
    const { wrapper } = await visit('/teacher/slots')

    expect(wrapper.find('a[href="/notifications"]').text()).toBe('')
    expect(wrapper.find('a[href="/notifications"]').attributes('aria-label')).toBe('Notifications')
  })
})
