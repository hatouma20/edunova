import { describe, expect, it, vi } from 'vitest'
import { fakeApi, session, visit } from '../test-utils'

const certificate = {
  id: '7f3a1c2e-0000-4000-8000-000000000001',
  student_name: 'Amal Trabelsi',
  course_title: 'Fractions',
  teacher_name: 'Sami Ben Ali',
  issued_at: '2027-01-05T23:30:00Z',
}

describe('certificates', () => {
  it('are listed on the progress page', async () => {
    fakeApi({
      'GET /auth/me': session('student'),
      'GET /my/courses': [],
      'GET /my/certificates': [certificate],
    })
    const { wrapper } = await visit('/my/courses')

    const link = wrapper.get(`a[href="/certificates/${certificate.id}"]`)
    expect(link.text()).toContain('Fractions')
    expect(link.text()).toContain('Amal Trabelsi')
  })

  it('can be printed and says it is not an official diploma', async () => {
    fakeApi({ 'GET /auth/me': session('student'), [`GET /certificates/${certificate.id}`]: certificate })
    const print = vi.fn()
    vi.stubGlobal('print', print)
    const { wrapper } = await visit(`/certificates/${certificate.id}`)

    const text = wrapper.get('article').text()
    expect(text).toContain('Amal Trabelsi')
    expect(text).toContain('Fractions')
    expect(text).toContain('Sami Ben Ali')
    expect(text).toContain('6 January 2027') // le jour à Tunis
    expect(text).toContain('not an official diploma')
    await wrapper.get('[data-test="print"]').trigger('click')
    expect(print).toHaveBeenCalled()
  })
})
