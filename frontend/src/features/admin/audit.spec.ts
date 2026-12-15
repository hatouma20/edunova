import { describe, expect, it } from 'vitest'
import { fakeApi, session, visit } from '../../test-utils'

describe('activity log', () => {
  it('shows who did what, translating known actions and keeping unknown ones', async () => {
    fakeApi({
      'GET /auth/me': session('admin'),
      'GET /admin/audit': {
        items: [
          { id: 2, action: 'admin.profile_approved', actor_name: 'Karim Admin', target_name: 'Sami Ben Ali', created_at: new Date().toISOString() },
          { id: 1, action: 'something.new', actor_name: null, target_name: null, created_at: new Date().toISOString() },
        ],
        total: 2, page: 1, page_size: 30,
      },
    })
    const { wrapper } = await visit('/admin/audit')

    expect(wrapper.text()).toContain('Teacher profile approved')
    expect(wrapper.text()).toContain('by Karim Admin')
    expect(wrapper.text()).toContain('on Sami Ben Ali')
    expect(wrapper.text()).toContain('something.new')
    expect(wrapper.text()).toContain('by the system')
  })

  it('is closed to other roles', async () => {
    fakeApi({ 'GET /auth/me': session('teacher') })
    const { router } = await visit('/admin/audit')
    expect(router.currentRoute.value.path).toBe('/')
  })
})
