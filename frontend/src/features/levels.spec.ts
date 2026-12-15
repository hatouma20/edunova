import { describe, expect, it } from 'vitest'
import { catalog, fakeApi, session, visit } from '../test-utils'

const program = {
  tracks: [],
  subjects: [
    {
      code: 'math',
      outline: [
        { title: 'Pythagoras', language: 'en', lessons: ['The theorem'] },
        { title: 'Already published', language: 'en', lessons: ['One'] },
      ],
    },
    { code: 'physics', outline: [] },
  ],
}
const published = {
  id: 'c1',
  title: 'Already published',
  description: '',
  subject: 'math',
  level: 'b9',
  language: 'en',
  teacher_name: 'Sami',
}

describe('home page', () => {
  it('leads to each level from the seventh year to the baccalaureate', async () => {
    fakeApi({ 'GET /catalog': catalog })
    const { wrapper } = await visit('/')

    for (const code of ['b7', 'b8', 'b9', 's1', 's2', 's3', 's4']) {
      expect(wrapper.find(`main a[href="/levels/${code}"]`).exists(), code).toBe(true)
    }
    expect(wrapper.find('main a[href="/register"]').exists()).toBe(true)
  })

  it('sends a signed-in person to their own space instead of registration', async () => {
    fakeApi({ 'GET /auth/me': session('parent'), 'GET /catalog': catalog })
    const { wrapper } = await visit('/')

    expect(wrapper.find('main a[href="/register"]').exists()).toBe(false)
    expect(wrapper.find('main a[href="/dashboard"]').exists()).toBe(true)
  })
})

describe('level page', () => {
  it('shows published courses, what is being prepared, and teachers to contact', async () => {
    const calls = fakeApi({
      'GET /catalog': catalog,
      'GET /catalog/levels/b9': program,
      'GET /courses': [published],
    })
    const { wrapper } = await visit('/levels/b9')

    expect(wrapper.get('h1').text()).toBe('9th year')
    expect(calls.some((call) => call.url === '/api/v1/courses?level=b9')).toBe(true)
    expect(wrapper.find('a[href="/courses/c1"]').exists()).toBe(true)
    expect(wrapper.text()).toContain('Pythagoras')
    expect(wrapper.text()).toContain('The theorem')
    expect(wrapper.text().match(/Already published/g)).toHaveLength(1)
    expect(wrapper.find('a[href="/teachers?subject=physics&level=b9"]').exists()).toBe(true)
  })

  it('starts the teacher search with the subject and level of the link', async () => {
    const calls = fakeApi({
      'GET /catalog': catalog,
      'GET /teachers': { items: [], total: 0, page_size: 12 },
    })
    await visit('/teachers?subject=math&level=b9')

    const sent = calls.find((call) => call.key === 'GET /teachers')!
    expect(sent.url).toContain('subject=math')
    expect(sent.url).toContain('level=b9')
  })
})
