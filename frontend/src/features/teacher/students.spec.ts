import { describe, expect, it } from 'vitest'
import { catalog, fakeApi, session, visit } from '../../test-utils'

const students = [
  { id: 's1', full_name: 'Amal Trabelsi', level: 'b9', courses: 2, sessions: 1, accepted_request: false },
  { id: 's2', full_name: 'Yassine Trabelsi', level: null, courses: 0, sessions: 0, accepted_request: true },
]

describe('teacher students', () => {
  it('lists the students with what links them to the teacher', async () => {
    fakeApi({ 'GET /auth/me': session('teacher'), 'GET /catalog': catalog, 'GET /teacher/students': students })
    const { wrapper } = await visit('/teacher/students')

    const cards = wrapper.findAll('[data-test="student"]')
    expect(cards).toHaveLength(2)
    expect(cards[0]!.text()).toContain('Amal Trabelsi')
    expect(cards[0]!.text()).toContain('2 course(s)')
    expect(cards[0]!.text()).toContain('1 session(s)')
    expect(cards[1]!.text()).toContain('Request accepted')
    expect(wrapper.text()).toContain('2 student(s)')
  })

  it('explains how students arrive when there are none', async () => {
    fakeApi({ 'GET /auth/me': session('teacher'), 'GET /catalog': catalog, 'GET /teacher/students': [] })
    const { wrapper } = await visit('/teacher/students')

    expect(wrapper.text()).toContain('No students yet.')
    expect(wrapper.text()).toContain('Students come to you')
  })

  it('is reserved for teachers', async () => {
    fakeApi({ 'GET /auth/me': session('student') })
    const { router } = await visit('/teacher/students')

    expect(router.currentRoute.value.path).not.toBe('/teacher/students')
  })
})
