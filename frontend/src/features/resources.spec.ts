import { describe, expect, it } from 'vitest'
import { catalog, fakeApi, session, settle, visit } from '../test-utils'

const video = {
  id: 'v1', kind: 'video', title: 'Equations in video', description: null, subject: 'math', level: 'b9', size: null,
  url: 'https://videos.example/watch?v=1', author_name: 'Sami', by_admin: false, hidden: false, mine: false, created_at: '2026-12-01T10:00:00Z',
}
const book = {
  id: 'r1', kind: 'book', title: 'Maths handbook', description: 'All you need', subject: 'math', level: 'b9', size: 204_800,
  url: null, author_name: 'Admin', by_admin: true, hidden: false, mine: false, created_at: '2026-12-02T10:00:00Z',
}
const page = (items: unknown[]) => ({ items, total: items.length, page: 1, page_size: 12, counts: { document: 0, book: 1, video: 1 } })

describe('library', () => {
  it('shows a student only their own class, with videos opening outside and books downloading', async () => {
    fakeApi({
      'GET /auth/me': session('student', { level: 'b9' }),
      'GET /catalog': catalog,
      'GET /resources': page([video, book]),
    })
    const { wrapper } = await visit('/library')

    expect(wrapper.text()).toContain('Level: 9th year (automatic)')
    expect(wrapper.text()).toContain('Equations in video')
    expect(wrapper.text()).toContain('Maths handbook')
    expect(wrapper.text()).toContain('★ Administration')
    expect(wrapper.text()).toContain('Videos · 1')
    // Pas de choix de niveau : la classe est imposée.
    expect(wrapper.findAll('form')[0]!.findAll('select')).toHaveLength(2) // matière et éditeur, pas le niveau
    const watch = wrapper.get('a[href="https://videos.example/watch?v=1"]')
    expect(watch.attributes('target')).toBe('_blank')
    expect(watch.attributes('rel')).toContain('noopener')
    expect(wrapper.get('a[href="/api/v1/resources/r1/file"]').attributes('download')).toBeDefined()
    // Le PDF se lit aussi dans le navigateur, sans passer par le téléchargement.
    const read = wrapper.get('a[href="/api/v1/resources/r1/file?view=true"]')
    expect(read.attributes('target')).toBe('_blank')
    expect(read.attributes('download')).toBeUndefined()
    // La couverture est la première page du PDF ; sans elle (erreur), la couverture générique reste.
    const cover = wrapper.get('img[src="/api/v1/resources/r1/cover"]')
    await cover.trigger('error')
    expect(wrapper.find('img[src="/api/v1/resources/r1/cover"]').exists()).toBe(false)
  })

  it('asks a student without a class to pick one, then saves it', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('student'),
      'GET /catalog': catalog,
      'GET /resources': page([]),
      'PATCH /auth/me': session('student', { level: 'b9' }),
    })
    const { wrapper } = await visit('/library')
    await wrapper.get('select[required]').setValue('b9')
    await wrapper.get('form button').trigger('click')
    await wrapper.findAll('form')[0]!.trigger('submit')
    await settle()

    expect(calls.find((call) => call.key === 'PATCH /auth/me')?.body).toEqual({ level: 'b9' })
    expect(wrapper.text()).toContain('Level: 9th year (automatic)')
  })

  it('lets an administrator hide a teacher\'s content', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('admin'),
      'GET /catalog': catalog,
      'GET /resources': page([video]),
      'POST /resources/v1/hidden': { ...video, hidden: true },
    })
    const { wrapper } = await visit('/library')
    await wrapper.get('[data-test="hide"]').trigger('click')
    await settle()

    expect(calls.find((call) => call.key === 'POST /resources/v1/hidden')?.body).toEqual({ hidden: true })
  })

  it('lets a teacher publish a PDF with its details and a video link', async () => {
    const calls = fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /catalog': catalog,
      'POST /resources/files': book,
      'POST /resources/videos': video,
    })
    const { wrapper } = await visit('/library/publish')
    await wrapper.get('input.input[required]').setValue('Maths handbook')
    const selects = wrapper.findAll('select')
    await selects[1]!.setValue('math')
    await selects[2]!.setValue('b9')
    const input = wrapper.get('input[type="file"]')
    const pdf = new File(['%PDF-1.7'], 'handbook.pdf', { type: 'application/pdf' })
    Object.defineProperty(input.element, 'files', { value: [pdf], configurable: true })
    await input.trigger('change')
    await selects[0]!.setValue('book')
    await wrapper.get('form').trigger('submit')
    await settle()

    const sent = calls.find((call) => call.key === 'POST /resources/files')!
    const query = new URL(sent.url, 'http://x').searchParams
    expect(Object.fromEntries(query)).toMatchObject({ kind: 'book', title: 'Maths handbook', subject: 'math', level: 'b9', filename: 'handbook.pdf' })
    expect(wrapper.text()).toContain('Content published.')

    await selects[0]!.setValue('video')
    await wrapper.get('input[type="url"]').setValue('https://videos.example/watch?v=1')
    await wrapper.get('input.input[required]').setValue('Equations in video')
    await selects[1]!.setValue('math')
    await selects[2]!.setValue('b9')
    await wrapper.get('form').trigger('submit')
    await settle()
    expect(calls.find((call) => call.key === 'POST /resources/videos')?.body).toMatchObject({ url: 'https://videos.example/watch?v=1', level: 'b9' })
  })

  it('refuses students on the publishing page', async () => {
    fakeApi({ 'GET /auth/me': session('student', { level: 'b9' }), 'GET /catalog': catalog, 'GET /resources': page([]) })
    const { router } = await visit('/library/publish')
    expect(router.currentRoute.value.path).not.toBe('/library/publish')
  })

  it('previews the latest content of their class on the student dashboard', async () => {
    fakeApi({
      'GET /auth/me': session('student', { level: 'b9' }),
      'GET /catalog': catalog,
      'GET /my/rewards': [],
      'GET /my/courses': [],
      'GET /my/assessments': [],
      'GET /bookings': [],
      'GET /resources': page([video, book]),
    })
    const { wrapper } = await visit('/dashboard')
    expect(wrapper.text()).toContain('Library for your level')
    expect(wrapper.text()).toContain('Equations in video')
    expect(wrapper.text()).toContain('All · 2')
  })

  it('counts a teacher\'s own publications on their dashboard', async () => {
    fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /dashboard/teacher': {
        profile_status: 'approved', courses_published: 0, courses_draft: 0, courses_blocked: 0, lessons: 0, students: 0, copies_to_grade: 0,
        assessments_open: 0, open_reports: 0, pending_bookings: 0, sessions_month: 0, income_month_millimes: 0, rating: null, reviews: 0,
        next_sessions: [], top_courses: [], grading: [], enrollments_14d: [],
      },
      'GET /resources': { items: [], total: 5, page: 1, page_size: 1, counts: { document: 2, book: 1, video: 2 } },
    })
    const { wrapper } = await visit('/dashboard')

    expect(wrapper.text()).toContain('My content')
    expect(wrapper.find('a[href="/library/publish"]').exists()).toBe(true)
    const tabs = wrapper.findAll('[role="tab"]').map((tab) => tab.text().replace(/\s+/g, ' '))
    expect(tabs).toEqual(expect.arrayContaining(['All · 5', 'PDF documents · 2', 'Books · 1', 'Videos · 2']))
    expect(wrapper.text()).toContain("You haven't published anything here yet.")
  })
})
