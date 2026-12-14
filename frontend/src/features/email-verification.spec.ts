import { describe, expect, it } from 'vitest'
import { failure, fakeApi, session, settle, visit } from '../test-utils'

const account = (extra: object = {}) =>
  session('parent', { email: 'amal@example.com', email_verified: false, ...extra })
const enabled = { 'GET /auth/password-reset': { enabled: true } }
const accepted = () => new Response(null, { status: 202 })
const done = () => new Response(null, { status: 204 })

describe('e-mail address', () => {
  it('can be confirmed from the account page when mail is configured', async () => {
    const calls = fakeApi({
      'GET /auth/me': account(),
      'POST /auth/email/verification': accepted,
      ...enabled,
    })
    const { wrapper } = await visit('/account')
    expect(wrapper.text()).toContain('Not confirmed')

    await wrapper.get('[data-test="send-verification"]').trigger('click')
    await settle()

    expect(calls.at(-1)!.key).toBe('POST /auth/email/verification')
    expect(wrapper.text()).toContain('A link has been sent')
  })

  it('offers no link when mail is off, or once confirmed', async () => {
    fakeApi({ 'GET /auth/me': account() })
    const off = await visit('/account')
    expect(off.wrapper.find('[data-test="send-verification"]').exists()).toBe(false)

    fakeApi({ 'GET /auth/me': account({ email_verified: true }), ...enabled })
    const confirmed = await visit('/account')
    expect(confirmed.wrapper.find('[data-test="send-verification"]').exists()).toBe(false)
    expect(confirmed.wrapper.text()).not.toContain('Not confirmed')
  })

  it('can be corrected with the password', async () => {
    const calls = fakeApi({
      'GET /auth/me': account({ email_verified: true }),
      'POST /auth/email': done,
    })
    const { wrapper } = await visit('/account')

    await wrapper.get('[data-test="email-form"] input[type="email"]').setValue('New@Example.com')
    await wrapper.get('[data-test="email-form"] input[type="password"]').setValue('Tr3s-long-secret')
    await wrapper.get('[data-test="email-form"]').trigger('submit')
    await settle()

    expect(calls.at(-1)!.body).toEqual({ email: 'New@Example.com', password: 'Tr3s-long-secret' })
    expect(wrapper.text()).toContain('new@example.com')
    expect(wrapper.text()).toContain('Not confirmed')
  })

  it('shows nothing about e-mail to a child account', async () => {
    fakeApi({ 'GET /auth/me': session('student', { email: null, username: 'yassine' }) })
    const { wrapper } = await visit('/account')

    expect(wrapper.find('[data-test="email-form"]').exists()).toBe(false)
  })

  it('is confirmed by the link, after logging in', async () => {
    fakeApi({})
    const anonymous = await visit('/verify-email#token=abc123def456')
    expect(anonymous.router.currentRoute.value.query.next).toBe(
      '/verify-email#token=abc123def456',
    )

    const calls = fakeApi({ 'GET /auth/me': account(), 'POST /auth/email/verify': done })
    const { wrapper } = await visit('/verify-email#token=abc123def456')
    await wrapper.get('[data-test="verify"]').trigger('click')
    await settle()

    expect(calls.at(-1)!.body).toEqual({ token: 'abc123def456' })
    expect(wrapper.text()).toContain('Your address is confirmed')
  })

  it('explains a link that is no longer valid', async () => {
    fakeApi({
      'GET /auth/me': account(),
      'POST /auth/email/verify': failure(400, 'verification_link_invalid'),
    })
    const { wrapper } = await visit('/verify-email#token=abc123def456')

    await wrapper.get('[data-test="verify"]').trigger('click')
    await settle()

    expect(wrapper.text()).toContain('no longer valid')
  })
})
