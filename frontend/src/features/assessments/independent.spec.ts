import { describe, expect, it } from 'vitest'
import { catalog, fakeApi, session, settle, visit } from '../../test-utils'
import AssessmentForm from './AssessmentForm.vue'

const standalone = {
  id: 's1', course_id: null, subject: 'math', level: 'b9', track: null, status: 'draft', kind: 'homework', title: 'Série sur les fonctions',
  instructions: '', due_at: '2099-01-01T10:00:00Z', duration_minutes: null,
  questions: [{ type: 'text', prompt: 'Calculer 2+2', choices: [], answer: null, explanation: '4', points: 2 }],
}

describe('writing a series without a course', () => {
  it('sends the audience with the new series and opens its own page', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /catalog': catalog,
      'GET /teacher/ai': { enabled: false, ready: false },
      'POST /teacher/assessments': { ...standalone, id: 'n1' },
      'GET /teacher/assessments/n1': { ...standalone, id: 'n1' },
      'GET /teacher/assessments/n1/submissions': [],
    })
    const { wrapper } = await visit('/teacher/assessments/new?kind=homework&level=b9&subject=math')
    await settle()
    expect(wrapper.get('[data-test="audience"]').text()).toContain('Mathematics')
    expect(wrapper.find('[data-test="import-box"]').exists()).toBe(false)

    const body = { kind: 'homework', title: 'Ma série', instructions: '', due_at: '2099-01-01T10:00:00Z', duration_minutes: null, questions: standalone.questions }
    wrapper.findComponent(AssessmentForm).vm.$emit('save', body, false)
    await settle()

    const post = calls.find((c) => c.key === 'POST /teacher/assessments')
    expect(post).toBeTruthy()
    expect(post?.body).toMatchObject({ subject: 'math', level: 'b9', track: null, kind: 'homework' })
  })

  it('goes back to the list, not to a course, from a series without one', async () => {
    fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /catalog': catalog,
      'GET /teacher/ai': { enabled: false, ready: false },
      'GET /teacher/assessments/s1': standalone,
      'GET /teacher/assessments/s1/submissions': [],
    })
    const { wrapper } = await visit('/teacher/assessments/s1')
    await settle()
    expect(wrapper.get('[data-test="back"]').attributes('href')).toBe('/teacher/assessments')
    expect(wrapper.get('[data-test="audience"]').text()).toContain('9th year')
  })

  it('returns to the list when the audience is missing', async () => {
    fakeApi({ 'GET /auth/me': session('teacher'), 'GET /catalog': catalog, 'GET /teacher/assessments': [] })
    const { router } = await visit('/teacher/assessments/new')
    await settle()
    expect(router.currentRoute.value.fullPath).toBe('/teacher/assessments')
  })
})
