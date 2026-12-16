import { describe, expect, it } from 'vitest'
import { fakeApi, session, settle, visit } from '../../test-utils'

const hour = 3_600_000
const lesson = (extra: Record<string, unknown> = {}) => ({
  id: 'b1', slot_id: 'sl1', status: 'confirmed', starts_at: new Date(Date.now() + 24 * hour).toISOString(), ends_at: new Date(Date.now() + 25 * hour).toISOString(),
  mode: 'online', price_millimes: 30000, teacher_id: 't1', teacher_name: 'Sami', student_id: 's1', student_name: 'Amal', reviewed: false, ...extra,
})
const past = { starts_at: new Date(Date.now() - 3 * hour).toISOString(), ends_at: new Date(Date.now() - 2 * hour).toISOString() }

describe('online lesson links', () => {
  it('shows a student a safe join button when the teacher pasted a link', async () => {
    fakeApi({ 'GET /auth/me': session('student', { birth_date: '2000-01-01' }), 'GET /bookings': [lesson({ meeting_url: 'https://meet.example.org/abc' })] })
    const { wrapper } = await visit('/bookings')

    const join = wrapper.get('[data-test="join-meeting"]')
    expect(join.attributes('href')).toBe('https://meet.example.org/abc')
    expect(join.attributes('target')).toBe('_blank')
    expect(join.attributes('rel')).toContain('noopener')
    expect(wrapper.find('[data-test="meeting-form"]').exists()).toBe(false)
  })

  it('shows no button without a link', async () => {
    fakeApi({ 'GET /auth/me': session('student', { birth_date: '2000-01-01' }), 'GET /bookings': [lesson()] })
    const { wrapper } = await visit('/bookings')

    expect(wrapper.find('[data-test="join-meeting"]').exists()).toBe(false)
  })

  it('lets the teacher paste the link of an upcoming lesson', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /bookings': [lesson()],
      'PUT /teacher/slots/sl1/meeting': { id: 'sl1' },
    })
    const { wrapper } = await visit('/bookings')

    const form = wrapper.get('[data-test="meeting-form"]')
    expect(form.findAll('input')).toHaveLength(1) // pas d'enregistrement avant la séance
    await form.get('input').setValue('https://meet.example.org/abc')
    await form.trigger('submit')
    await settle()

    const put = calls.find((call) => call.key === 'PUT /teacher/slots/sl1/meeting')
    expect(put?.body).toEqual({ meeting_url: 'https://meet.example.org/abc', recording_url: null })
  })

  it('asks the teacher for the recording once the lesson is over, and shows it to the student', async () => {
    fakeApi({ 'GET /auth/me': session('teacher'), 'GET /bookings': [lesson({ ...past, meeting_url: 'https://meet.example.org/abc' })] })
    const { wrapper } = await visit('/bookings')
    await wrapper.findAll('main button').find((button) => button.text().startsWith('Past'))!.trigger('click')
    const inputs = wrapper.get('[data-test="meeting-form"]').findAll('input')
    expect(inputs).toHaveLength(1) // la séance est finie : seul l'enregistrement se colle

    fakeApi({ 'GET /auth/me': session('student', { birth_date: '2000-01-01' }), 'GET /bookings': [lesson({ ...past, recording_url: 'https://videos.example.org/r1' })] })
    const student = (await visit('/bookings')).wrapper
    await student.findAll('main button').find((button) => button.text().startsWith('Past'))!.trigger('click')
    expect(student.get('[data-test="open-recording"]').attributes('href')).toBe('https://videos.example.org/r1')
  })

  it('offers nothing for an in-person lesson', async () => {
    fakeApi({ 'GET /auth/me': session('teacher'), 'GET /bookings': [lesson({ mode: 'in_person' })] })
    const { wrapper } = await visit('/bookings')

    expect(wrapper.find('[data-test="meeting-form"]').exists()).toBe(false)
  })
})
