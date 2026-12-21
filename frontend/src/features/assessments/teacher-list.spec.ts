import { describe, expect, it } from 'vitest'
import { catalog, fakeApi, session, settle, visit } from '../../test-utils'

const rows = [
  { id: 'a1', course_id: 'c1', course_title: 'Fractions', kind: 'homework', title: 'Série 1', status: 'draft', due_at: '2099-01-01T10:00:00Z', duration_minutes: null, questions: 4, points: 20, copies: 0, to_grade: 0 },
  { id: 'a2', course_id: 'c1', course_title: 'Fractions', kind: 'exam', title: 'Examen pilote', status: 'published', due_at: '2099-02-01T10:00:00Z', duration_minutes: 120, questions: 6, points: 20, copies: 3, to_grade: 2 },
]
const course = { id: 'c1', title: 'Fractions', description: '', subject: 'math', level: 'b9', language: 'fr', status: 'published', lessons: [] }

describe('teacher assessments page', () => {
  it('lists every series and exam with its state and filters by type', async () => {
    fakeApi({ 'GET /auth/me': session('teacher'), 'GET /catalog': catalog, 'GET /teacher/assessments': rows, 'GET /teacher/courses': [course] })
    const { wrapper } = await visit('/teacher/assessments')
    expect(wrapper.findAll('[data-test="assessment-rows"] li')).toHaveLength(2)
    expect(wrapper.text()).toContain('Examen pilote')
    const exam = wrapper.findAll('button[aria-pressed]').find((button) => button.text().includes('Examens') || button.text().includes('Exams'))
    await exam!.trigger('click')
    expect(wrapper.findAll('[data-test="assessment-rows"] li')).toHaveLength(1)
  })

  it('publishes a draft and asks to confirm before deleting published work', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /catalog': catalog,
      'GET /teacher/assessments': rows,
      'GET /teacher/courses': [course],
      'POST /teacher/assessments/a1/publish': {},
      'DELETE /teacher/assessments/a2': () => new Response(null, { status: 204 }),
    })
    const { wrapper } = await visit('/teacher/assessments')
    const items = wrapper.findAll('[data-test="assessment-rows"] li')
    await items[0]!.findAll('button').find((b) => /Publier|Publish/.test(b.text()))!.trigger('click')
    await settle()
    expect(calls.find((c) => c.key === 'POST /teacher/assessments/a1/publish')).toBeTruthy()

    const remove = wrapper.findAll('[data-test="remove"]')[1]!
    await remove.trigger('click')
    expect(calls.some((c) => c.key.startsWith('DELETE'))).toBe(false)
    await remove.trigger('click')
    await settle()
    expect(calls.find((c) => c.key === 'DELETE /teacher/assessments/a2')?.url).toContain('confirm=true')
  })

  it('opens the new work form on the chosen course and type', async () => {
    fakeApi({ 'GET /auth/me': session('teacher'), 'GET /catalog': catalog, 'GET /teacher/assessments': [], 'GET /teacher/courses': [course], 'GET /teacher/ai': { enabled: false, ready: false } })
    const { wrapper, router } = await visit('/teacher/assessments')
    await settle()
    await wrapper.get('[data-test="target-course"]').setValue('c1')
    await wrapper.get('[data-test="new-exam"]').trigger('click')
    await settle()
    expect(router.currentRoute.value.fullPath).toBe('/teacher/courses/c1/assessments/new?kind=exam')
  })
})
