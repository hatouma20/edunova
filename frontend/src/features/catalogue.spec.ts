import { describe, expect, it } from 'vitest'
import { fakeApi, session, settle, visit } from '../test-utils'

const courses = (count: number, prefix: string) =>
  Array.from({ length: count }, (_, index) => ({
    id: `${prefix}${index}`,
    title: `${prefix} ${index}`,
    description: '',
    subject: 'math',
    level: 'b7',
    language: 'fr',
    status: 'published',
    teacher_name: 'Amal',
    lessons: [],
  }))

describe('course catalogue', () => {
  it('goes to the next page of courses and back', async () => {
    let served = 0
    const calls = fakeApi({
      'GET /auth/me': session('student'),
      'GET /courses': () => (served++ ? courses(3, 'Second') : courses(24, 'First')),
    })
    const { wrapper } = await visit('/courses')
    expect(wrapper.find('[data-test="previous"]').exists()).toBe(false)

    await wrapper.get('[data-test="next"]').trigger('click')
    await settle()

    expect(calls.at(-1)?.url).toBe('/api/v1/courses?page=2')
    expect(wrapper.text()).toContain('Second 2')
    expect(wrapper.find('[data-test="next"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="previous"]').exists()).toBe(true)
  })
})
