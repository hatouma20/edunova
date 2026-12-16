import { describe, expect, it } from 'vitest'
import { catalog, failure, fakeApi, session, settle, visit } from '../test-utils'

const file = { id: 'f1', filename: 'fiche.pdf', size: 2048 }
const lesson = {
  course_id: 'c1',
  title: 'Fractions',
  content: 'A part of a whole.',
  video_url: null,
  questions: [],
  attachments: [file],
}
const course = {
  id: 'c1',
  title: 'Fractions',
  description: '',
  subject: 'math',
  level: 'b9',
  language: 'en',
  status: 'draft',
  lessons: [{ id: 'l1', title: 'Fractions' }],
}

function editorRoutes(upload: unknown) {
  return fakeApi({
    'GET /auth/me': session('teacher'),
    'GET /catalog': catalog,
    'GET /teacher/courses': [course],
    'GET /teacher/courses/c1/students': [],
    'GET /teacher/courses/c1/assessments': [],
    'GET /teacher/lessons/l1': { ...lesson, attachments: [] },
    'POST /teacher/lessons/l1/attachments': upload,
    'DELETE /teacher/attachments/f1': () => new Response(null, { status: 204 }),
  })
}

async function choose(wrapper: Awaited<ReturnType<typeof visit>>['wrapper'], chosen: File) {
  const input = wrapper.get('[data-test="lesson-files"] input[type="file"]')
  Object.defineProperty(input.element, 'files', { value: [chosen], configurable: true })
  await input.trigger('change')
  await settle()
}

async function openLesson() {
  const { wrapper } = await visit('/teacher/courses/c1')
  await wrapper.get('[data-test="edit-lesson"]').trigger('click')
  await settle()
  return wrapper
}

const pdf = (name = 'fiche.pdf') => new File(['%PDF-1.7'], name, { type: 'application/pdf' })

describe('lesson PDF files', () => {
  it('offers them for download on the lesson page', async () => {
    fakeApi({ 'GET /auth/me': session('student'), 'GET /lessons/l1': lesson })
    const { wrapper } = await visit('/lessons/l1')

    const read = wrapper.get('a[href="/api/v1/attachments/f1?view=true"]')
    expect(read.text()).toContain('fiche.pdf')
    expect(read.attributes('target')).toBe('_blank')
    expect(wrapper.get('a[href="/api/v1/attachments/f1"]').attributes('download')).toBeDefined()
  })

  it('lets the teacher send a file as it is, then remove it', async () => {
    const calls = editorRoutes(file)
    const wrapper = await openLesson()
    const chosen = pdf('Fiche n°1.pdf')

    await choose(wrapper, chosen)

    const sent = calls.at(-1)!
    expect(sent.url).toBe('/api/v1/teacher/lessons/l1/attachments?filename=Fiche%20n%C2%B01.pdf')
    expect(sent.body).toBe(chosen)
    expect(sent.headers['Content-Type']).toBe('application/pdf')
    expect(sent.headers['X-CSRF-Token']).toBe('token-123')
    expect(wrapper.find('a[href="/api/v1/attachments/f1"]').exists()).toBe(true)

    await wrapper.get('[data-test="remove-file"]').trigger('click')
    await settle()
    expect(wrapper.find('a[href="/api/v1/attachments/f1"]').exists()).toBe(false)
  })

  it('does not send a file that is too large', async () => {
    const calls = editorRoutes(file)
    const wrapper = await openLesson()
    const chosen = pdf()
    Object.defineProperty(chosen, 'size', { value: 6 * 1024 * 1024 })

    await choose(wrapper, chosen)

    expect(calls.some((call) => call.key.startsWith('POST /teacher/lessons'))).toBe(false)
    expect(wrapper.text()).toContain('5 MB')
  })

  it('explains a refusal from the server', async () => {
    editorRoutes(failure(409, 'too_many_files'))
    const wrapper = await openLesson()

    await choose(wrapper, pdf())

    expect(wrapper.text()).toContain('already has 3 files')
  })
})
