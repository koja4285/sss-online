import { Lecture } from '../types/lectures'
import { apiClient } from './apiClient'
import { endpoints } from './endpoints'

export const fetchLectures = async (courseKey: string): Promise<Lecture[]> => {
    const response = await apiClient.get<Lecture[]>(endpoints.adminLectures, {
        params: { courseKey },
    })
    return response.data
}

export const deleteLecture = async (lectureKey: string): Promise<void> => {
    await apiClient.delete(endpoints.adminLectureDetail(lectureKey))
}
