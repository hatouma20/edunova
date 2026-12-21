import { describe, expect, it } from 'vitest'
import { catalog, fakeApi, session, settle, visit } from '../test-utils'

const course = {
  id: 'c1',
  title: 'Fractions',
  description: '',
  subject: 'math',
  level: 'b9',
  language: 'en',
  status: 'published',
  teacher_name: 'Sami',
  lessons: [{ id: 'l1', title: 'Fractions' }],
}
const upcoming = { id: 's1', title: 'Revision', starts_at: '2027-01-05T17:00:00Z', ends_at: '2027-01-05T18:00:00Z', meeting_url: null, has_recording: false, answer: null, responses: [] }
const done = { ...upcoming, id: 's2', title: 'Last week', meeting_url: null, has_recording: true }

describe('class sessions', () => {
  it('lets a student join an open session and replay a recording', async () => {
    fakeApi({
      'GET /auth/me': session('student'),
      'GET /catalog': catalog,
      'GET /courses/c1': course,
      'GET /my/courses': [{ course_id: 'c1', title: 'Fractions', lessons: 1, completed: 0 }],
      'GET /courses/c1/sessions': [{ ...upcoming, meeting_url: 'https://meet.example.org/EduNova-ab' }, done],
    })
    const { wrapper } = await visit('/courses/c1')

    expect(wrapper.get('[data-test="join"]').attributes('href')).toBe('https://meet.example.org/EduNova-ab')
    await wrapper.get('[data-test="watch"]').trigger('click')
    expect(wrapper.get('[data-test="video"]').attributes('src')).toBe('/api/v1/sessions/s2/recording')
  })

  it('lets the teacher schedule a session, which sends the link to the students', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /catalog': catalog,
      'GET /teacher/courses': [course],
      'GET /teacher/courses/c1/students': [],
      'GET /teacher/courses/c1/assessments': [],
      'GET /teacher/courses/c1/sessions': [],
      'POST /teacher/courses/c1/sessions': () => new Response(JSON.stringify(upcoming), { status: 201 }),
    })
    const { wrapper } = await visit('/teacher/courses/c1')
    const form = wrapper.get('[data-test="class-sessions"] form')

    await form.get('input[maxlength="120"]').setValue('Revision')
    await form.get('input[type="datetime-local"]').setValue('2027-01-05T18:00')
    await form.trigger('submit')
    await settle()

    const sent = calls.find((call) => call.key === 'POST /teacher/courses/c1/sessions')
    expect(sent?.body).toEqual({ title: 'Revision', starts_at: '2027-01-05T18:00:00+01:00', duration_minutes: 60 })
  })

  it('lets a student answer the invitation', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('student'),
      'GET /catalog': catalog,
      'GET /courses/c1': course,
      'GET /my/courses': [{ course_id: 'c1', title: 'Fractions', lessons: 1, completed: 0 }],
      'GET /courses/c1/sessions': [upcoming],
      'PUT /sessions/s1/response': { ...upcoming, answer: 'yes' },
    })
    const { wrapper } = await visit('/courses/c1')

    await wrapper.get('[data-test="answer-yes"]').trigger('click')
    await settle()

    expect(calls.find((call) => call.key === 'PUT /sessions/s1/response')?.body).toEqual({ answer: 'yes' })
    expect(wrapper.find('[data-test="responses"]').exists()).toBe(false) // les réponses sont pour l'enseignant
  })

  it('shows the teacher who answers, and lets them edit the session and delete its video after a confirmation', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /catalog': catalog,
      'GET /teacher/courses': [course],
      'GET /teacher/courses/c1/students': [],
      'GET /teacher/courses/c1/assessments': [],
      'GET /teacher/courses/c1/sessions': [
        { ...upcoming, responses: [{ name: 'Amal', answer: 'yes' }, { name: 'Sami', answer: 'no' }] },
        { ...done, starts_at: '2026-12-01T17:00:00Z', ends_at: '2026-12-01T18:00:00Z' },
      ],
      'PATCH /teacher/sessions/s1': upcoming,
      'DELETE /teacher/sessions/s2/recording': {},
    })
    const { wrapper } = await visit('/teacher/courses/c1')

    expect(wrapper.get('[data-test="responses"]').text()).toContain('Amal')
    expect(wrapper.get('[data-test="responses"]').text()).toContain('Sami')
    expect(wrapper.find('[data-test="answer-yes"]').exists()).toBe(false)

    await wrapper.get('[data-test="edit-session"]').trigger('click')
    const form = wrapper.get('[data-test="edit-session-form"]')
    await form.get('input[maxlength="120"]').setValue('Nouveau titre')
    await form.trigger('submit')
    await settle()
    expect(calls.find((call) => call.key === 'PATCH /teacher/sessions/s1')?.body).toMatchObject({ title: 'Nouveau titre', duration_minutes: 60 })

    await wrapper.get('[data-test="delete-session-recording"]').trigger('click')
    expect(calls.some((call) => call.key === 'DELETE /teacher/sessions/s2/recording')).toBe(false)
    await wrapper.get('[data-test="delete-session-recording"]').trigger('click')
    await settle()
    expect(calls.some((call) => call.key === 'DELETE /teacher/sessions/s2/recording')).toBe(true)
  })
})
