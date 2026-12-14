import { describe, expect, it } from 'vitest'
import { fakeApi, session, visit } from '../test-utils'

const entry = {
  student_id: 's1',
  student_name: 'Amal Trabelsi',
  points: 75,
  badges: [
    { code: 'first_quiz', value: 1, target: 1 },
    { code: 'ten_quizzes', value: 3, target: 10 },
  ],
}

describe('points and badges', () => {
  it('shows the points and which badges are still to earn', async () => {
    fakeApi({
      'GET /auth/me': session('student'),
      'GET /my/courses': [],
      'GET /my/certificates': [],
      'GET /my/rewards': [entry],
    })
    const { wrapper } = await visit('/my/courses')

    expect(wrapper.text()).toContain('75 points')
    const earned = wrapper.get('[data-test="badge-first_quiz"]')
    expect(earned.text()).toContain('Earned')
    const locked = wrapper.get('[data-test="badge-ten_quizzes"]')
    expect(locked.text()).toContain('3 of 10')
    expect(locked.text()).not.toContain('Earned')
  })
})
