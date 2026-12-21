export type Role = 'super_admin' | 'admin' | 'teacher' | 'student' | 'parent'

export interface User {
  id: string
  email: string | null
  username: string | null
  full_name: string
  role: Role
  level?: string | null
  locale: string
  is_active: boolean
  is_minor: boolean
  must_change_password?: boolean
  email_verified?: boolean
}

export type ResourceKind = 'document' | 'book' | 'video'

export interface Resource {
  id: string
  kind: ResourceKind
  title: string
  description: string | null
  subject: string
  level: string
  size: number | null
  url: string | null
  author_name: string
  by_admin: boolean
  hidden: boolean
  mine: boolean
  created_at: string
}

export interface ResourcePage {
  items: Resource[]
  total: number
  page: number
  page_size: number
  counts: Record<ResourceKind, number>
}

export interface Session {
  user: User
  csrf_token: string
}

export interface CatalogItem {
  code: string
  ar: string
  fr: string
  en: string
}

export interface Teacher {
  id: string
  full_name: string
  headline: string
  bio: string
  diplomas: string
  experience_years: number
  subjects: string[]
  levels: string[]
  languages: string[]
  price_millimes: number
  mode: 'online' | 'in_person' | 'both'
  governorate: string | null
  video_url: string | null
  photo_url: string | null
  status: 'pending' | 'approved' | 'rejected'
  rating: number | null
  review_count: number
}

export interface Slot {
  id: string
  starts_at: string
  ends_at: string
  capacity: number
  remaining: number
  mode: string
  meeting_url?: string | null
}

export interface SessionRequest {
  id: string
  status: 'pending' | 'accepted' | 'declined' | 'cancelled'
  teacher_id: string
  teacher_name: string
  student_id: string
  student_name: string
  subject: string
  message: string
  created_at: string
  answered_at: string | null
}

export interface Booking {
  id: string
  slot_id: string
  meeting_url?: string | null
  recording_url?: string | null
  status: 'pending' | 'confirmed' | 'cancelled'
  starts_at: string
  ends_at: string
  mode: string
  price_millimes: number
  teacher_id: string
  teacher_name: string
  student_id: string
  student_name: string
  reviewed: boolean
}

export interface Course {
  blocked_note?: string | null
  id: string
  title: string
  description: string
  subject: string
  level: string
  track?: string | null
  language: 'ar' | 'fr' | 'en'
  status: 'draft' | 'published'
  teacher_name: string
  lessons: { id: string; title: string }[]
}

export interface Progress {
  course_id: string
  title: string
  subject: string
  student_id: string
  student_name: string
  lessons: number
  completed: number
  average: number | null
}

export type AssessmentStatus = 'todo' | 'in_progress' | 'submitted' | 'graded' | 'missed'

export interface Item {
  type: 'choice' | 'text'
  prompt: string
  choices: string[]
  answer: number | null
  explanation: string
  points: number
}

export interface Assessment {
  id: string
  course_id: string | null
  subject?: string | null
  level?: string | null
  track?: string | null
  status: 'draft' | 'published'
  kind: 'homework' | 'exam'
  title: string
  instructions: string
  due_at: string
  duration_minutes: number | null
  questions: Item[]
}

export interface AssessmentSummary {
  id: string
  kind: 'homework' | 'exam'
  title: string
  course_title: string
  subject: string
  level: string
  track: string | null
  due_at: string
  student_id: string
  student_name: string
  status: AssessmentStatus
  mark: number | null
}

export interface Sheet {
  id: string
  course_id: string | null
  kind: 'homework' | 'exam'
  title: string
  instructions: string
  due_at: string
  duration_minutes: number | null
  status: AssessmentStatus
  seconds_left: number | null
  questions: Pick<Item, 'type' | 'prompt' | 'choices' | 'points'>[] | null
  answers: (number | string | null)[] | null
  mark: number | null
  feedback: string
  corrections: { answer: number | null; explanation: string; awarded: number | null }[] | null
}

export interface Copy {
  student_id: string
  student_name: string
  status: AssessmentStatus
  mark: number | null
}

export interface CopyDetail extends Copy {
  course_id: string | null
  answers: (number | string | null)[]
  awarded: (number | null)[] | null
  feedback: string
  questions: Item[]
}

export interface LibraryItem {
  title: string
  description: string
  subject: string
  level: string
  track?: string | null
  language: 'ar' | 'fr' | 'en'
  lessons: number
  course_id: string | null
}

export interface Attachment {
  id: string
  filename: string
  size: number
}

export interface Certificate {
  id: string
  student_name: string
  course_title: string
  teacher_name: string
  issued_at: string
}

export interface Rewards {
  student_id: string
  student_name: string
  points: number
  badges: { code: string; value: number; target: number }[]
}

export interface TeacherCourseLine {
  id: string
  title: string
  subject: string
  status: string
  blocked: boolean
  lessons: number
  students: number
}

export interface GradingLine {
  assessment_id: string
  title: string
  course_title: string
  copies: number
}

export interface TeacherStudent {
  id: string
  full_name: string
  level: string | null
  courses: number
  sessions: number
  accepted_request: boolean
}

export interface TeacherDashboard {
  profile_status: 'pending' | 'approved' | 'rejected' | null
  courses_published: number
  courses_draft: number
  courses_blocked: number
  lessons: number
  students: number
  pupils: { id: string; name: string }[]
  copies_to_grade: number
  assessments_open: number
  open_reports: number
  pending_bookings: number
  sessions_month: number
  income_month_millimes: number
  rating: number | null
  reviews: number
  next_sessions: Booking[]
  top_courses: TeacherCourseLine[]
  grading: GradingLine[]
  enrollments_14d: number[]
}

export interface AdminDashboard {
  users: Record<string, number>
  users_suspended: number
  users_new_week: number
  courses_published: number
  courses_draft: number
  courses_blocked: number
  lessons: number
  enrollments: number
  quizzes_taken: number
  profiles_pending: number
  open_reports: number
  bookings_upcoming: number
  bookings_pending: number
  recent_users: { id: string; full_name: string; role: Role; created_at: string }[]
  signups_14d: number[]
  top_courses: TeacherCourseLine[]
}
