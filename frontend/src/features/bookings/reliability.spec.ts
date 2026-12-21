import { describe, expect, it } from 'vitest'
import { fakeApi, session, settle, visit } from '../../test-utils'

const hour = 3_600_000
const iso = (offset: number) => new Date(Date.now() + offset * hour).toISOString()
const slot = (extra: Record<string, unknown> = {}) => ({ id: 'sl1', starts_at: iso(24), ends_at: iso(25), capacity: 2, remaining: 2, mode: 'online', meeting_url: 'https://meet.example.org/EduNova-abc', ...extra })
const booking = (extra: Record<string, unknown> = {}) => ({
  id: 'b1', slot_id: 'sl1', status: 'confirmed', starts_at: iso(24), ends_at: iso(25), mode: 'online', price_millimes: 30000,
  teacher_id: 't1', teacher_name: 'Sami', student_id: 's1', student_name: 'Amal', reviewed: false, ...extra,
})

describe('reliable slots and lessons', () => {
  it('asks twice before cancelling a slot, then tells that families are warned', async () => {
    const calls = fakeApi({ 'GET /auth/me': session('teacher'), 'GET /teacher/slots': [slot({ remaining: 1 })], 'DELETE /teacher/slots/sl1': new Response(null, { status: 204 }) })
    const { wrapper } = await visit('/teacher/slots')

    expect(wrapper.get('[data-test="booked"]').text()).toContain('1')
    await wrapper.get('[data-test="remove-slot"]').trigger('click')
    expect(calls.some((call) => call.key === 'DELETE /teacher/slots/sl1')).toBe(false)
    expect(wrapper.text()).toContain('Booked students and parents are told')
    await wrapper.get('[data-test="remove-slot"]').trigger('click')
    await settle()
    expect(calls.some((call) => call.key === 'DELETE /teacher/slots/sl1')).toBe(true)
  })

  it('keeps a slot in progress in the list, with its link and the cancel button but no edit button', async () => {
    fakeApi({ 'GET /auth/me': session('teacher'), 'GET /teacher/slots': [slot({ starts_at: iso(-0.2), ends_at: iso(0.8) })] })
    const { wrapper } = await visit('/teacher/slots')

    expect(wrapper.get('[data-test="in-progress"]').text()).toBe('In progress')
    expect(wrapper.find('[data-test="edit-slot"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="remove-slot"]').exists()).toBe(true)
    expect((wrapper.get('[data-test="meeting-url"]').element as HTMLInputElement).value).toContain('EduNova-abc')
  })

  it('keeps a lesson in progress under « Upcoming », with its join button', async () => {
    fakeApi({ 'GET /auth/me': session('student', { birth_date: '2000-01-01' }), 'GET /bookings': [booking({ starts_at: iso(-0.2), ends_at: iso(0.8), meeting_url: 'https://meet.example.org/EduNova-abc' })] })
    const { wrapper } = await visit('/bookings')

    expect(wrapper.get('[data-test="join-meeting"]').attributes('href')).toContain('EduNova-abc')
    expect(wrapper.text()).toContain('Upcoming (1)')
    expect(wrapper.text()).toContain('Past (0)')
  })

  it('asks twice before a family cancels a lesson', async () => {
    const calls = fakeApi({ 'GET /auth/me': session('student', { birth_date: '2000-01-01' }), 'GET /bookings': [booking()], 'POST /bookings/b1/cancel': booking({ status: 'cancelled' }) })
    const { wrapper } = await visit('/bookings')

    await wrapper.get('[data-test="cancel-booking"]').trigger('click')
    expect(calls.some((call) => call.key === 'POST /bookings/b1/cancel')).toBe(false)
    await wrapper.get('[data-test="cancel-booking"]').trigger('click')
    await settle()
    expect(calls.some((call) => call.key === 'POST /bookings/b1/cancel')).toBe(true)
  })
})
