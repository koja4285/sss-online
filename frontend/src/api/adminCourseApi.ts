import { Course, CourseCreate, CourseUpdate } from '../types/courses'
import { apiClient } from './apiClient'
import { endpoints } from './endpoints'

export const fetchCourses = async (): Promise<Course[]> => {
    const response = await apiClient.get<Course[]>(endpoints.adminCourses)
    return response.data
}

export const fetchCourse = async (courseKey: string): Promise<Course> => {
    const response = await apiClient.get<Course>(endpoints.adminCourseDetail(courseKey))
    return response.data
}

export const createCourse = async (data: CourseCreate): Promise<Course> => {
    const response = await apiClient.post<Course>(endpoints.adminCourses, data)
    return response.data
}

export const updateCourse = async (courseKey: string, data: CourseUpdate): Promise<Course> => {
    const response = await apiClient.put<Course>(endpoints.adminCourseDetail(courseKey), data)
    return response.data
}

export const deleteCourse = async (courseKey: string): Promise<void> => {
    await apiClient.delete(endpoints.adminCourseDetail(courseKey))
}
