import { describe, expect, it } from 'vitest'
import { formatPrice, toTunisIso } from '../lib/format'
import {
  catalog,
  failure,
  fakeApi,
  session,
  settle,
  slot,
  teacher,
  visit,
} from '../test-utils'

const teacherPage = {
  'GET /catalog': catalog,
  'GET /teachers/t1': teacher,
  'GET /teachers/t1/reviews': [],
  'GET /teachers/t1/slots': [slot],
}

describe('signing in', () => {
  it('explains a wrong password in the chosen language', async () => {
    fakeApi({ 'POST /auth/login': failure(401, 'invalid_credentials') })
    const { wrapper } = await visit('/login')

    await wrapper.get('input[name="identifier"]').setValue('amal@example.com')
    await wrapper.get('input[name="password"]').setValue('mauvais-mot')
    await wrapper.get('main form').trigger('submit')
    await settle()

    expect(wrapper.get('[role="alert"]').text()).toBe('Wrong identifier or password.')
  })

  it('sends the CSRF token with later changes', async () => {
    const calls = fakeApi({ 'GET /auth/me': session('teacher'), 'POST /auth/logout': {} })
    const { wrapper } = await visit('/dashboard')

    await wrapper.get('[data-test="logout"]').trigger('click')
    await settle()

    const logout = calls.find((call) => call.key === 'POST /auth/logout')
    expect(logout?.headers['X-CSRF-Token']).toBe('token-123')
  })
})

describe('booking a lesson', () => {
  it('lets a parent choose which child the lesson is for', async () => {
    const calls = fakeApi({
      ...teacherPage,
      'GET /auth/me': session('parent'),
      'GET /family/children': [{ id: 'c1', full_name: 'Yassine' }],
      'POST /bookings': {},
    })
    const { wrapper } = await visit('/teachers/t1')

    await wrapper.get('[data-test="book"]').trigger('click')
    await settle()

    expect(calls.find((call) => call.key === 'POST /bookings')?.body).toEqual({
      slot_id: 's1',
      student_id: 'c1',
    })
  })

  it('tells a minor to ask a parent instead of offering to book', async () => {
    fakeApi({ ...teacherPage, 'GET /auth/me': session('student', { is_minor: true }) })

    const { wrapper } = await visit('/teachers/t1')

    expect(wrapper.find('[data-test="book"]').exists()).toBe(false)
    expect(wrapper.text()).toContain('ask a parent')
  })
})

describe('Tunisian formats', () => {
  it('shows dinars with three decimals', () => {
    expect(formatPrice(30500, 'en')).toContain('30.500')
  })

  it('reads a typed date as Tunis time', () => {
    expect(toTunisIso('2027-01-05T10:00')).toBe('2027-01-05T10:00:00+01:00')
  })
})
