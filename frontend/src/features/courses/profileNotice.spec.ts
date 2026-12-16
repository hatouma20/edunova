import { describe, expect, it } from 'vitest'
import { catalog, fakeApi, session, visit } from '../../test-utils'

const course = { id: 'c1', title: 'Fractions', description: '', subject: 'math', level: 'b9', language: 'en', status: 'draft', lessons: [] }

async function open(profile: unknown, status = course.status) {
  fakeApi({
    'GET /auth/me': session('teacher'),
    'GET /catalog': catalog,
    'GET /teacher/courses': [{ ...course, status }],
    'GET /teacher/courses/c1/students': [],
    'GET /teacher/courses/c1/assessments': [],
    'GET /teacher/ai': { enabled: false, ready: false },
    ...(profile ? { 'GET /teacher/profile': profile } : {}),
  })
  return (await visit('/teacher/courses/c1')).wrapper
}

describe('course editor and the teacher profile', () => {
  it('explains why a draft cannot be published while the profile awaits validation', async () => {
    const wrapper = await open({ status: 'pending' })
    expect(wrapper.get('[data-test="profile-notice"]').text()).toContain('awaiting approval')
    expect(wrapper.get('[data-test="profile-notice"] a').attributes('href')).toBe('/teacher/profile')
  })

  it('invites a teacher without any profile to create one', async () => {
    const wrapper = await open(null)
    expect(wrapper.get('[data-test="profile-notice"]').text()).toContain('Complete your teacher profile')
  })

  it('shows nothing once the profile is approved', async () => {
    const wrapper = await open({ status: 'approved' })
    expect(wrapper.find('[data-test="profile-notice"]').exists()).toBe(false)
  })

  it('shows nothing for a course that is already published', async () => {
    const wrapper = await open({ status: 'pending' }, 'published')
    expect(wrapper.find('[data-test="profile-notice"]').exists()).toBe(false)
  })
})
