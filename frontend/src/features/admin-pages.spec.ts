import { describe, expect, it } from 'vitest'
import { fakeApi, session, visit } from '../test-utils'

const person = (id: string, name: string, role: string, active = true) => ({
  id, full_name: name, email: `${id}@example.com`, username: null, role, locale: 'fr', is_active: active, is_minor: false,
})

describe('admin users page', () => {
  it('filters by role and by search text through the server', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('admin'),
      'GET /admin/users': { items: [person('u2', 'Sami Ben Ali', 'teacher', false)], total: 1, page: 1, page_size: 20 },
    })
    const { wrapper } = await visit('/admin/users')

    expect(wrapper.text()).toContain('1 account(s)')
    expect(wrapper.text()).toContain('Sami Ben Ali')
    expect(wrapper.text()).toContain('Suspended')

    await wrapper.findAll('main button').find((button) => button.text() === 'Teacher')!.trigger('click')
    await wrapper.find('input[type="search"]').setValue('ben')
    await wrapper.find('form[role="search"]').trigger('submit')
    await new Promise((resolve) => setTimeout(resolve))

    const last = calls.filter((call) => call.key === 'GET /admin/users').at(-1)!
    expect(last.url).toContain('role=teacher')
    expect(last.url).toContain('q=ben')
  })
})
