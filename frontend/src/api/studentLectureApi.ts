import { Lecture } from '../types/lectures'
import { apiClient } from './apiClient'
import { endpoints } from './endpoints'

export const fetchStudentLectures = async (courseKey: string): Promise<Lecture[]> => {
    const response = await apiClient.get<Lecture[]>(endpoints.studentLectures, {
        params: { courseKey },
    })
    return response.data
}

export const fetchStudentLecture = async (lectureKey: string): Promise<Lecture> => {
    const response = await apiClient.get<Lecture>(endpoints.studentLectureDetail(lectureKey))
    return response.data
}
