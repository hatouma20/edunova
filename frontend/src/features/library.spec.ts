import { describe, expect, it } from 'vitest'
import { fakeApi, session, settle, visit } from '../test-utils'

const item = (title: string, level: string, changes: object = {}) => ({
  title,
  description: '',
  subject: 'math',
  level,
  language: 'fr',
  lessons: 2,
  course_id: null,
  ...changes,
})
const catalog = {
  levels: [
    { code: 'b1', ar: '1', fr: '1', en: 'Year 1' },
    { code: 'b2', ar: '2', fr: '2', en: 'Year 2' },
  ],
  subjects: [{ code: 'math', ar: 'm', fr: 'm', en: 'Mathematics' }],
  governorates: [],
}

describe('course library', () => {
  it('filters the starter courses by level and adds one', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /catalog': catalog,
      'GET /teacher/library': [item('Adding', 'b1'), item('Taking away', 'b2')],
      'POST /teacher/library': { course_id: 'c9' },
    })
    const { wrapper } = await visit('/teacher/library')

    await wrapper.get('select[name="level"]').setValue('b2')
    expect(wrapper.text()).not.toContain('Adding')
    await wrapper.get('[data-test="add"]').trigger('click')
    await settle()

    expect(calls.at(-1)).toMatchObject({ key: 'POST /teacher/library', body: { title: 'Taking away' } })
    expect(wrapper.find('[data-test="add"]').exists()).toBe(false)
    expect(wrapper.find('a[href="/teacher/courses/c9"]').exists()).toBe(true)
  })

  it('is reachable from the teacher course list', async () => {
    fakeApi({ 'GET /auth/me': session('teacher'), 'GET /teacher/courses': [] })
    const { wrapper } = await visit('/teacher/courses')

    expect(wrapper.find('a[href="/teacher/library"]').exists()).toBe(true)
  })
})
