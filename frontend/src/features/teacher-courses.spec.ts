import { describe, expect, it } from 'vitest'
import { catalog, fakeApi, session, visit } from '../test-utils'

const course = (id: string, title: string, status: 'draft' | 'published') => ({
  id,
  title,
  description: '',
  subject: 'math',
  level: 'b9',
  language: 'fr',
  status,
  teacher_name: 'Sami',
  lessons: [],
})
const many = Array.from({ length: 35 }, (_, index) => course(`m${index}`, `Cours ${index}`, 'draft'))

const open = async (courses: object[]) => {
  fakeApi({ 'GET /auth/me': session('teacher'), 'GET /catalog': catalog, 'GET /teacher/courses': courses })
  return (await visit('/teacher/courses')).wrapper
}
const titles = (wrapper: Awaited<ReturnType<typeof open>>) =>
  wrapper.findAll('a[href^="/teacher/courses/"]').map((link) => link.text())

describe('teacher course list', () => {
  it('counts the courses by status', async () => {
    const wrapper = await open([course('a', 'Fractions', 'published'), course('b', 'Decimals', 'draft'), course('c', 'Powers', 'draft')])

    expect(wrapper.text()).toContain('3 courses')
    const chips = wrapper.findAll('main button[aria-pressed]').map((button) => button.text())
    expect(chips).toEqual(['All 3', 'Published 1', 'Draft 2'])
  })

  it('filters by status and by words in the title', async () => {
    const wrapper = await open([course('a', 'Fractions', 'published'), course('b', 'Decimals', 'draft'), course('c', 'Powers', 'draft')])

    await wrapper.findAll('main button[aria-pressed]')[2].trigger('click')
    expect(titles(wrapper)).toEqual(['Decimals', 'Powers'])

    await wrapper.get('input[type="search"]').setValue('pow')
    expect(titles(wrapper)).toEqual(['Powers'])

    await wrapper.get('input[type="search"]').setValue('nothing')
    expect(wrapper.text()).toContain('No course matches your search.')
  })

  it('shows a long list by pages', async () => {
    const wrapper = await open(many)

    expect(titles(wrapper)).toHaveLength(30)
    const more = wrapper.findAll('button').find((button) => button.text() === 'Show more')!
    await more.trigger('click')
    expect(titles(wrapper)).toHaveLength(35)
    expect(wrapper.findAll('button').some((button) => button.text() === 'Show more')).toBe(false)
  })
})
