import { describe, expect, it } from 'vitest'
import { fakeApi, session, settle, visit } from '../test-utils'

const user = (id: string, full_name: string, role: string) => ({
  id,
  full_name,
  role,
  email: `${id}@example.com`,
  username: null,
  locale: 'en',
  is_active: true,
  is_minor: false,
})

describe('forgotten password', () => {
  it('keeps the person on their account until the temporary password is replaced', async () => {
    fakeApi({
      'GET /auth/me': session('student', { must_change_password: true }),
      'POST /auth/password': () => new Response(null, { status: 204 }),
    })
    const { wrapper, router } = await visit('/my/courses')

    expect(router.currentRoute.value.path).toBe('/account')
    expect(wrapper.text()).toContain('temporary password')

    const [current, next] = wrapper.findAll('input[type="password"]')
    await current.setValue('abcd2345efgh')
    await next.setValue('Mon-nouveau-secret-1')
    await wrapper.get('main form').trigger('submit')
    await settle()

    await router.push('/games')
    expect(router.currentRoute.value.path).toBe('/games')
  })

  it('tells the person who to ask', async () => {
    fakeApi({})
    const { wrapper } = await visit('/login')

    expect(wrapper.text()).toContain('Forgot your password?')
  })

  it('lets an administrator create a temporary one, after a confirmation', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('super_admin'),
      'GET /admin/users': {
        items: [user('u1', 'Me', 'super_admin'), user('u2', 'Sami', 'teacher')],
        total: 2,
        page_size: 20,
      },
      'POST /admin/users/u2/password': { password: 'abcd2345efgh' },
    })
    const { wrapper } = await visit('/admin/users')

    expect(wrapper.find('[data-test="reset-u1"]').exists()).toBe(false)
    await wrapper.get('[data-test="reset-u2"]').trigger('click')
    expect(calls.some((call) => call.key.endsWith('/password'))).toBe(false)

    await wrapper.get('[data-test="confirm-reset-u2"]').trigger('click')
    await settle()

    expect(wrapper.get('[data-test="temporary-password"]').text()).toContain('abcd2345efgh')
  })
})
