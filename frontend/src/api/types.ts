export type Role = 'super_admin' | 'admin' | 'teacher' | 'student' | 'parent'

export interface User {
  id: string
  email: string | null
  username: string | null
  full_name: string
  role: Role
  locale: string
  is_active: boolean
  is_minor: boolean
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
}

export interface Booking {
  id: string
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
  id: string
  title: string
  description: string
  subject: string
  level: string
  language: 'ar' | 'fr' | 'en'
  status: 'draft' | 'published'
  teacher_name: string
  lessons: { id: string; title: string }[]
}

export interface Progress {
  course_id: string
  title: string
  student_id: string
  student_name: string
  lessons: number
  completed: number
  average: number | null
}
