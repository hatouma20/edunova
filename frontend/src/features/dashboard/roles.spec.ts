import { describe, expect, it } from 'vitest'
import { fakeApi, failure, session, settle, visit } from '../../test-utils'

const future = new Date(Date.now() + 3 * 86_400_000).toISOString()

const teacherStats = {
  profile_status: 'approved',
  courses_published: 2,
  courses_draft: 1,
  courses_blocked: 0,
  lessons: 9,
  students: 14,
  pupils: [{ id: 's1', name: 'Amal Trabelsi' }],
  copies_to_grade: 3,
  assessments_open: 1,
  open_reports: 0,
  pending_bookings: 2,
  sessions_month: 4,
  income_month_millimes: 120000,
  rating: 4.5,
  reviews: 6,
  next_sessions: [
    { id: 'b1', status: 'pending', starts_at: future, ends_at: future, mode: 'online', price_millimes: 0, teacher_id: 't1', teacher_name: 'Moi', student_id: 's1', student_name: 'Amal Trabelsi', reviewed: false },
  ],
  grading: [{ assessment_id: 'a9', title: 'Devoir 7', course_title: 'Fractions', copies: 3 }],
  top_courses: [{ id: 'c1', title: 'Fractions', subject: 'math', status: 'published', blocked: false, lessons: 4, students: 14 }],
  enrollments_14d: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 2, 3],
}

describe('teacher dashboard', () => {
  it('shows what needs the teacher and links to the courses', async () => {
    fakeApi({ 'GET /auth/me': session('teacher'), 'GET /dashboard/teacher': teacherStats })
    const { wrapper } = await visit('/dashboard')

    expect(wrapper.text()).toContain('Copies to grade')
    expect(wrapper.text()).toContain('4.5 / 5')
    expect(wrapper.text()).toContain('Amal Trabelsi')
    expect(wrapper.find('a[href="/teacher/courses/c1"]').text()).toBe('Fractions')
    expect(wrapper.text()).toContain('14 students · 4 lessons')
    expect(wrapper.find('a[href="/teacher/students"]').exists()).toBe(true)
    expect(wrapper.text()).toContain('Amal Trabelsi')
    expect(wrapper.text()).toContain('4 session(s) this month')
    expect(wrapper.text()).not.toContain('awaiting approval')
    expect(wrapper.findAll('section a[href="/teacher/assessments/a9"]').map((link) => link.text())).toContain('Devoir 7')
    expect(wrapper.text()).toContain('3 copy(ies)')
  })

  it('warns when the profile is not approved yet', async () => {
    fakeApi({
      'GET /auth/me': session('teacher'),
      'GET /dashboard/teacher': { ...teacherStats, profile_status: 'pending', top_courses: [], grading: [], next_sessions: [], rating: null },
    })
    const { wrapper } = await visit('/dashboard')

    expect(wrapper.text()).toContain('awaiting approval')
    expect(wrapper.text()).toContain('You have no course yet')
    expect(wrapper.text()).toContain('No session planned')
  })

  it('shows the error when the figures cannot be loaded', async () => {
    fakeApi({ 'GET /auth/me': session('teacher'), 'GET /dashboard/teacher': failure(500, 'generic') })
    const { wrapper } = await visit('/dashboard')

    expect(wrapper.find('[role="alert"]').exists()).toBe(true)
  })
})

describe('admin dashboard', () => {
  it('puts the pending decisions first and counts the platform', async () => {
    fakeApi({
      'GET /auth/me': session('admin'),
      'GET /dashboard/admin': {
        users: { student: 40, parent: 12, teacher: 6, admin: 1, super_admin: 0 },
        users_suspended: 1,
        users_new_week: 5,
        courses_published: 30,
        courses_draft: 4,
        courses_blocked: 1,
        lessons: 210,
        enrollments: 88,
        quizzes_taken: 400,
        profiles_pending: 2,
        open_reports: 3,
        bookings_upcoming: 7,
        bookings_pending: 2,
        recent_users: [{ id: 'u1', full_name: 'Sami Ben Ali', role: 'teacher', created_at: future }],
        signups_14d: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 3],
        top_courses: [{ id: 'c9', title: 'Fractions et décimaux', subject: 'math', status: 'published', blocked: false, lessons: 4, students: 12 }],
      },
      'GET /admin/audit': { items: [{ id: 1, action: 'admin.profile_approved', actor_name: 'Karim Admin', target_name: 'Sami Ben Ali', created_at: future }], total: 1, page: 1, page_size: 30 },
    })
    const { wrapper } = await visit('/dashboard')

    expect(wrapper.find('main a[href="/admin/profiles"]').text()).toContain('2')
    expect(wrapper.findAll('main a[href="/admin/reports"]').some((link) => link.text().includes('3'))).toBe(true)
    expect(wrapper.text()).toContain('59')
    expect(wrapper.text()).toContain('Teacher profile approved')
    expect(wrapper.text()).toContain('Fractions et décimaux')
    expect(wrapper.text()).toContain('12 students')
    // Maquette administrateur : part des élèves au centre, déconnexion en icône, carte du compte dans le menu.
    expect(wrapper.text()).toContain('68%')
    expect(wrapper.findAll('[data-test=logout]')).toHaveLength(1)
    expect(wrapper.find('header [data-test=logout]').exists()).toBe(true)
    expect(wrapper.find('main a[href="/library/publish"]').exists()).toBe(true)
  })
})

describe('parent dashboard', () => {
  const child = { id: 's1', full_name: 'Amal Trabelsi', username: 'amal', role: 'student', email: null, locale: 'fr', is_active: true, is_minor: true }

  it('gathers each child in a card with progress, points and what is due', async () => {
    fakeApi({
      'GET /auth/me': session('parent'),
      'GET /family/children': [child],
      'GET /my/courses': [{ course_id: 'c1', title: 'Fractions', subject: 'math', student_id: 's1', student_name: 'Amal Trabelsi', lessons: 4, completed: 3, average: 80 }],
      'GET /my/rewards': [{ student_id: 's1', student_name: 'Amal Trabelsi', points: 60, badges: [] }],
      'GET /my/assessments': [
        { id: 'a1', kind: 'homework', title: 'Devoir 1', course_title: 'Fractions', due_at: future, student_id: 's1', student_name: 'Amal Trabelsi', status: 'todo', mark: null },
        { id: 'a2', kind: 'homework', title: 'Devoir 0', course_title: 'Fractions', due_at: future, student_id: 's1', student_name: 'Amal Trabelsi', status: 'graded', mark: 14 },
      ],
      'GET /bookings': [],
    })
    const { wrapper } = await visit('/dashboard')

    expect(wrapper.text()).toContain('Amal Trabelsi')
    expect(wrapper.text()).toContain('60 points')
    expect(wrapper.text()).toContain('80 %')
    expect(wrapper.text()).toContain('To hand in: 1')
    expect(wrapper.text()).toContain('Homework average')
    expect(wrapper.text()).toContain('Devoir 1')
    // « Activités récentes » : les devoirs rendus y figurent aussi, avec leur note.
    expect(wrapper.text()).toContain('Devoir 0')
    expect(wrapper.text()).toContain('14 / 20')
    // Le lien vers les enseignants, d'où l'on envoie une demande de séance.
    const link = wrapper.get('[data-test="request-session"]')
    expect(link.attributes('href')).toBe('/teachers')
    expect(link.text()).toBe('Request a session')
  })

  it('switches between children and recommends the library of the child level', async () => {
    const second = { ...child, id: 's2', full_name: 'Youssef Trabelsi', level: '8e' }
    const calls = fakeApi({
      'GET /auth/me': session('parent'),
      'GET /family/children': [child, second],
      'GET /my/courses': [],
      'GET /my/rewards': [{ student_id: 's2', student_name: 'Youssef Trabelsi', points: 25, badges: [] }],
      'GET /my/assessments': [],
      'GET /bookings': [],
      'GET /resources': { items: [{ id: 'r1', kind: 'book', title: 'Livre de maths', description: '', subject: 'math', level: '8e', url: null, filename: 'm.pdf', size: 1000, author_name: 'Admin', by_admin: true, hidden: false, created_at: future }], total: 1, page: 1, page_size: 4, counts: { document: 0, book: 1, video: 0 } },
    })
    const { wrapper } = await visit('/dashboard')
    expect(wrapper.text()).not.toContain('25 points')

    await wrapper.get('main select').setValue('s2')
    await settle()

    expect(wrapper.text()).toContain('25 points')
    expect(wrapper.text()).toContain('Livre de maths')
    expect(calls.some((call) => call.url.includes('level=8e'))).toBe(true)
  })

  it('invites the parent to add a child when there is none', async () => {
    fakeApi({ 'GET /auth/me': session('parent'), 'GET /family/children': [], 'GET /my/courses': [], 'GET /my/rewards': [], 'GET /my/assessments': [], 'GET /bookings': [] })
    const { wrapper } = await visit('/dashboard')

    expect(wrapper.text()).toContain('No child is linked')
    expect(wrapper.find('a[href="/children"]').exists()).toBe(true)
  })
})
