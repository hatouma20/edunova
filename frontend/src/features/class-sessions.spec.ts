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
const upcoming = { id: 's1', title: 'Revision', starts_at: '2027-01-05T17:00:00Z', ends_at: '2027-01-05T18:00:00Z', meeting_url: null, has_recording: false }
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
})
