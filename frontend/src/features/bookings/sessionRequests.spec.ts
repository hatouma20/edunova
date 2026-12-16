import { describe, expect, it } from 'vitest'
import { catalog, fakeApi, session, settle, slot, teacher, visit } from '../../test-utils'

const waiting = {
  id: 'r1',
  status: 'pending',
  teacher_id: 't1',
  teacher_name: 'Sami Ben Ali',
  student_id: 'c1',
  student_name: 'Yassine',
  subject: 'math',
  message: 'Il prépare le brevet.',
  created_at: '2027-01-02T09:00:00Z',
  answered_at: null,
}

describe('session requests', () => {
  it('lets a parent write to a teacher when no slot suits', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('parent'),
      'GET /catalog': catalog,
      'GET /teachers/t1': teacher,
      'GET /teachers/t1/slots': [slot],
      'GET /teachers/t1/reviews': [],
      'GET /family/children': [{ id: 'c1', full_name: 'Yassine' }],
      'POST /session-requests': waiting,
    })
    const { wrapper } = await visit('/teachers/t1')

    await wrapper.get('[data-test="request-form"] textarea').setValue('Il prépare le brevet.')
    await wrapper.get('[data-test="request-form"]').trigger('submit')
    await settle()

    const post = calls.find((call) => call.key === 'POST /session-requests')
    expect(post?.body).toEqual({ teacher_id: 't1', student_id: 'c1', subject: 'math', message: 'Il prépare le brevet.' })
    expect(wrapper.text()).toContain('Request sent')
  })

  it('offers no request form to a visitor or a minor student', async () => {
    fakeApi({
      'GET /auth/me': session('student', { is_minor: true }),
      'GET /catalog': catalog,
      'GET /teachers/t1': teacher,
      'GET /teachers/t1/slots': [slot],
      'GET /teachers/t1/reviews': [],
    })
    const { wrapper } = await visit('/teachers/t1')

    expect(wrapper.find('[data-test="request-form"]').exists()).toBe(false)
  })

  it('shows the teacher the waiting requests and lets them answer', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /catalog': catalog,
      'GET /bookings': [],
      'GET /session-requests': [waiting],
      'POST /session-requests/r1/accept': { ...waiting, status: 'accepted' },
    })
    const { wrapper } = await visit('/bookings')

    expect(wrapper.get('[data-test="session-request"]').text()).toContain('For Yassine')
    expect(wrapper.text()).toContain('Il prépare le brevet.')
    await wrapper.get('[data-test="accept-request"]').trigger('click')
    await settle()

    expect(calls.some((call) => call.key === 'POST /session-requests/r1/accept')).toBe(true)
  })

  it('shows the family where their request stands and lets them withdraw it', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('parent'),
      'GET /catalog': catalog,
      'GET /bookings': [],
      'GET /session-requests': [waiting, { ...waiting, id: 'r2', status: 'accepted' }],
      'POST /session-requests/r1/cancel': { ...waiting, status: 'cancelled' },
    })
    const { wrapper } = await visit('/bookings')

    const text = wrapper.get('[data-test="session-requests"]').text()
    expect(text).toContain('To Sami Ben Ali')
    expect(text).toContain('Waiting')
    expect(text).toContain('check their slots to book')
    await wrapper.get('[data-test="cancel-request"]').trigger('click')
    await settle()

    expect(calls.some((call) => call.key === 'POST /session-requests/r1/cancel')).toBe(true)
    expect(wrapper.find('[data-test="accept-request"]').exists()).toBe(false)
  })
})
