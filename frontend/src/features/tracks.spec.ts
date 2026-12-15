import { describe, expect, it } from 'vitest'
import { catalog, fakeApi, session, settle, visit } from '../test-utils'

const withTracks = {
  ...catalog,
  levels: [...catalog.levels, { code: 's3', ar: 'الثالثة ثانوي', fr: '3ème', en: '3rd year' }],
  tracks: [
    { code: 'letters', ar: 'الآداب', fr: 'Lettres', en: 'Letters' },
    { code: 'technical', ar: 'العلوم التقنية', fr: 'Sciences techniques', en: 'Technical sciences' },
  ],
  level_tracks: { s3: ['letters', 'technical'] },
}
const program = { tracks: ['letters', 'technical'], subjects: [{ code: 'math', outline: [] }] }

describe('level page with tracks', () => {
  it('offers the common core and each track, and asks for the chosen track', async () => {
    const calls = fakeApi({
      'GET /catalog': withTracks,
      'GET /catalog/levels/s3': program,
      'GET /courses': [],
    })
    const { wrapper } = await visit('/levels/s3?track=letters')

    const tabs = wrapper.get('nav[aria-label="Tracks"]').findAll('a')
    expect(tabs.map((tab) => tab.text())).toEqual(['Common core', 'Letters', 'Technical sciences'])
    expect(wrapper.get('[aria-current="true"]').text()).toBe('Letters')
    expect(calls.some((call) => call.url === '/api/v1/catalog/levels/s3?track=letters')).toBe(true)
    expect(calls.some((call) => call.url === '/api/v1/courses?level=s3&track=letters')).toBe(true)
  })

  it('has no tabs for a year without tracks', async () => {
    fakeApi({
      'GET /catalog': withTracks,
      'GET /catalog/levels/b9': { tracks: [], subjects: [] },
      'GET /courses': [],
    })
    const { wrapper } = await visit('/levels/b9')

    expect(wrapper.find('nav[aria-label="Tracks"]').exists()).toBe(false)
  })
})

describe('course catalogue', () => {
  it('shows the track filter only for a level that has tracks', async () => {
    const calls = fakeApi({ 'GET /catalog': withTracks, 'GET /courses': [] })
    const { wrapper } = await visit('/courses')
    expect(wrapper.text()).not.toContain('All tracks')

    const level = wrapper.findAll('select')[1]!
    await level.setValue('s3')
    await settle()
    expect(wrapper.text()).toContain('All tracks')

    await wrapper.findAll('select')[2]!.setValue('technical')
    await settle()
    expect(calls.at(-1)!.url).toContain('level=s3')
    expect(calls.at(-1)!.url).toContain('track=technical')

    await level.setValue('b9')
    await settle()
    expect(calls.at(-1)!.url).not.toContain('track=')
  })
})

describe('course form', () => {
  it('sends the track of the level, or none', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /catalog': withTracks,
      'GET /teacher/courses': [],
      'POST /teacher/courses': {},
    })
    const { wrapper } = await visit('/teacher/courses')
    const form = wrapper.get('form')
    await form.get('input').setValue('Algèbre')
    const [subject, level] = form.findAll('select')
    await subject!.setValue('math')
    await level!.setValue('b9')
    expect(form.findAll('select')).toHaveLength(3) // pas de filière en 9e

    await level!.setValue('s3')
    await form.findAll('select')[2]!.setValue('technical')
    await form.trigger('submit')
    await settle()

    const sent = calls.find((call) => call.key === 'POST /teacher/courses')!
    expect(sent.body).toMatchObject({ level: 's3', track: 'technical' })
  })
})
