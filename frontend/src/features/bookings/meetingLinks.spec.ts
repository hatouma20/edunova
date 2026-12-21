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
    expect(form.findAll('input')).toHaveLength(1)
    await form.get('input').setValue('https://meet.example.org/abc')
    await form.trigger('submit')
    await settle()

    const put = calls.find((call) => call.key === 'PUT /teacher/slots/sl1/meeting')
    expect(put?.body).toEqual({ meeting_url: 'https://meet.example.org/abc' })
  })

  it('has no recording field: the recording is automatic, with a link, a wait message and a confirmed deletion', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /bookings': [lesson({ ...past, meeting_url: 'https://meet.example.org/abc', recording_url: '/api/v1/bookings/b1/recording' })],
      'DELETE /teacher/slots/sl1/recording': {},
    })
    const { wrapper } = await visit('/bookings')
    await wrapper.findAll('main button').find((button) => button.text().startsWith('Past'))!.trigger('click')
    expect(wrapper.find('[data-test="meeting-form"]').exists()).toBe(false) // finie : plus rien à coller
    expect(wrapper.get('[data-test="open-recording"]').attributes('href')).toBe('/api/v1/bookings/b1/recording')

    await wrapper.get('[data-test="delete-recording"]').trigger('click') // premier clic : demande confirmation
    expect(calls.some((call) => call.key === 'DELETE /teacher/slots/sl1/recording')).toBe(false)
    await wrapper.get('[data-test="delete-recording"]').trigger('click')
    await settle()
    expect(calls.some((call) => call.key === 'DELETE /teacher/slots/sl1/recording')).toBe(true)

    fakeApi({ 'GET /auth/me': session('student', { birth_date: '2000-01-01' }), 'GET /bookings': [lesson({ ...past })] })
    const student = (await visit('/bookings')).wrapper
    await student.findAll('main button').find((button) => button.text().startsWith('Past'))!.trigger('click')
    expect(student.find('[data-test="open-recording"]').exists()).toBe(false)
    expect(student.find('[data-test="recording-later"]').exists()).toBe(true)

    fakeApi({ 'GET /auth/me': session('student', { birth_date: '2000-01-01' }), 'GET /bookings': [lesson({ ...past, recording_url: '/api/v1/bookings/b1/recording' })] })
    const watching = (await visit('/bookings')).wrapper
    await watching.findAll('main button').find((button) => button.text().startsWith('Past'))!.trigger('click')
    expect(watching.find('[data-test="delete-recording"]').exists()).toBe(false) // seul l'enseignant supprime
  })

  it('offers nothing for an in-person lesson', async () => {
    fakeApi({ 'GET /auth/me': session('teacher'), 'GET /bookings': [lesson({ mode: 'in_person' })] })
    const { wrapper } = await visit('/bookings')

    expect(wrapper.find('[data-test="meeting-form"]').exists()).toBe(false)
  })
})

describe('automatic video room', () => {
  it('shows the teacher the generated link to copy, open or renew', async () => {
    const written: string[] = []
    Object.defineProperty(navigator, 'clipboard', { value: { writeText: async (text: string) => void written.push(text) }, configurable: true })
    const calls = fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /bookings': [lesson({ meeting_url: 'https://meet.jit.si/EduNova-abc123' })],
      'POST /teacher/slots/sl1/meeting/generate': { id: 'sl1' },
    })
    const { wrapper } = await visit('/bookings')

    const box = wrapper.get('[data-test="meeting-link"]')
    expect((box.get('[data-test="meeting-url"]').element as HTMLInputElement).value).toBe('https://meet.jit.si/EduNova-abc123')
    await box.get('[data-test="copy-link"]').trigger('click')
    await settle()
    expect(written).toEqual(['https://meet.jit.si/EduNova-abc123'])
    expect(box.text()).toContain('Link copied')

    await box.get('[data-test="renew-link"]').trigger('click')
    await settle()
    expect(calls.some((call) => call.key === 'POST /teacher/slots/sl1/meeting/generate')).toBe(true)
  })

  it('shows the link on the availability page for online slots only', async () => {
    const slot = { remaining: 1, capacity: 1, starts_at: new Date(Date.now() + 30 * hour).toISOString(), ends_at: new Date(Date.now() + 31 * hour).toISOString() }
    fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /teacher/slots': [
        { id: 'a', mode: 'online', meeting_url: 'https://meet.jit.si/EduNova-a', ...slot },
        { id: 'b', mode: 'in_person', meeting_url: null, ...slot },
      ],
    })
    const { wrapper } = await visit('/teacher/slots')

    expect(wrapper.findAll('[data-test="meeting-link"]')).toHaveLength(1)
  })

  it('does not show the teacher link box to a student', async () => {
    fakeApi({ 'GET /auth/me': session('student', { birth_date: '2000-01-01' }), 'GET /bookings': [lesson({ meeting_url: 'https://meet.jit.si/EduNova-abc123' })] })
    const { wrapper } = await visit('/bookings')

    expect(wrapper.find('[data-test="meeting-link"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="join-meeting"]').exists()).toBe(true)
  })
})

describe('slot without a room', () => {
  it('lets the teacher create one', async () => {
    const calls = fakeApi({ 'GET /auth/me': session('teacher'), 'GET /bookings': [lesson()], 'POST /teacher/slots/sl1/meeting/generate': { id: 'sl1' } })
    const { wrapper } = await visit('/bookings')

    await wrapper.get('[data-test="create-link"]').trigger('click')
    await settle()

    expect(calls.some((call) => call.key === 'POST /teacher/slots/sl1/meeting/generate')).toBe(true)
  })
})

describe('editing a slot', () => {
  it('lets the teacher change the time and the places of an upcoming slot', async () => {
    const slot = { id: 'sl1', starts_at: '2027-01-05T17:00:00Z', ends_at: '2027-01-05T18:00:00Z', capacity: 1, remaining: 1, mode: 'online', meeting_url: 'https://meet.jit.si/EduNova-ab' }
    const calls = fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /teacher/slots': [slot],
      'PATCH /teacher/slots/sl1': slot,
    })
    const { wrapper } = await visit('/teacher/slots')

    await wrapper.get('[data-test="edit-slot"]').trigger('click')
    const form = wrapper.get('[data-test="edit-slot-form"]')
    expect((form.get('input[type="datetime-local"]').element as HTMLInputElement).value).toBe('2027-01-05T18:00') // heure de Tunis
    await form.get('input[type="datetime-local"]').setValue('2027-01-06T10:00')
    await form.get('input[max="30"]').setValue('3')
    await form.trigger('submit')
    await settle()

    expect(calls.find((call) => call.key === 'PATCH /teacher/slots/sl1')?.body).toEqual({
      starts_at: '2027-01-06T10:00:00+01:00',
      ends_at: new Date(new Date('2027-01-06T10:00:00+01:00').getTime() + 3_600_000).toISOString(),
      capacity: 3,
    })
  })
})

describe('repeating a slot', () => {
  it('creates the same slot every week and tells the teacher what was skipped', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /teacher/slots': [],
      'POST /teacher/slots/series': { created: [{}, {}, {}], skipped: ['2027-02-02T17:00:00Z'] },
    })
    const { wrapper } = await visit('/teacher/slots')
    const form = wrapper.get('form')

    await form.get('input[type="datetime-local"]').setValue('2027-01-05T18:00')
    await form.get('[data-test="weeks"]').setValue('4')
    await form.trigger('submit')
    await settle()

    const sent = calls.find((call) => call.key === 'POST /teacher/slots/series')
    expect(sent?.body).toMatchObject({ weeks: 4, capacity: 1, mode: 'online', starts_at: '2027-01-05T18:00:00+01:00' })
    expect(calls.some((call) => call.key === 'POST /teacher/slots')).toBe(false)
    expect(wrapper.get('[data-test="series-result"]').text()).toContain('3')
    expect(wrapper.get('[data-test="series-result"]').text()).toContain('1')
  })

  it('keeps a single slot when the repetition stays at 1', async () => {
    const calls = fakeApi({ 'GET /auth/me': session('teacher'), 'GET /teacher/slots': [], 'POST /teacher/slots': {} })
    const { wrapper } = await visit('/teacher/slots')
    const form = wrapper.get('form')

    await form.get('input[type="datetime-local"]').setValue('2027-01-05T18:00')
    await form.trigger('submit')
    await settle()

    expect(calls.some((call) => call.key === 'POST /teacher/slots')).toBe(true)
    expect(calls.some((call) => call.key === 'POST /teacher/slots/series')).toBe(false)
  })
})

