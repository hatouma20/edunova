import type { Pinia } from 'pinia'
import { createRouter, type RouteRecordRaw, type RouterHistory } from 'vue-router'
import type { Role } from './api/types'
import AppLayout from './layouts/AppLayout.vue'
import { useAuthStore } from './stores/auth'

declare module 'vue-router' {
  interface RouteMeta {
    auth?: boolean
    roles?: Role[]
    /** Page d'information du pied de page (aide, contact, conditions, confidentialité). */
    info?: 'help' | 'contact' | 'terms' | 'privacy'
  }
}

const admins: Role[] = ['admin', 'super_admin']
const signedIn = (roles?: Role[]) => ({ auth: true, roles })

const pages: RouteRecordRaw[] = [
  { path: '', component: () => import('./features/home/HomeView.vue') },
  { path: 'about', component: () => import('./features/home/AboutView.vue') },
  { path: 'help', component: () => import('./features/home/InfoView.vue'), meta: { info: 'help' } },
  { path: 'contact', component: () => import('./features/home/InfoView.vue'), meta: { info: 'contact' } },
  { path: 'terms', component: () => import('./features/home/InfoView.vue'), meta: { info: 'terms' } },
  { path: 'privacy', component: () => import('./features/home/InfoView.vue'), meta: { info: 'privacy' } },
  {
    path: 'dashboard',
    component: () => import('./features/dashboard/DashboardView.vue'),
    meta: signedIn(),
  },
  { path: 'login', component: () => import('./features/auth/LoginView.vue') },
  { path: 'register', component: () => import('./features/auth/RegisterView.vue') },
  { path: 'forgot-password', component: () => import('./features/auth/ForgotView.vue') },
  { path: 'reset-password', component: () => import('./features/auth/ResetView.vue') },
  { path: 'teachers', component: () => import('./features/teachers/SearchView.vue') },
  { path: 'teachers/:id', component: () => import('./features/teachers/TeacherView.vue') },
  {
    path: 'bookings',
    component: () => import('./features/bookings/BookingsView.vue'),
    meta: signedIn(['teacher', 'student', 'parent']),
  },
  {
    path: 'children',
    component: () => import('./features/parent/ChildrenView.vue'),
    meta: signedIn(['parent']),
  },
  {
    path: 'teacher/profile',
    component: () => import('./features/teacher/ProfileView.vue'),
    meta: signedIn(['teacher']),
  },
  {
    path: 'teacher/students',
    component: () => import('./features/teacher/StudentsView.vue'),
    meta: signedIn(['teacher']),
  },
  {
    path: 'teacher/slots',
    component: () => import('./features/teacher/SlotsView.vue'),
    meta: signedIn(['teacher']),
  },
  {
    path: 'admin/profiles',
    component: () => import('./features/admin/ProfilesView.vue'),
    meta: signedIn(admins),
  },
  {
    path: 'admin/users',
    component: () => import('./features/admin/UsersView.vue'),
    meta: signedIn(admins),
  },
  {
    path: 'admin/audit',
    component: () => import('./features/admin/AuditView.vue'),
    meta: signedIn(admins),
  },
  {
    path: 'admin/reports',
    component: () => import('./features/admin/ReportsView.vue'),
    meta: signedIn(admins),
  },
  {
    path: 'notifications',
    component: () => import('./features/account/NotificationsView.vue'),
    meta: signedIn(),
  },
  {
    path: 'verify-email',
    component: () => import('./features/account/VerifyEmailView.vue'),
    meta: signedIn(),
  },
  {
    path: 'account',
    component: () => import('./features/account/AccountView.vue'),
    meta: signedIn(),
  },
  { path: 'levels/:code', component: () => import('./features/levels/LevelView.vue') },
  { path: 'courses', component: () => import('./features/courses/CatalogueView.vue') },
  { path: 'courses/:id', component: () => import('./features/courses/CourseView.vue') },
  {
    path: 'lessons/:id',
    component: () => import('./features/courses/LessonView.vue'),
    meta: signedIn(),
  },
  {
    path: 'my/courses',
    component: () => import('./features/courses/ProgressView.vue'),
    meta: signedIn(['student', 'parent']),
  },
  {
    path: 'certificates/:id',
    component: () => import('./features/courses/CertificateView.vue'),
    meta: signedIn(),
  },
  {
    path: 'library',
    component: () => import('./features/resources/LibraryView.vue'),
    meta: signedIn(),
  },
  {
    path: 'library/publish',
    component: () => import('./features/resources/PublishView.vue'),
    meta: signedIn(['teacher', 'admin', 'super_admin']),
  },
  {
    path: 'games',
    component: () => import('./features/games/GamesView.vue'),
    meta: signedIn(),
  },
  {
    path: 'teacher/courses',
    component: () => import('./features/courses/TeacherCoursesView.vue'),
    meta: signedIn(['teacher']),
  },
  {
    path: 'teacher/library',
    component: () => import('./features/courses/LibraryView.vue'),
    meta: signedIn(['teacher']),
  },
  {
    path: 'teacher/courses/:id',
    component: () => import('./features/courses/EditorView.vue'),
    meta: signedIn(['teacher']),
  },
  {
    path: 'my/assessments',
    component: () => import('./features/assessments/ListView.vue'),
    meta: signedIn(['student', 'parent']),
  },
  {
    path: 'assessments/:id',
    component: () => import('./features/assessments/SheetView.vue'),
    meta: signedIn(['student']),
  },
  {
    path: 'teacher/assessments',
    component: () => import('./features/assessments/TeacherListView.vue'),
    meta: signedIn(['teacher']),
  },
  {
    path: 'teacher/assessments/new',
    component: () => import('./features/assessments/EditorView.vue'),
    meta: signedIn(['teacher']),
  },
  {
    path: 'teacher/courses/:courseId/assessments/new',
    component: () => import('./features/assessments/EditorView.vue'),
    meta: signedIn(['teacher']),
  },
  {
    path: 'teacher/assessments/:id',
    component: () => import('./features/assessments/EditorView.vue'),
    meta: signedIn(['teacher']),
  },
  {
    path: 'teacher/assessments/:id/copies/:studentId',
    component: () => import('./features/assessments/GradingView.vue'),
    meta: signedIn(['teacher']),
  },
  { path: ':path(.*)*', component: () => import('./features/home/NotFoundView.vue') },
]

export function createAppRouter(history: RouterHistory, pinia: Pinia) {
  const router = createRouter({
    history,
    routes: [{ path: '/', component: AppLayout, children: pages }],
    scrollBehavior: (_to, _from, saved) => saved ?? { top: 0 },
  })
  // Confort d'affichage seulement : chaque droit est vérifié par le serveur.
  router.beforeEach(async (to) => {
    const auth = useAuthStore(pinia)
    await auth.ensureLoaded()
    if (auth.user?.must_change_password && to.path !== '/account') return '/account'
    if (!to.meta.auth) return true
    if (!auth.user) return { path: '/login', query: { next: to.fullPath } }
    return !to.meta.roles || to.meta.roles.includes(auth.user.role) ? true : '/'
  })
  return router
}
