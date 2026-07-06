import { apiClient } from './client'
import type { Course } from '@/types/auth'

export interface CourseWithTeachers extends Course {
  is_active: boolean
  created_at: string
  teachers: { id: string; first_name: string; last_name: string }[]
}

export const coursesApi = {
  async list(): Promise<Course[]> {
    const { data } = await apiClient.get<Course[]>('/api/v1/courses/')
    return data
  },

  async listAvailable(): Promise<CourseWithTeachers[]> {
    const { data } = await apiClient.get<CourseWithTeachers[]>('/api/v1/courses/available')
    return data
  },
}
