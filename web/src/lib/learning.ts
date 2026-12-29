import { api, uploadFormApi } from './api'

export interface LearningSource {
  source_id: string
  title: string
  locator: string
  excerpt: string
}
export interface LearningCourse {
  id: string
  title: string
  subject: string
  goal: string
  description: string
  version: number
  materials: { id: string; title: string; characters: number; truncated: boolean }[]
  profile: { sessions: number; completed: number; partial: number; blocked: number; mastery: string }
  evidence: { title: string; reflection: string; outcome: string; actual_seconds: number | null }[]
}
export interface LearningRun {
  id: string
  course_id: string
  status: string
  recommendation: {
    title: string; reason: string; steps: string[]; done_when: string; minutes: number
    source_id: string; quote: string
  } | null
  sources: LearningSource[]
  error: string | null
  focus_id: string | null
  feedback: { outcome: string } | null
  conversation_id: string | null
}
export const listCourses = () => api<{ items: LearningCourse[] }>('/learning/courses')
export const getRun = (id: string) => api<LearningRun>('/learning/runs/' + id)
export const listLearningHistory = (id: string) =>
  api<{ items: LearningRun[] }>('/learning/courses/' + id + '/history')
export async function uploadMaterial(course: LearningCourse, file: File) {
  const form = new FormData()
  form.append('document', file)
  form.append('expected_version', String(course.version))
  return uploadFormApi<LearningCourse>(
    '/learning/courses/' + course.id + '/materials', form, crypto.randomUUID(),
  )
}
