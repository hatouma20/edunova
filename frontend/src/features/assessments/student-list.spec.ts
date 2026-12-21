import { describe, expect, it } from 'vitest'
import { catalog, fakeApi, session, settle, visit } from '../../test-utils'

const work = (id: string, level: string, kind: string, title: string) => ({
  id, kind, title, course_title: 'Cours ' + title, subject: 'math', level, track: null, due_at: '2099-01-01T10:00:00Z',
  duration_minutes: null, student_id: 's1', student_name: 'Élève', status: 'todo', mark: null,
})

describe('student assessments page', () => {
  it('finds series and exams by level, not only by course', async () => {
    fakeApi({
      'GET /auth/me': session('student'),
      'GET /catalog': { ...catalog, levels: [...catalog.levels, { code: 's1', ar: 'الأولى', fr: '1re année', en: '1st year' }] },
      'GET /my/assessments': [work('a', 'b9', 'homework', 'Thalès'), work('b', 's1', 'exam', 'Algèbre'), work('c', 's1', 'homework', 'Fonctions')],
    })
    const { wrapper } = await visit('/my/assessments')
    await settle()
    expect(wrapper.findAll('[data-test="work-rows"] li')).toHaveLength(3)
    await wrapper.get('[data-test="filter-level"]').setValue('s1')
    expect(wrapper.findAll('[data-test="work-rows"] li')).toHaveLength(2)
    const exam = wrapper.findAll('[data-test="work-filters"] button').find((b) => /Examens|Exams/.test(b.text()))
    await exam!.trigger('click')
    expect(wrapper.findAll('[data-test="work-rows"] li')).toHaveLength(1)
    expect(wrapper.text()).toContain('Algèbre')
  })
})
