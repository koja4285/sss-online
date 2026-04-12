import { Lecture, LectureCreate, LectureUpdate } from '../types/lectures'
import { apiClient } from './apiClient'
import { endpoints } from './endpoints'

export const createLecture = async (data: LectureCreate): Promise<Lecture> => {
    const response = await apiClient.post<Lecture>(endpoints.adminLectures, data)
    return response.data
}

export const fetchLectures = async (courseKey: string): Promise<Lecture[]> => {
    const response = await apiClient.get<Lecture[]>(endpoints.adminLectures, {
        params: { courseKey },
    })
    return response.data
}

export const fetchLecture = async (lectureKey: string): Promise<Lecture> => {
    const response = await apiClient.get<Lecture>(endpoints.adminLectureDetail(lectureKey))
    return response.data
}

export const updateLecture = async (lectureKey: string, data: LectureUpdate): Promise<Lecture> => {
    const response = await apiClient.put<Lecture>(endpoints.adminLectureDetail(lectureKey), data)
    return response.data
}

export const deleteLecture = async (lectureKey: string): Promise<void> => {
    await apiClient.delete(endpoints.adminLectureDetail(lectureKey))
}
