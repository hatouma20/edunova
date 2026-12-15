import { describe, expect, it } from 'vitest'
import { catalog, fakeApi, session, slot, teacher, visit } from '../test-utils'

const rated = { ...teacher, rating: 4.5, review_count: 12 }

describe('teacher search cards', () => {
  it('show initials without a photo, the subjects, the rating and the price', async () => {
    fakeApi({
      'GET /auth/me': session('student'),
      'GET /catalog': catalog,
      'GET /teachers': { items: [rated], total: 1, page_size: 12 },
    })
    const { wrapper } = await visit('/teachers')

    const card = wrapper.get('main ul li')
    expect(card.get('a[href="/teachers/t1"]').text()).toBe('Sami Ben Ali')
    expect(card.text()).toContain('SB')
    expect(card.text()).toContain('Mathematics')
    expect(card.text()).toContain('4.5 (12)')
    expect(card.text()).toContain('30.000')
    expect(card.find('img').exists()).toBe(false)
  })
})

describe('teacher profile page', () => {
  const routes = (reviews: object[]) => ({
    'GET /auth/me': session('student'),
    'GET /catalog': catalog,
    'GET /teachers/t1': rated,
    'GET /teachers/t1/reviews': reviews,
    'GET /teachers/t1/slots': [slot],
  })

  it('presents the teacher, the slots to book and the reviews', async () => {
    fakeApi(routes([{ rating: 5, comment: 'Very clear.' }]))
    const { wrapper } = await visit('/teachers/t1')

    expect(wrapper.get('h1').text()).toBe('Sami Ben Ali')
    expect(wrapper.text()).toContain('9th year')
    expect(wrapper.text()).toContain('4.5 (12)')
    expect(wrapper.text()).toContain('Very clear.')
    expect(wrapper.find('[data-test="book"]').exists()).toBe(true)
  })

  it('does not show a rating before the first review', async () => {
    fakeApi({ ...routes([]), 'GET /teachers/t1': { ...teacher, rating: null, review_count: 0 } })
    const { wrapper } = await visit('/teachers/t1')

    expect(wrapper.text()).toContain('No review yet.')
    expect(wrapper.text()).not.toContain('★ null')
  })
})
