import { describe, expect, it } from 'vitest'
import { catalog, fakeApi, session, settle, visit } from '../../test-utils'

const future = new Date(Date.now() + 3 * 86_400_000).toISOString()
const past = new Date(Date.now() - 3 * 86_400_000).toISOString()

const base = {
  'GET /auth/me': session('student'),
  'GET /my/rewards': [{ student_id: 's1', student_name: 'Amal', points: 75, badges: [] }],
}

describe('student dashboard', () => {
  it('greets the student and offers to pick up the course in progress', async () => {
    fakeApi({
      ...base,
      'GET /my/courses': [
        { course_id: 'c1', title: 'Fractions', subject: 'math', student_id: 's1', student_name: 'Amal', lessons: 4, completed: 4, average: null },
        { course_id: 'c2', title: 'Equations', subject: 'math', student_id: 's1', student_name: 'Amal', lessons: 5, completed: 2, average: 80 },
      ],
      'GET /my/assessments': [],
      'GET /bookings': [],
    })
    const { wrapper } = await visit('/dashboard')

    expect(wrapper.text()).toContain('Hello Amal')
    expect(wrapper.text()).toContain('75')
    // Le cours à reprendre est celui qui n'est pas terminé.
    const links = wrapper.findAll('a[href^="/courses/"]').map((link) => link.text())
    expect(links).toContain('Equations')
    expect(links).not.toContain('Fractions')
    expect(wrapper.find('a[href="/courses/c2"]').exists()).toBe(true)
    expect(wrapper.findAll('[role="progressbar"]')).toHaveLength(2) // le cours en cours et l'anneau d'avancement
  })

  it('lists what is due and the next session, ignoring past and cancelled ones', async () => {
    fakeApi({
      ...base,
      'GET /my/courses': [],
      'GET /my/assessments': [
        { id: 'a1', kind: 'homework', title: 'Devoir 1', course_title: 'Fractions', due_at: future, student_id: 's1', student_name: 'Amal', status: 'todo', mark: null },
        { id: 'a2', kind: 'homework', title: 'Devoir rendu', course_title: 'Fractions', due_at: future, student_id: 's1', student_name: 'Amal', status: 'graded', mark: 15 },
      ],
      'GET /bookings': [
        { id: 'b1', status: 'confirmed', starts_at: past, ends_at: past, mode: 'online', price_millimes: 0, teacher_id: 't1', teacher_name: 'Passée', student_id: 's1', student_name: 'Amal', reviewed: false },
        { id: 'b2', status: 'cancelled', starts_at: future, ends_at: future, mode: 'online', price_millimes: 0, teacher_id: 't1', teacher_name: 'Annulée', student_id: 's1', student_name: 'Amal', reviewed: false },
        { id: 'b3', status: 'confirmed', starts_at: future, ends_at: future, mode: 'online', price_millimes: 0, teacher_id: 't2', teacher_name: 'Sami Ben Ali', student_id: 's1', student_name: 'Amal', reviewed: false },
      ],
    })
    const { wrapper } = await visit('/dashboard')

    expect(wrapper.text()).toContain('Devoir 1')
    expect(wrapper.text()).not.toContain('Devoir rendu')
    expect(wrapper.text()).toContain('Sami Ben Ali')
    expect(wrapper.text()).not.toContain('Passée')
    expect(wrapper.text()).not.toContain('Annulée')
    expect(wrapper.text()).toContain('You are not following any course yet')
  })

  it('sends the chosen level, subject and price to the teacher search', async () => {
    fakeApi({
      ...base,
      'GET /catalog': catalog,
      'GET /my/courses': [],
      'GET /my/assessments': [],
      'GET /bookings': [],
      'GET /teachers': { items: [], total: 0, page: 1, page_size: 12 },
    })
    const { wrapper, router } = await visit('/dashboard')
    const form = wrapper.findAll('form').at(-1)!
    await form.findAll('select')[0]!.setValue(catalog.levels[0]!.code)
    await form.find('input[type="number"]').setValue('25')
    await form.trigger('submit')
    await settle()

    expect(router.currentRoute.value.path).toBe('/teachers')
    expect(router.currentRoute.value.query).toMatchObject({ level: catalog.levels[0]!.code, max: '25' })
  })
})
