import { describe, expect, it } from 'vitest'
import { fakeApi, session, settle, visit } from '../test-utils'

const lesson = {
  course_id: 'c1',
  title: 'Fractions',
  content: 'A fraction is part of a whole.',
  video_url: null,
  questions: [],
  attachments: [],
}

describe('moderation', () => {
  it('lets a student report a lesson', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('student'),
      'GET /lessons/l1': lesson,
      'POST /lessons/l1/report': () => new Response(null, { status: 204 }),
    })
    const { wrapper } = await visit('/lessons/l1')

    await wrapper.get('[data-test="report"]').trigger('click')
    await wrapper.get('[data-test="report-form"] textarea').setValue('One answer is wrong.')
    await wrapper.get('[data-test="report-form"]').trigger('submit')
    await settle()

    const sent = calls.find((call) => call.key === 'POST /lessons/l1/report')
    expect(sent?.body).toEqual({ reason: 'One answer is wrong.' })
    expect(wrapper.text()).toContain('the administrator will look at it')
  })

  it('lets an administrator take a course down with a reason', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('super_admin'),
      'GET /admin/reports': {
        open: [
          {
            id: 'r1',
            reason: 'One answer is wrong.',
            course_id: 'c1',
            course_title: 'Fractions',
            lesson_id: 'l1',
            lesson_title: 'What is a fraction?',
            teacher_name: 'Sami',
            reporter_role: 'student',
            created_at: '2026-12-14T10:00:00Z',
          },
        ],
        blocked: [],
      },
      'POST /admin/reports/r1': () => new Response(null, { status: 204 }),
    })
    const { wrapper } = await visit('/admin/reports')

    expect(wrapper.text()).toContain('One answer is wrong.')
    await wrapper.get('[data-test="block-r1"] textarea').setValue('Please fix question 1.')
    await wrapper.get('[data-test="block-r1"]').trigger('submit')
    await settle()

    const sent = calls.find((call) => call.key === 'POST /admin/reports/r1')
    expect(sent?.body).toEqual({ block: true, note: 'Please fix question 1.' })
  })

  it('tells the teacher why a course was taken down and offers no way to publish it', async () => {
    fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /teacher/courses': [
        {
          id: 'c1',
          title: 'Fractions',
          description: '',
          subject: 'math',
          level: 'b9',
          language: 'fr',
          status: 'draft',
          teacher_name: 'Amal',
          lessons: [],
          blocked_note: 'Please fix question 1.',
        },
      ],
      'GET /teacher/courses/c1/students': [],
      'GET /teacher/courses/c1/assessments': [],
      'GET /teacher/ai': { enabled: false, ready: false },
    })
    const { wrapper } = await visit('/teacher/courses/c1')

    expect(wrapper.text()).toContain('Please fix question 1.')
    expect(wrapper.find('[data-test="publish"]').exists()).toBe(false)
  })
})
