import { describe, expect, it } from 'vitest'
import { catalog, fakeApi, session, settle, visit } from '../test-utils'

const lessons = [
  { id: 'l1', title: 'Fractions' },
  { id: 'l2', title: 'Decimals' },
  { id: 'l3', title: 'Percentages' },
]
const course = {
  id: 'k1',
  title: 'Numbers',
  description: 'All about numbers.',
  subject: 'math',
  level: 'b9',
  language: 'en',
  status: 'published',
  teacher_name: 'Sami Ben Ali',
  lessons,
}
const lesson = (id: string, questions: object[] = []) => ({
  id,
  course_id: 'k1',
  title: lessons.find((item) => item.id === id)!.title,
  content: 'Some text.',
  video_url: null,
  questions,
  attachments: [],
})

describe('lesson page', () => {
  it('shows the position in the course and links to the neighbouring lessons', async () => {
    fakeApi({
      'GET /auth/me': session('student'),
      'GET /lessons/l2': lesson('l2'),
      'GET /courses/k1': course,
    })
    const { wrapper } = await visit('/lessons/l2')

    expect(wrapper.text()).toContain('Lesson 2 of 3')
    expect(wrapper.get('[role="progressbar"]').attributes('aria-valuenow')).toBe('2')
    expect(wrapper.get('a[href="/lessons/l1"]').text()).toContain('Previous lesson')
    expect(wrapper.get('a[href="/lessons/l3"]').text()).toContain('Next lesson')
  })

  it('has no previous link on the first lesson and no next link on the last', async () => {
    fakeApi({
      'GET /auth/me': session('student'),
      'GET /lessons/l1': lesson('l1'),
      'GET /courses/k1': course,
    })
    const first = await visit('/lessons/l1')
    expect(first.wrapper.find('a[href="/lessons/l0"]').exists()).toBe(false)
    expect(first.wrapper.text()).not.toContain('Previous lesson')

    fakeApi({
      'GET /auth/me': session('student'),
      'GET /lessons/l3': lesson('l3'),
      'GET /courses/k1': course,
    })
    const last = await visit('/lessons/l3')
    expect(last.wrapper.text()).not.toContain('Next lesson')
  })

  it('still shows the lesson when the course cannot be loaded', async () => {
    fakeApi({ 'GET /auth/me': session('student'), 'GET /lessons/l2': lesson('l2') })
    const { wrapper } = await visit('/lessons/l2')

    expect(wrapper.text()).toContain('Decimals')
    expect(wrapper.text()).not.toContain('Lesson 2 of 3')
  })

  it('marks the right answer and the wrong choice after the correction', async () => {
    fakeApi({
      'GET /auth/me': session('student'),
      'GET /lessons/l1': lesson('l1', [{ prompt: '1/2 + 1/2?', choices: ['1', '2'] }]),
      'GET /courses/k1': course,
      'POST /lessons/l1/submit': {
        score: 0,
        total: 1,
        corrections: [{ correct: false, answer: 0, explanation: 'One whole.' }],
      },
    })
    const { wrapper } = await visit('/lessons/l1')

    await wrapper.get('input[type="radio"][value="1"]').setValue()
    await wrapper.get('form').trigger('submit')
    await settle()

    const [right, wrong] = wrapper.findAll('fieldset label')
    expect(right.text()).toContain('Correct answer')
    expect(wrong.text()).toContain('Your answer')
  })

  it('shows the theorem and the reasons in the correction, with formulas', async () => {
    fakeApi({
      'GET /auth/me': session('student'),
      'GET /lessons/l1': lesson('l1', [{ prompt: 'Compute $x^2$ for $x = 3$', choices: ['$9$', '$6$'] }]),
      'GET /courses/k1': course,
      'POST /lessons/l1/submit': {
        score: 0,
        total: 1,
        corrections: [{ correct: false, answer: 0, explanation: '**Rule :** square.\n- $6$ doubles instead of squaring.' }],
      },
    })
    const { wrapper } = await visit('/lessons/l1')

    expect(wrapper.find('fieldset math').exists()).toBe(true)
    await wrapper.get('input[type="radio"][value="1"]').setValue()
    await wrapper.get('form').trigger('submit')
    await settle()

    const note = wrapper.get('[data-test="explanation"]')
    expect(note.find('strong').exists()).toBe(true)
    expect(note.find('li').text()).toContain('doubles')
  })
})

describe('course page', () => {
  it('offers to start at the first lesson, or to resume after the ones already done', async () => {
    const mine = (completed: number) => [
      { course_id: 'k1', title: 'Numbers', subject: 'math', student_id: 's1', student_name: 'Amal', lessons: 3, completed, average: null },
    ]
    fakeApi({ 'GET /auth/me': session('student'), 'GET /catalog': catalog, 'GET /courses/k1': course, 'GET /my/courses': mine(0) })
    const fresh = await visit('/courses/k1')
    await settle()
    expect(fresh.wrapper.get('a.btn[href="/lessons/l1"]').text()).toContain('Start the course')

    fakeApi({ 'GET /auth/me': session('student'), 'GET /catalog': catalog, 'GET /courses/k1': course, 'GET /my/courses': mine(2) })
    const going = await visit('/courses/k1')
    await settle()
    expect(going.wrapper.get('a.btn[href="/lessons/l3"]').text()).toContain('Resume')
    expect(going.wrapper.get('[role="progressbar"]').attributes('aria-valuenow')).toBe('2')
  })

  it('locks the lessons until the student is enrolled', async () => {
    fakeApi({ 'GET /auth/me': session('student'), 'GET /catalog': catalog, 'GET /courses/k1': course, 'GET /my/courses': [] })
    const { wrapper } = await visit('/courses/k1')

    expect(wrapper.text()).toContain('Enrol in the course to read its lessons.')
    expect(wrapper.find('a[href="/lessons/l1"]').exists()).toBe(false)
    expect(wrapper.text()).toContain('3 lessons')
  })
})
