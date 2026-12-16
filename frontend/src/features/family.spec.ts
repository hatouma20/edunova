import { describe, expect, it } from 'vitest'
import { catalog, fakeApi, session, visit } from '../test-utils'

const course = {
  id: 'c1',
  title: 'Fractions',
  description: '',
  subject: 'math',
  level: 'b9',
  language: 'fr',
  status: 'published',
  teacher_name: 'Sami',
  lessons: [{ id: 'l1', title: 'What is a fraction?' }],
}
const child = { id: 'k1', full_name: 'Yassine', username: 'yassine', role: 'student' }

describe('parents and personal data', () => {
  it('lets a parent open the lessons their child follows', async () => {
    fakeApi({
      'GET /auth/me': session('parent'),
      'GET /catalog': catalog,
      'GET /courses/c1': course,
      'GET /my/courses': [{ course_id: 'c1', title: 'Fractions', subject: 'math', student_id: 'k1', student_name: 'Yassine', lessons: 1, completed: 0, average: null }],
      'GET /family/children': [child],
    })
    const { wrapper } = await visit('/courses/c1')

    expect(wrapper.find('a[href="/lessons/l1"]').exists()).toBe(true)
  })

  it('offers a download of their own data and of each child', async () => {
    fakeApi({ 'GET /auth/me': session('parent'), 'GET /family/children': [child] })
    const account = await visit('/account')
    expect(account.wrapper.find('a[href="/api/v1/auth/export"]').exists()).toBe(true)

    const children = await visit('/children')
    expect(children.wrapper.find('a[href="/api/v1/family/children/k1/export"]').exists()).toBe(true)
  })
})
