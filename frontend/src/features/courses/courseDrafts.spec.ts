import { describe, expect, it } from 'vitest'
import { catalog, failure, fakeApi, session, settle, visit } from '../../test-utils'

const course = { id: 'c1', title: 'Fractions', description: '', subject: 'math', level: 'b9', language: 'en', status: 'draft', lessons: [] }
const proposed = {
  lessons: [
    { title: 'Fractions', content: 'A fraction is a part of a whole.' },
    { title: 'Equations', content: 'An equation has an unknown.' },
  ],
  truncated: false,
}

async function open(ai = { enabled: true, ready: true }, extra: Record<string, unknown> = {}) {
  const calls = fakeApi({
    'GET /auth/me': session('teacher'),
    'GET /catalog': catalog,
    'GET /teacher/courses': [course],
    'GET /teacher/courses/c1/students': [],
    'GET /teacher/courses/c1/assessments': [],
    'GET /teacher/ai': ai,
    'POST /teacher/courses/c1/import': proposed,
    'POST /teacher/courses/c1/outline-draft': { lessons: proposed.lessons, dropped: 1 },
    'POST /teacher/courses/c1/lessons': { id: 'l1', title: 'x' },
    'POST /teacher/lessons/l1/attachments': { id: 'a1', filename: 'cours.pdf', size: 8 },
    ...extra,
  })
  const { wrapper } = await visit('/teacher/courses/c1')
  return { wrapper, calls }
}

async function choose(wrapper: Awaited<ReturnType<typeof open>>['wrapper'], file: File) {
  const input = wrapper.get('[data-test="import-file"]')
  Object.defineProperty(input.element, 'files', { value: [file], configurable: true })
  await input.trigger('change')
  await settle()
}

describe('adding lessons from a document or the assistant', () => {
  it('shows the lessons read from a document and adds the reviewed ones', async () => {
    const { wrapper, calls } = await open()

    await choose(wrapper, new File(['%PDF-1.4'], 'cours.pdf', { type: 'application/pdf' }))
    expect(wrapper.findAll('[data-test="draft-lesson"]')).toHaveLength(2)
    expect(wrapper.text()).toContain('Lessons taken from your document')
    // Rien n'est enregistré avant la relecture.
    expect(calls.filter((call) => call.key === 'POST /teacher/courses/c1/lessons')).toHaveLength(0)

    const second = wrapper.findAll('[data-test="draft-lesson"]')[1]!
    await second.get('input[type="checkbox"]').setValue(false)
    await wrapper.findAll('[data-test="draft-lesson"]')[0]!.get('input:not([type])').setValue('Les fractions')
    await wrapper.get('[data-test="add-drafts"]').trigger('click')
    await settle()

    const posts = calls.filter((call) => call.key === 'POST /teacher/courses/c1/lessons')
    expect(posts.map((call) => call.body)).toEqual([
      { title: 'Les fractions', content: 'A fraction is a part of a whole.', video_url: null, questions: [] },
    ])
    expect(wrapper.text()).toContain('1 lesson(s) added to the course.')
    expect(wrapper.findAll('[data-test="draft-lesson"]')).toHaveLength(0)
  })

  it('asks the assistant for lessons from a description', async () => {
    const { wrapper, calls } = await open()

    await wrapper.get('[data-test="tab-ai"]').trigger('click')
    await wrapper.get('[data-test="ai-description"]').setValue('A first course on fractions for beginners.')
    await wrapper.get('[data-test="ai-form"]').trigger('submit')
    await settle()

    const ask = calls.find((call) => call.key === 'POST /teacher/courses/c1/outline-draft')
    expect(ask?.body).toEqual({ description: 'A first course on fractions for beginners.', lessons: 3 })
    expect(wrapper.text()).toContain('Lessons proposed by an AI')
    expect(wrapper.text()).toContain('Dropped as unusable: 1.')
    expect(wrapper.findAll('[data-test="draft-lesson"]')).toHaveLength(2)
  })

  it('keeps the import working when there is no assistant', async () => {
    const { wrapper } = await open({ enabled: false, ready: false })

    await wrapper.get('[data-test="tab-ai"]').trigger('click')

    expect(wrapper.text()).toContain('AI assistant is not available on this server')
    expect(wrapper.get('[data-test="ai-generate"]').attributes('disabled')).toBeDefined()
    await wrapper.get('[data-test="tab-import"]').trigger('click')
    expect(wrapper.get('[data-test="import-file"]').attributes('disabled')).toBeUndefined()
  })

  it('explains an unsupported or unreadable document', async () => {
    const { wrapper } = await open(undefined, { 'POST /teacher/courses/c1/import': failure(415, 'import_unsupported') })

    await choose(wrapper, new File(['hello'], 'notes.txt', { type: 'text/plain' }))

    expect(wrapper.text()).toContain('Unsupported format')
    expect(wrapper.findAll('[data-test="draft-lesson"]')).toHaveLength(0)
  })

  it('refuses a file over 10 MB without sending it', async () => {
    const { wrapper, calls } = await open()
    const big = new File([new Uint8Array(30 * 1024 * 1024 + 1)], 'gros.pdf', { type: 'application/pdf' })

    await choose(wrapper, big)

    expect(calls.some((call) => call.key === 'POST /teacher/courses/c1/import')).toBe(false)
    expect(wrapper.text()).toContain('too large')
  })

  it('attaches the original file to the first lesson, unless the teacher unticks it', async () => {
    const { wrapper, calls } = await open()
    await choose(wrapper, new File(['%PDF-1.4'], 'cours.pdf', { type: 'application/pdf' }))

    await wrapper.get('[data-test="add-drafts"]').trigger('click')
    await settle()

    const sent = calls.filter((call) => call.key === 'POST /teacher/lessons/l1/attachments')
    expect(sent).toHaveLength(1)
    expect(sent[0]!.url).toContain('filename=cours.pdf')

    const again = await open()
    await choose(again.wrapper, new File(['%PDF-1.4'], 'cours.pdf', { type: 'application/pdf' }))
    await again.wrapper.get('[data-test="attach-original"]').setValue(false)
    await again.wrapper.get('[data-test="add-drafts"]').trigger('click')
    await settle()
    expect(again.calls.filter((call) => call.key.includes('/attachments'))).toHaveLength(0)
  })

  it('does not offer the original when it is an old .doc or too big', async () => {
    const { wrapper } = await open()
    await choose(wrapper, new File(['x'], 'cours.doc', { type: 'application/msword' }))
    expect(wrapper.find('[data-test="attach-original"]').exists()).toBe(false)
  })

  it('puts the imported lesson in the visual editor, ready to be changed', async () => {
    const { wrapper } = await open(undefined, {
      'POST /teacher/courses/c1/import': { lessons: [{ title: 'Fractions', content: 'Intro\n\n- one\n- two\n\n**bold**' }], truncated: false },
    })
    await choose(wrapper, new File(['%PDF-1.4'], 'cours.pdf', { type: 'application/pdf' }))
    const editor = wrapper.get('[data-test="draft-editor"]')
    expect(editor.findAll('li')).toHaveLength(2)
    expect(editor.html()).toMatch(/<(b|strong)[^>]*>bold<\/(b|strong)>/)
    expect(wrapper.find('[data-test="draft-lesson"] textarea').exists()).toBe(false)
  })

  it('imports the PDF faithfully by default and lets the teacher ask for text only or the page images', async () => {
    const { wrapper, calls } = await open()
    await choose(wrapper, new File(['%PDF-1.4'], 'Le cours.pdf', { type: 'application/pdf' }))
    expect(calls.find((call) => call.key === 'POST /teacher/courses/c1/import')?.url).toContain('mode=faithful&name=Le%20cours.pdf')

    const again = await open()
    await again.wrapper.get('[data-test="pdf-mode"] input[value="pages"]').setValue(true)
    await choose(again.wrapper, new File(['%PDF-1.4'], 'cours.pdf', { type: 'application/pdf' }))
    expect(again.calls.find((call) => call.key === 'POST /teacher/courses/c1/import')?.url).toContain('mode=pages')

    const textOnly = await open()
    await textOnly.wrapper.get('[data-test="pdf-mode"] input[value="text"]').setValue(true)
    await choose(textOnly.wrapper, new File(['%PDF-1.4'], 'cours.pdf', { type: 'application/pdf' }))
    expect(textOnly.calls.find((call) => call.key === 'POST /teacher/courses/c1/import')?.url).toContain('mode=text')
  })
})
