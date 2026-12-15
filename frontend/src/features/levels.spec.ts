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

  it('shows published courses and the best-rated teachers only when there are some', async () => {
    const teacher = { id: 't1', full_name: 'Sami Hamdi', headline: '', bio: '', diplomas: '', experience_years: 3, subjects: ['math'], levels: ['b9'], languages: ['fr'], price_millimes: 0, mode: 'online', governorate: null, video_url: null, photo_url: null, status: 'approved', rating: 4.8, review_count: 5 }
    fakeApi({
      'GET /catalog': catalog,
      'GET /courses': [{ ...published, lessons: [{ id: 'l1', title: 'One' }] }],
      'GET /teachers': { items: [{ ...teacher, id: 't0', full_name: 'Zied Low', rating: 3.1 }, teacher], total: 2, page: 1, page_size: 12 },
    })
    const { wrapper } = await visit('/')

    expect(wrapper.find('main a[href="/courses/c1"]').exists()).toBe(true)
    const text = wrapper.text()
    expect(text.indexOf('Sami Hamdi')).toBeGreaterThan(-1)
    expect(text.indexOf('Sami Hamdi')).toBeLessThan(text.indexOf('Zied Low'))
    expect(wrapper.text()).toContain('★ 4.8')
  })

  it('says so while there are no courses or teachers yet', async () => {
    fakeApi({ 'GET /catalog': catalog, 'GET /courses': [], 'GET /teachers': { items: [], total: 0, page: 1, page_size: 12 } })
    const { wrapper } = await visit('/')

    expect(wrapper.find('main a[href^="/courses/"]').exists()).toBe(false)
    expect(wrapper.text()).toContain('The first courses will be published soon.')
    expect(wrapper.text()).toContain('Verified profiles will appear here.')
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
