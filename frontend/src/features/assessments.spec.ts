import { describe, expect, it } from 'vitest'
import { fromIso, toTunisIso } from '../lib/format'
import { fakeApi, session, settle, visit } from '../test-utils'

const questions = [
  { type: 'choice', prompt: '1/2 + 1/2?', choices: ['1', '2'], points: 2 },
  { type: 'text', prompt: 'Explain.', choices: [], points: 3 },
]
const sheet = (changes: object = {}) => ({
  id: 'a1',
  kind: 'homework',
  title: 'Fractions test',
  instructions: '',
  due_at: '2027-01-05T17:00:00Z',
  duration_minutes: null,
  status: 'todo',
  seconds_left: null,
  questions,
  answers: null,
  mark: null,
  feedback: '',
  corrections: null,
  ...changes,
})

describe('taking a test', () => {
  it('hides the exam questions until the student starts the clock', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('student'),
      'GET /assessments/a1': sheet({ kind: 'exam', duration_minutes: 30, questions: null }),
      'POST /assessments/a1/start': sheet({
        kind: 'exam',
        duration_minutes: 30,
        status: 'in_progress',
        seconds_left: 1800,
      }),
    })
    const { wrapper } = await visit('/assessments/a1')
    expect(wrapper.text()).not.toContain('1/2 + 1/2?')

    await wrapper.get('[data-test="start"]').trigger('click')
    await settle()

    expect(calls.at(-1)?.key).toBe('POST /assessments/a1/start')
    expect(wrapper.text()).toContain('1/2 + 1/2?')
    expect(wrapper.text()).toContain('30:00')
  })

  it('asks for confirmation before handing in the answers', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('student'),
      'GET /assessments/a1': sheet(),
      'POST /assessments/a1/submit': sheet({ status: 'submitted' }),
    })
    const { wrapper } = await visit('/assessments/a1')
    await wrapper.get('input[type="radio"][value="0"]').setValue()
    await wrapper.get('textarea').setValue('Two halves')

    await wrapper.get('form').trigger('submit')
    expect(calls.some((c) => c.key === 'POST /assessments/a1/submit')).toBe(false)
    await wrapper.get('[data-test="confirm"]').trigger('click')
    await settle()

    expect(calls.at(-1)?.body).toEqual({ answers: [0, 'Two halves'] })
    expect(wrapper.text()).toContain('Waiting for the teacher')
  })

  it('lets a parent read a mark without opening the test', async () => {
    fakeApi({
      'GET /auth/me': session('parent'),
      'GET /my/assessments': [
        {
          id: 'a1',
          kind: 'exam',
          title: 'Fractions test',
          course_title: 'Fractions',
          due_at: '2027-01-05T17:00:00Z',
          student_id: 'c1',
          student_name: 'Yassine',
          status: 'graded',
          mark: 15.5,
        },
      ],
    })

    const { wrapper } = await visit('/my/assessments')

    expect(wrapper.text()).toContain('15.5/20')
    expect(wrapper.find('a[href="/assessments/a1"]').exists()).toBe(false)
  })
})

describe('grading', () => {
  it('sends the points of the written answers', async () => {
    const copy = {
      student_id: 'c1',
      student_name: 'Yassine',
      status: 'submitted',
      mark: null,
      answers: [0, 'Two halves'],
      awarded: [2, null],
      feedback: '',
      questions: questions.map((q) => ({ ...q, answer: q.type === 'choice' ? 0 : null, explanation: '' })),
    }
    const calls = fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /teacher/assessments/a1/submissions/c1': copy,
      'POST /teacher/assessments/a1/submissions/c1/grade': { ...copy, status: 'graded', mark: 16 },
    })
    const { wrapper } = await visit('/teacher/assessments/a1/copies/c1')

    await wrapper.get('input[name="points-1"]').setValue('2')
    await wrapper.get('form').trigger('submit')
    await settle()

    expect(calls.at(-1)?.body).toEqual({ points: { 1: 2 }, feedback: '' })
    expect(wrapper.text()).toContain('16/20')
  })
})

describe('due dates', () => {
  it('reads and writes them in Tunis time', () => {
    expect(fromIso('2027-01-05T17:00:00Z')).toBe('2027-01-05T18:00')
    expect(toTunisIso(fromIso('2027-01-05T17:00:00Z'))).toBe('2027-01-05T18:00:00+01:00')
  })
})
