import { describe, expect, it } from 'vitest'
import { catalog, fakeApi, session, settle, visit } from '../test-utils'

const lesson = {
  id: 'l1',
  course_id: 'k1',
  title: 'Fractions',
  content: 'A fraction is part of a whole.',
  video_url: null,
  questions: [{ prompt: '1/2 + 1/2?', choices: ['1', '2'] }],
  attachments: [],
}

describe('following a course', () => {
  it('corrects a quiz and explains the answers', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('student'),
      'GET /lessons/l1': lesson,
      'POST /lessons/l1/submit': {
        score: 1,
        total: 1,
        corrections: [{ correct: true, answer: 0, explanation: 'One whole.' }],
      },
    })
    const { wrapper } = await visit('/lessons/l1')

    await wrapper.get('input[type="radio"][value="0"]').setValue()
    await wrapper.get('form').trigger('submit')
    await settle()

    expect(calls.at(-1)?.body).toEqual({ answers: [0] })
    expect(wrapper.text()).toContain('Score: 1/1')
    expect(wrapper.text()).toContain('One whole.')
  })

  it('lets a parent enrol a child', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('parent'),
      'GET /catalog': catalog,
      'GET /courses/k1': {
        id: 'k1',
        title: 'Fractions',
        description: '',
        subject: 'math',
        level: 'b9',
        language: 'fr',
        status: 'published',
        teacher_name: 'Sami',
        lessons: [{ id: 'l1', title: 'Part of a whole' }],
      },
      'GET /family/children': [{ id: 'c1', full_name: 'Yassine' }],
      'GET /my/courses': [],
      'POST /courses/k1/enroll': {},
    })
    const { wrapper } = await visit('/courses/k1')

    await wrapper.get('[data-test="enroll"]').trigger('click')
    await settle()

    expect(calls.find((c) => c.key === 'POST /courses/k1/enroll')?.body).toEqual({
      student_id: 'c1',
    })
  })
})
