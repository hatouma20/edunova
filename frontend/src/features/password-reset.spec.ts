import { describe, expect, it } from 'vitest'
import { failure, fakeApi, session, settle, visit } from '../test-utils'

const enabled = { 'GET /auth/password-reset': { enabled: true } }
const accepted = () => new Response(null, { status: 202 })
const done = () => new Response(null, { status: 204 })

describe('password reset by e-mail', () => {
  it('is offered on the login page only when mail is configured', async () => {
    fakeApi(enabled)
    const offered = await visit('/login')
    expect(offered.wrapper.find('a[href="/forgot-password"]').exists()).toBe(true)

    fakeApi({ 'GET /auth/password-reset': { enabled: false } })
    const hidden = await visit('/login')
    expect(hidden.wrapper.find('a[href="/forgot-password"]').exists()).toBe(false)
    expect(hidden.wrapper.text()).toContain('Ask the administrator')
  })

  it('asks for the address and never says whether an account exists', async () => {
    const calls = fakeApi({ ...enabled, 'POST /auth/password-reset': accepted })
    const { wrapper } = await visit('/forgot-password')

    await wrapper.get('input[type="email"]').setValue('amal@example.com')
    await wrapper.get('main form').trigger('submit')
    await settle()

    expect(calls.at(-1)!.body).toEqual({ email: 'amal@example.com' })
    expect(wrapper.text()).toContain('If an account uses this address')
  })

  it('sets the new password with the token of the link, then offers to log in', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('parent'),
      'POST /auth/password-reset/confirm': done,
      'POST /auth/logout': done,
    })
    const { wrapper } = await visit('/reset-password#token=abc123def456')

    await wrapper.get('input[type="password"]').setValue('Mon-nouveau-secret-1')
    await wrapper.get('main form').trigger('submit')
    await settle()

    const sent = calls.find((call) => call.key === 'POST /auth/password-reset/confirm')!
    expect(sent.body).toEqual({ token: 'abc123def456', new_password: 'Mon-nouveau-secret-1' })
    expect(wrapper.text()).toContain('Your password has been changed')
    expect(wrapper.find('main a[href="/login"]').exists()).toBe(true)
  })

  it('explains a link that is no longer valid', async () => {
    fakeApi({ 'POST /auth/password-reset/confirm': failure(400, 'reset_link_invalid') })
    const { wrapper } = await visit('/reset-password#token=abc123def456')

    await wrapper.get('input[type="password"]').setValue('Mon-nouveau-secret-1')
    await wrapper.get('main form').trigger('submit')
    await settle()

    expect(wrapper.text()).toContain('no longer valid')
  })
})
