import {
    StudentLectureListWithProgressResponse,
    StudentLectureResponse,
    UserLectureStatus,
} from '../types/lectures'
import { apiClient } from './apiClient'
import { endpoints } from './endpoints'

export const fetchStudentLectures = async (courseKey: string): Promise<StudentLectureListWithProgressResponse> => {
    const response = await apiClient.get<StudentLectureListWithProgressResponse>(endpoints.studentLectures, {
        params: { courseKey },
    })
    return response.data
}

export const fetchStudentLecture = async (lectureKey: string): Promise<StudentLectureResponse> => {
    const response = await apiClient.get<StudentLectureResponse>(endpoints.studentLectureDetail(lectureKey))
    return response.data
}

export const fetchInProgressLectures = async (): Promise<StudentLectureResponse[]> => {
    const response = await apiClient.get<StudentLectureResponse[]>(endpoints.studentLecturesInProgress)
    return response.data
}

export const updateStudentLectureStatus = async (
    lectureKey: string,
    status: UserLectureStatus,
): Promise<StudentLectureResponse> => {
    const response = await apiClient.patch<StudentLectureResponse>(endpoints.studentLectureDetail(lectureKey), {
        status,
    })
    return response.data
}
