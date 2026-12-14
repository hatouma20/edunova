import { describe, expect, it } from 'vitest'
import { catalog, failure, fakeApi, session, settle, teacher, visit } from '../test-utils'

const url = '/api/v1/teachers/t1/photo?v=abc'
const withPhoto = { ...teacher, photo_url: url }

function profileRoutes(profile: unknown, upload: unknown = { ...withPhoto, status: 'pending' }) {
  return fakeApi({
    'GET /auth/me': session('teacher'),
    'GET /catalog': catalog,
    'GET /teacher/profile': profile,
    'POST /teacher/profile/photo': upload,
    'DELETE /teacher/profile/photo': () => new Response(null, { status: 204 }),
  })
}

async function choose(wrapper: Awaited<ReturnType<typeof visit>>['wrapper'], chosen: File) {
  const input = wrapper.get('input[type="file"]')
  Object.defineProperty(input.element, 'files', { value: [chosen], configurable: true })
  await input.trigger('change')
  await settle()
}

const jpeg = () => new File(['x'], 'moi.jpg', { type: 'image/jpeg' })

describe('teacher photo', () => {
  it('is sent as it is, announces the review and keeps what is being typed', async () => {
    const calls = profileRoutes(teacher)
    const { wrapper } = await visit('/teacher/profile')
    const headline = wrapper.get('input[maxlength="120"]')
    await headline.setValue('Not saved yet')
    const chosen = jpeg()

    await choose(wrapper, chosen)

    const sent = calls.at(-1)!
    expect(sent.key).toBe('POST /teacher/profile/photo')
    expect(sent.body).toBe(chosen)
    expect(sent.headers['Content-Type']).toBe('image/jpeg')
    expect(wrapper.get(`img[src="${url}"]`).attributes('alt')).toBe('Sami Ben Ali')
    expect(wrapper.text()).toContain('Waiting for an administrator')
    expect((headline.element as HTMLInputElement).value).toBe('Not saved yet')
  })

  it('can be removed', async () => {
    profileRoutes(withPhoto)
    const { wrapper } = await visit('/teacher/profile')

    await wrapper.get('[data-test="remove-photo"]').trigger('click')
    await settle()

    expect(wrapper.find('img').exists()).toBe(false)
  })

  it('is not sent when too large, and a refusal is explained', async () => {
    const calls = profileRoutes(teacher, failure(422, 'image_too_small'))
    const { wrapper } = await visit('/teacher/profile')
    const big = jpeg()
    Object.defineProperty(big, 'size', { value: 6 * 1024 * 1024 })

    await choose(wrapper, big)
    expect(calls.some((call) => call.key.startsWith('POST'))).toBe(false)
    expect(wrapper.text()).toContain('5 MB')

    await choose(wrapper, jpeg())
    expect(wrapper.text()).toContain('200 pixels')
  })

  it('asks for a saved profile first', async () => {
    fakeApi({ 'GET /auth/me': session('teacher'), 'GET /catalog': catalog })
    const { wrapper } = await visit('/teacher/profile')

    expect(wrapper.find('input[type="file"]').exists()).toBe(false)
  })

  it('appears in the search, on the public page and in the review queue', async () => {
    fakeApi({
      'GET /auth/me': session('admin'),
      'GET /catalog': catalog,
      'GET /teachers': { items: [withPhoto], total: 1, page_size: 12 },
      'GET /teachers/t1': withPhoto,
      'GET /teachers/t1/slots': [],
      'GET /teachers/t1/reviews': [],
      'GET /admin/teachers': [{ ...withPhoto, status: 'pending' }],
    })

    for (const path of ['/teachers', '/teachers/t1', '/admin/profiles']) {
      const { wrapper } = await visit(path)
      expect(wrapper.find(`img[src="${url}"]`).exists(), path).toBe(true)
    }
  })
})
