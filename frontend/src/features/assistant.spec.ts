import { describe, expect, it } from 'vitest'
import { catalog, failure, fakeApi, session, settle, visit } from '../test-utils'

const course = {
  id: 'c1',
  title: 'Fractions',
  description: '',
  subject: 'math',
  level: 'b9',
  language: 'en',
  status: 'draft',
  lessons: [],
}
const draft = {
  questions: [{ prompt: 'What is half of 8?', choices: ['2', '4', '8'], answer: 1, explanation: '8 / 2.' }],
}

async function openEditor(enabled: boolean, reply: unknown = draft) {
  const calls = fakeApi({
    'GET /auth/me': session('teacher'),
    'GET /catalog': catalog,
    'GET /teacher/courses': [course],
    'GET /teacher/courses/c1/students': [],
    'GET /teacher/courses/c1/assessments': [],
    'GET /teacher/ai': { enabled },
    'POST /teacher/courses/c1/quiz-draft': reply,
  })
  const { wrapper } = await visit('/teacher/courses/c1')
  return { wrapper, calls }
}

async function writeLesson(wrapper: Awaited<ReturnType<typeof openEditor>>['wrapper']) {
  const form = wrapper.get('[data-test="lesson-form"]')
  await form.get('input').setValue('Halves')
  await form.get('textarea').setValue('A half is one of two equal parts of a whole.')
}

describe('quiz drafts from the local assistant', () => {
  it('is not offered when there is no model', async () => {
    const { wrapper } = await openEditor(false)

    expect(wrapper.find('[data-test="draft-quiz"]').exists()).toBe(false)
  })

  it('fills the form for review without saving anything', async () => {
    const { wrapper, calls } = await openEditor(true)
    await writeLesson(wrapper)

    await wrapper.get('[data-test="draft-quiz"]').trigger('click')
    await settle()

    const posts = calls.filter((call) => call.key.startsWith('POST'))
    expect(posts.map((call) => call.key)).toEqual(['POST /teacher/courses/c1/quiz-draft'])
    expect(posts[0].body).toEqual({
      title: 'Halves',
      content: 'A half is one of two equal parts of a whole.',
    })
    const form = wrapper.get('[data-test="lesson-form"]')
    const values = form.findAll('input, textarea').map((field) => (field.element as HTMLInputElement).value)
    expect(values).toContain('What is half of 8?')
    expect(values).toContain('2\n4\n8')
    expect(values).toContain('2') // numéro de la bonne réponse, à partir de 1
    expect(wrapper.text()).toContain('check every question')
  })

  it('says when the assistant is busy', async () => {
    const { wrapper } = await openEditor(true, failure(429, 'ai_busy'))
    await writeLesson(wrapper)

    await wrapper.get('[data-test="draft-quiz"]').trigger('click')
    await settle()

    expect(wrapper.text()).toContain('already working')
  })
})
