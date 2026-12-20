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
  lessons: [{ id: 'l1', title: 'Fractions' }],
}

describe('deleting a published course', () => {
  it('asks for a confirmation before sending the deletion', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /catalog': catalog,
      'GET /teacher/courses': [course],
      'GET /teacher/courses/c1/students': [],
      'GET /teacher/courses/c1/assessments': [],
      'DELETE /teacher/courses/c1': () => new Response(null, { status: 204 }),
    })
    const { wrapper } = await visit('/teacher/courses/c1')

    await wrapper.get('[data-test="delete-course"]').trigger('click')
    expect(calls.some((call) => call.key.startsWith('DELETE'))).toBe(false)
    expect(wrapper.find('[data-test="confirm-delete"]').exists()).toBe(true)

    await wrapper.get('[data-test="confirm-delete-yes"]').trigger('click')
    await settle()
    const sent = calls.find((call) => call.key === 'DELETE /teacher/courses/c1')
    expect(sent?.url).toContain('confirm=true')
  })
})
