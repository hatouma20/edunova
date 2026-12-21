import { describe, expect, it } from 'vitest'
import { fakeApi, session, settle, visit } from '../../test-utils'

const paper = {
  lessons: [
    { title: 'Exercice 1', content: 'Calculer $2x+3=7$.' },
    { title: 'Partie 1', content: 'Un texte sans titre.' },
  ],
  truncated: false,
}

async function open(extra: Record<string, unknown> = {}) {
  const calls = fakeApi({
    'GET /auth/me': session('teacher'),
    'GET /teacher/ai': { enabled: false, ready: false },
    'POST /teacher/courses/c1/import': paper,
    ...extra,
  })
  const { wrapper } = await visit('/teacher/courses/c1/assessments/new')
  return { wrapper, calls }
}

async function choose(wrapper: Awaited<ReturnType<typeof open>>['wrapper'], file: File) {
  const input = wrapper.get('[data-test="import-exam-file"]')
  Object.defineProperty(input.element, 'files', { value: [file], configurable: true })
  await input.trigger('change')
  await settle()
}

describe('importing an exam paper', () => {
  it('turns the document into written questions, as it is, ready to edit', async () => {
    const { wrapper, calls } = await open()

    await choose(wrapper, new File(['%PDF-1.4'], 'Devoir.pdf', { type: 'application/pdf' }))

    const call = calls.find((c) => c.key === 'POST /teacher/courses/c1/import')
    expect(call?.url).toContain('target=question')
    // La question vierge du formulaire laisse la place aux deux parties du document.
    expect(wrapper.findAll('fieldset.card')).toHaveLength(2)
    expect(wrapper.get('[data-test="imported"]').text()).toContain('2')
    const texts = wrapper.findAll('[data-test="inline-editor"]').map((field) => field.text())
    expect(texts.some((text) => text.includes('Exercice 1'))).toBe(true)
    // Un titre inventé par l'import (« Partie 1 ») n'est pas ajouté devant la question.
    expect(texts.some((text) => text.includes('Partie 1'))).toBe(false)
    expect(texts.some((text) => text.includes('Un texte sans titre.'))).toBe(true)
    // Rien n'est enregistré avant que l'enseignant le décide.
    expect(calls.filter((c) => c.key.startsWith('POST')).map((c) => c.key)).toEqual(['POST /teacher/courses/c1/import'])
  })

  it('refuses a document over 30 MB before sending it', async () => {
    const { wrapper, calls } = await open()

    await choose(wrapper, new File([new Uint8Array(30 * 1024 * 1024 + 1)], 'gros.pdf', { type: 'application/pdf' }))

    expect(calls.some((c) => c.key === 'POST /teacher/courses/c1/import')).toBe(false)
    expect(wrapper.find('[role="alert"]').exists()).toBe(true)
  })
})
