import { afterEach, describe, expect, it, vi } from 'vitest'
import { api } from './client'

afterEach(() => vi.unstubAllGlobals())

describe('api client', () => {
  it('turns a 413 from the web server (no JSON body) into "file too large"', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response('<html>413</html>', { status: 413 })))
    await expect(api('POST', '/resources/files', new Blob(['%PDF-'], { type: 'application/pdf' }))).rejects.toMatchObject({ code: 'resource_too_large', status: 413 })
  })

  it('keeps the code sent by the API', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => Response.json({ error: { code: 'profile_not_approved' } }, { status: 403 })))
    await expect(api('GET', '/x')).rejects.toMatchObject({ code: 'profile_not_approved' })
  })
})
