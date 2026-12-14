import { describe, expect, it, vi } from 'vitest'
import { fakeApi, session, settle, visit } from '../test-utils'

describe('account deletion', () => {
  it('asks a parent for their password and warns that the children go too', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('parent'),
      'POST /auth/delete-account': () => new Response(null, { status: 204 }),
      'POST /auth/logout': () => new Response(null, { status: 204 }),
    })
    const { wrapper, router } = await visit('/account')

    await wrapper.get('[data-test="delete-account"]').trigger('click')
    expect(wrapper.text()).toContain('accounts of your children')
    await wrapper.get('[data-test="delete-form"] input').setValue('my-long-password')
    await wrapper.get('[data-test="delete-form"]').trigger('submit')
    await settle()

    const sent = calls.find((call) => call.key === 'POST /auth/delete-account')
    expect(sent?.body).toEqual({ password: 'my-long-password' })
    // La page d'accueil se charge à la demande : attendre la navigation, pas un délai fixe.
    await vi.waitFor(() => expect(router.currentRoute.value.path).toBe('/'))
  })

  it('sends teachers and pupils under age to the right person', async () => {
    fakeApi({ 'GET /auth/me': session('teacher') })
    const teacher = await visit('/account')
    expect(teacher.wrapper.find('[data-test="delete-account"]').exists()).toBe(false)
    expect(teacher.wrapper.text()).toContain('ask the administrator')

    fakeApi({ 'GET /auth/me': session('student', { is_minor: true }) })
    const child = await visit('/account')
    expect(child.wrapper.find('[data-test="delete-account"]').exists()).toBe(false)
    expect(child.wrapper.text()).toContain('ask your parent')
  })

  it('shows an administrator what disappears before deleting a teacher', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('super_admin'),
      'GET /admin/users': {
        items: [{ id: 'u2', full_name: 'Sami', role: 'teacher', email: 's@example.com', is_active: true }],
        total: 1,
        page_size: 20,
      },
      'GET /admin/users/u2/deletion': { courses: 3, students: 12, bookings: 2 },
      'DELETE /admin/users/u2': () => new Response(null, { status: 204 }),
    })
    const { wrapper } = await visit('/admin/users')

    await wrapper.get('[data-test="delete-u2"]').trigger('click')
    await settle()
    expect(wrapper.text()).toContain('3 courses, 12 enrolled pupils, 2 upcoming sessions')
    expect(calls.some((call) => call.key.startsWith('DELETE'))).toBe(false)

    await wrapper.get('[data-test="confirm-delete-u2"]').trigger('click')
    await settle()
    expect(calls.some((call) => call.key === 'DELETE /admin/users/u2')).toBe(true)
  })
})
