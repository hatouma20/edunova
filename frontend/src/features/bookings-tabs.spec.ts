import { describe, expect, it } from 'vitest'
import { fakeApi, session, visit } from '../test-utils'

const day = 86_400_000
const booking = (id: string, offset: number, status: string, teacher_name: string) => ({
  id, status, starts_at: new Date(Date.now() + offset * day).toISOString(), ends_at: new Date(Date.now() + offset * day + 3_600_000).toISOString(),
  mode: 'online', price_millimes: 30000, teacher_id: 't1', teacher_name, student_id: 's1', student_name: 'Amal', reviewed: false,
})

describe('bookings page', () => {
  it('sorts sessions into upcoming, past and cancelled tabs', async () => {
    fakeApi({
      'GET /auth/me': session('student', { birth_date: '2000-01-01' }),
      'GET /bookings': [
        booking('b1', 5, 'confirmed', 'Prochaine'),
        booking('b2', -5, 'confirmed', 'Ancienne'),
        booking('b3', 2, 'cancelled', 'Annulée'),
      ],
    })
    const { wrapper } = await visit('/bookings')
    const tab = (name: string) => wrapper.findAll('main button').find((button) => button.text().startsWith(name))!

    expect(wrapper.text()).toContain('Prochaine')
    expect(wrapper.text()).not.toContain('Ancienne')
    expect(tab('Past').text()).toContain('(1)')

    await tab('Past').trigger('click')
    expect(wrapper.text()).toContain('Ancienne')
    expect(wrapper.text()).not.toContain('Prochaine')

    await tab('Cancelled').trigger('click')
    expect(wrapper.text()).toContain('Annulée')
  })
})
