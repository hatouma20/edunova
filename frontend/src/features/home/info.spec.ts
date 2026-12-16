import { describe, expect, it } from 'vitest'
import { fakeApi, visit } from '../../test-utils'

describe('information pages', () => {
  it.each([
    ['/help', 'How do I create an account?'],
    ['/contact', 'A problem with your account'],
    ['/terms', 'Accounts'],
    ['/privacy', 'No advertising or trackers'],
  ])('%s explains the platform without inventing a contact address', async (path, text) => {
    fakeApi({})
    const { wrapper } = await visit(path)

    expect(wrapper.text()).toContain(text)
    expect(wrapper.find('a[href^="mailto:"]').exists()).toBe(false)
  })

  it('is reachable from the footer of the home page', async () => {
    fakeApi({})
    const { wrapper } = await visit('/')

    for (const path of ['/about', '/help', '/contact', '/terms', '/privacy']) {
      expect(wrapper.find(`footer a[href="${path}"]`).exists(), path).toBe(true)
    }
  })
})
