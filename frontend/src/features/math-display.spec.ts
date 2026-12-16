import { describe, expect, it } from 'vitest'
import { isolateMath } from '../lib/format'
import { fakeApi, session, visit } from '../test-utils'

const ltr = (text: string) => `⁦${text}⁩`

describe('calculations in right-to-left text', () => {
  it.each([
    ['احسب: 4 - 1', `احسب: ${ltr('4 - 1')}`],
    ['1/5 + 3/5 = ؟', ltr('1/5 + 3/5 = ؟')],
    ['المحيط (12 + 5) × 2 = 34 م', `المحيط ${ltr('(12 + 5) × 2 = 34')} م`],
    ['عملية (مثل 5 + 3) صحيحة', `عملية (مثل ${ltr('5 + 3')}) صحيحة`],
    ['إذا x = −3.', `إذا ${ltr('x = −3')}.`],
    ['العدد −3 سالب', `العدد ${ltr('−3')} سالب`],
    ['(+5) و (−2)', `${ltr('(+5)')} و ${ltr('(−2)')}`],
    ['(مثل −7)', `(مثل ${ltr('−7')})`],
    ['(+5) + (−2) = +3', ltr('(+5) + (−2) = +3')],
  ])('isolates the calculation in « %s »', (text, expected) => {
    expect(isolateMath(text)).toBe(expected)
  })

  it.each(['الأعداد من 1 إلى 10', '2، 3، 4', 'A well-known rule', 'الطول × العرض'])(
    'leaves « %s » untouched',
    (text) => {
      expect(isolateMath(text)).toBe(text)
    },
  )

  it('keeps lesson text and quiz choices in reading order', async () => {
    fakeApi({
      'GET /auth/me': session('student'),
      'GET /lessons/l1': {
        course_id: 'c1',
        title: 'الطرح',
        content: 'مثال: 9 - 4 = 5',
        video_url: null,
        questions: [{ prompt: 'احسب: 8 - 2', choices: ['8 - 2 = 6'] }],
        attachments: [],
      },
    })
    const { wrapper } = await visit('/lessons/l1')

    expect(wrapper.text()).toContain(ltr('9 - 4 = 5'))
    expect(wrapper.get('legend').text()).toContain(ltr('8 - 2'))
    expect(wrapper.get('label').text()).toContain(ltr('8 - 2 = 6'))
  })

  it('previews a written answer with its calculation in reading order', async () => {
    fakeApi({
      'GET /auth/me': session('student'),
      'GET /assessments/a2': {
        id: 'a2',
        kind: 'homework',
        title: 'الطرح',
        instructions: '',
        due_at: '2027-01-05T17:00:00Z',
        duration_minutes: null,
        status: 'todo',
        seconds_left: null,
        questions: [{ type: 'text', prompt: 'اشرح', choices: [], points: 6 }],
        answers: ['الناتج 9 - 4 = 5'],
        mark: null,
        feedback: '',
        corrections: null,
      },
    })
    const { wrapper } = await visit('/assessments/a2')

    expect(wrapper.get('textarea').attributes('dir')).toBe('auto')
    expect(wrapper.text()).toContain(ltr('9 - 4 = 5'))
  })

  it('does the same on a test sheet and on the copy being marked', async () => {
    const question = { type: 'choice', prompt: 'احسب: 7 - 3', choices: ['7 - 3 = 4'], points: 2 }
    fakeApi({
      'GET /auth/me': session('student'),
      'GET /assessments/a1': {
        id: 'a1',
        kind: 'homework',
        title: 'الطرح',
        instructions: 'مثال: 9 - 4',
        due_at: '2027-01-05T17:00:00Z',
        duration_minutes: null,
        status: 'todo',
        seconds_left: null,
        questions: [question],
        answers: null,
        mark: null,
        feedback: '',
        corrections: null,
      },
    })
    const sheet = (await visit('/assessments/a1')).wrapper

    expect(sheet.text()).toContain(ltr('9 - 4'))
    expect(sheet.get('fieldset').text()).toContain(ltr('7 - 3'))
    expect(sheet.get('label').text()).toContain(ltr('7 - 3 = 4'))

    fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /teacher/assessments/a1/submissions/s1': {
        student_id: 's1',
        student_name: 'Yassine',
        status: 'graded',
        mark: 20,
        answers: [0],
        awarded: [2],
        feedback: '',
        questions: [{ ...question, answer: 0, explanation: '' }],
      },
    })
    const copy = (await visit('/teacher/assessments/a1/copies/s1')).wrapper

    expect(copy.get('fieldset').text()).toContain(ltr('7 - 3'))
    expect(copy.get('fieldset').text()).toContain(ltr('7 - 3 = 4'))
  })
})
